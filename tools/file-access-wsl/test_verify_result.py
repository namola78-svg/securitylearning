"""ZIP verifier calibration. Synthetic complete reports are NOT OS execution evidence."""
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import warnings
import zipfile

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('verify_result', HERE/'verify_result.py')
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


def encoded(value):
    return (json.dumps(value, indent=2)+'\n').encode()


def packed(files, rehash=True):
    files = copy.deepcopy(files)
    if rehash:
        files['evidence-sha256.json'] = encoded({name:v.sha(raw) for name,raw in files.items() if name != 'evidence-sha256.json'})
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for name, raw in files.items():
            z.writestr(name, raw)
    return out.getvalue()


class ResultVerifierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory(prefix='sl-verifier-calibration-')
        path = Path(cls.directory.name)/'packet.zip'
        subprocess.run([sys.executable, str(HERE/'build_packet.py'), '--output', str(path)], check=True, capture_output=True)
        cls.packet = path.read_bytes()
        assert v.sha(cls.packet) == v.PACKET_SHA256
        original = v.archive_members(cls.packet)
        validation = HERE/'validation'
        cls.base = {'receipt.json':(validation/'local-handoff-receipt.json').read_bytes(),
                    'os-result.json':(validation/'local-handoff-os-result.json').read_bytes(),
                    'unittest.stderr.log':(validation/'local-handoff-unittest.log').read_bytes(),
                    'unittest.stdout.log':b'', 'os.stderr.log':b'',
                    'packet-manifest.json':original[v.TOP+'packet-manifest.json']}

    @classmethod
    def tearDownClass(cls):
        cls.directory.cleanup()

    def synthetic_complete(self):
        """In-memory fabricated observations test parser rules only; never saved as evidence."""
        files = copy.deepcopy(self.base)
        receipt, report = v.strict_json(files['receipt.json']), v.strict_json(files['os-result.json'])
        source = v.archive_members(self.packet)
        fixtures = v.strict_json(source[v.TOP+'source/'+v.PACKAGE])['permissionContract']['fixtures']
        cases = []
        def observed(allowed):
            return dict(allowed=allowed, errno=None if allowed else 'EACCES')
        for f in fixtures:
            actor = f['actor']
            identity = dict(uid=[actor['fsuid']]*3, gid=[actor['fsgid']]*3,
                            fsuid=actor['fsuid'], fsgid=actor['fsgid'], groups=sorted(actor['supplementaryGroups']),
                            capabilities=dict(effective=0, permitted=0, inheritable=0), noNewPrivileges=1)
            directories, comparisons, prefix = [], [], True
            for item in f['directories']:
                prefix = prefix and bool(v.selected(actor, item)[1] & 1)
                raw = observed(prefix)
                directories.append(dict(path=item['path'], **raw))
                comparisons.append(v.comparison(raw, prefix))
            read, write = observed(f['expectedReadInModel']), observed(f['expectedWriteContentInModel'])
            metadata = [dict(path=item['path'], owner=item['owner'], group=item['group'], mode=item['mode'],
                             type='regular' if item is f['file'] else 'directory', xattrNames=[], device=1)
                        for item in [*f['directories'],f['file']]]
            cases.append(dict(code=f['code'],status='PASS',identity=identity,objectMetadata=metadata,
                              read=read,write=write,directorySearch=directories,directoryComparisons=comparisons,
                              decisionComparisons=dict(read=v.comparison(read,f['expectedReadInModel']),write=v.comparison(write,f['expectedWriteContentInModel'])),
                              fileClassFromVerifiedMetadata=f['expectedFileClass']))
        report.update(osFixtures=cases,status='PASS',exactDecisionsPassed=12,exactDecisionsFailed=0,exactDecisionsNotRun=0)
        report['environment'].update(uidMap=[[0,0,65536]],gidMap=[[0,0,65536]],release='synthetic-microsoft-kernel')
        receipt.update(status='PASS',kernel='synthetic-microsoft-kernel',wslKernelObserved=True,osProcess=dict(exit=0,timedOut=False))
        files.update({'receipt.json':encoded(receipt),'os-result.json':encoded(report)})
        return files

    def mutate(self, member, change, complete=False):
        files = self.synthetic_complete() if complete else copy.deepcopy(self.base)
        data = v.strict_json(files[member]);change(data);files[member]=encoded(data)
        return files

    def rejected(self, files):
        with self.assertRaises(ValueError):
            v.verify(self.packet,packed(files))

    def test_real_local_partial_stays_partial(self):
        result=v.verify(self.packet,packed(self.base))
        self.assertEqual((result['status'],result['exactDecisions']),('PARTIAL',dict(PASS=0,FAIL=0,NOT_RUN=12)))

    def test_synthetic_complete_structure_is_not_attestation(self):
        result=v.verify(self.packet,packed(self.synthetic_complete()))
        self.assertEqual(result['status'],'PASS')
        self.assertIs(result['executionAttested'],False)
        self.assertEqual(result['publicationDecision'],'HOLD')

    def test_changed_source_hash_rejected_after_rehash(self):
        self.rejected(self.mutate('receipt.json',lambda r:r['sourceSha256'].update({'AGENTS.md':'0'*64})))

    def test_twelve_claimed_passes_do_not_replace_missing_cases(self):
        self.rejected(self.mutate('os-result.json',lambda r:r.update(exactDecisionsPassed=12,exactDecisionsNotRun=0,status='PASS')))

    def test_wrong_actor_uid_rejected(self):
        self.rejected(self.mutate('os-result.json',lambda r:r['osFixtures'][0]['identity'].update(fsuid=0),True))

    def test_missing_supplementary_group_rejected(self):
        self.rejected(self.mutate('os-result.json',lambda r:r['osFixtures'][0]['identity'].update(groups=[]),True))

    def test_capability_bypass_rejected(self):
        self.rejected(self.mutate('os-result.json',lambda r:r['osFixtures'][0]['identity']['capabilities'].update(effective=2),True))

    def test_no_new_privileges_missing_rejected(self):
        self.rejected(self.mutate('os-result.json',lambda r:r['osFixtures'][0]['identity'].update(noNewPrivileges=0),True))

    def test_missing_directory_observation_rejected(self):
        self.rejected(self.mutate('os-result.json',lambda r:r['osFixtures'][0]['directorySearch'].pop(),True))

    def test_inode_mode_mismatch_rejected(self):
        self.rejected(self.mutate('os-result.json',lambda r:r['osFixtures'][0]['objectMetadata'][3].update(mode='0777'),True))

    def test_acl_xattr_rejected(self):
        self.rejected(self.mutate('os-result.json',lambda r:r['osFixtures'][0]['objectMetadata'][3].update(xattrNames=['system.posix_acl_access']),True))

    def test_contradictory_observation_rejected_after_rehash(self):
        self.rejected(self.mutate('os-result.json',lambda r:r['osFixtures'][0]['read'].update(allowed=False,errno='EACCES'),True))

    def test_eperm_is_not_accepted_as_model_denial(self):
        self.rejected(self.mutate('os-result.json',lambda r:r['osFixtures'][0]['write'].update(errno='EPERM'),True))

    def test_unmapped_identity_rejected(self):
        self.rejected(self.mutate('os-result.json',lambda r:r['environment'].update(uidMap=[[0,0,1]]),True))

    def test_duplicate_exact_fixture_rejected(self):
        self.rejected(self.mutate('os-result.json',lambda r:r['osFixtures'][1].update(code='T1'),True))

    def test_extra_traversal_member_rejected_without_extraction(self):
        files=copy.deepcopy(self.base);files['../outside']=b'synthetic'
        self.rejected(files)

    def test_duplicate_zip_member_rejected(self):
        raw=io.BytesIO(packed(self.base))
        with warnings.catch_warnings():
            warnings.simplefilter('ignore',UserWarning)
            with zipfile.ZipFile(raw,'a') as z:z.writestr('receipt.json',self.base['receipt.json'])
        with self.assertRaises(ValueError):v.verify(self.packet,raw.getvalue())

    def test_missing_hash_coverage_rejected(self):
        files=copy.deepcopy(self.base);files['evidence-sha256.json']=b'{}'
        with self.assertRaises(ValueError):v.verify(self.packet,packed(files,False))

    def test_rights_promotion_rejected(self):
        self.rejected(self.mutate('receipt.json',lambda r:r.update(publishable=True)))

    def test_skipped_test_record_cannot_count_as_pass(self):
        files=copy.deepcopy(self.base);files['unittest.stderr.log']=files['unittest.stderr.log'].replace(b'... ok',b'... skipped',1)
        self.rejected(files)

    def test_cleanup_not_confirmed_rejected(self):
        self.rejected(self.mutate('receipt.json',lambda r:r.update(stagingDirectoryRemoved=False)))

    def test_false_wsl_marker_rejected(self):
        self.rejected(self.mutate('receipt.json',lambda r:r.update(wslKernelObserved=True)))

    def test_non_wsl_complete_report_remains_partial_for_wsl_handoff(self):
        files=self.synthetic_complete();receipt=v.strict_json(files['receipt.json']);report=v.strict_json(files['os-result.json'])
        receipt.update(kernel='synthetic-linux',wslKernelObserved=False);report['environment']['release']='synthetic-linux'
        files.update({'receipt.json':encoded(receipt),'os-result.json':encoded(report)})
        self.assertEqual(v.verify(self.packet,packed(files))['status'],'PARTIAL')

    def test_known_failure_survives_unavailable_write(self):
        files=self.synthetic_complete();receipt=v.strict_json(files['receipt.json']);report=v.strict_json(files['os-result.json'])
        case=report['osFixtures'][0];case.update(status='FAIL',read=dict(allowed=False,errno='EACCES'),write=dict(allowed=None,errno='EROFS',status='NOT_RUN'))
        case['decisionComparisons']=dict(read=v.comparison(case['read'],True),write=v.comparison(case['write'],False))
        report.update(status='FAIL',exactDecisionsPassed=10,exactDecisionsFailed=1,exactDecisionsNotRun=1)
        receipt.update(status='FAIL',osProcess=dict(exit=1,timedOut=False))
        files.update({'receipt.json':encoded(receipt),'os-result.json':encoded(report)})
        result=v.verify(self.packet,packed(files));self.assertEqual(result['status'],'FAIL')
        self.assertEqual(result['exactDecisions'],dict(PASS=10,FAIL=1,NOT_RUN=1))

    def test_duplicate_json_keys_rejected(self):
        files=copy.deepcopy(self.base);files['receipt.json']=b'{"status":"PASS","status":"PARTIAL"}'
        self.rejected(files)

    def test_nonfinite_json_rejected(self):
        files=copy.deepcopy(self.base);files['receipt.json']=b'{"status":NaN}'
        self.rejected(files)


if __name__=='__main__':unittest.main()
