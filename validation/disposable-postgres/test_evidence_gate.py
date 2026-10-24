"""Offline collector regressions using explicitly FABRICATED receipt inputs.

These tests start no PostgreSQL server and execute zero native DB cases.
"""
from pathlib import Path
import copy,hashlib,json,os,shutil,subprocess,sys,tempfile,unittest
from contextlib import contextmanager

SOURCE=Path(__file__).resolve().parent

@contextmanager
def fabricated_receipts():
    with tempfile.TemporaryDirectory(prefix='sl-evidence-gate-') as directory:
        repo=Path(directory);root=repo/'validation/disposable-postgres';pg=root/'pg_read_validation'
        pg.mkdir(parents=True);out=root/'evidence';out.mkdir()
        shutil.copy2(SOURCE/'collect_evidence.py',root/'collect_evidence.py')
        (pg/'reader.py').write_text('# Fabricated collector test inventory. Never executed.\n')
        (pg/'fixture.sql').write_text('-- Fabricated collector test inventory. Never executed.\n')
        def git(*args):return subprocess.check_output(['git',*args],cwd=repo,text=True,stderr=subprocess.DEVNULL).strip()
        git('init','--quiet');git('add','validation')
        git('-c','user.name=Evidence Fixture','-c','user.email=fixture@example.invalid','commit','--quiet','--no-gpg-sign','-m','synthetic evidence inventory')
        head=git('rev-parse','HEAD')
        common={'sourceHead':'a'*40,'testedCommit':head,'runId':'123456','runAttempt':'2',
                'failures':0,'errors':0,'skipped':0,'expectedFailures':0,'unexpectedSuccesses':0,
                'scope':'FABRICATED_COLLECTOR_REGRESSION_NOT_DB_EXECUTION'}
        pg_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in pg.iterdir()}
        model_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in root.glob('*.py')}
        native={**common,'nativeStatus':'PASS','testMethods':16,'clusterStopped':True,
                'temporaryDirectoryRemoved':True,'sourceHashes':pg_hashes}
        models={**common,'status':'PASS','testMethods':85,'sourceHashes':model_hashes}
        gate={**common,'status':'PASS','testMethods':9,'sourceHashes':model_hashes}
        static={'status':'PASS_STATIC_ONLY','sourceHashes':pg_hashes}
        paths={'native':pg/'native-receipt.json','models':out/'model-receipt.json','gate':out/'gate-receipt.json','static':pg/'static-receipt.json'}
        receipts={'native':native,'models':models,'gate':gate,'static':static}
        for key,value in receipts.items():paths[key].write_text(json.dumps(value))
        env={k:v for k,v in os.environ.items() if not k.startswith('GITHUB_') and k not in ('SOURCE_HEAD','BASE_SOURCE')}
        env.update(GITHUB_ACTIONS='true',GITHUB_SHA=head,GITHUB_RUN_ID='123456',GITHUB_RUN_ATTEMPT='2',
                   GITHUB_EVENT_NAME='pull_request',GITHUB_WORKFLOW='Offline fabricated gate regression',SOURCE_HEAD='a'*40,BASE_SOURCE='b'*40)
        def run(changes=None):
            if changes:
                for key,value in changes.items():paths[key].write_text(json.dumps(value))
            result=subprocess.run([sys.executable,str(root/'collect_evidence.py')],cwd=root,env=env,text=True,capture_output=True,timeout=10)
            summary=json.loads((out/'SUMMARY.json').read_text())
            for line in (out/'SHA256SUMS').read_text().splitlines():
                digest,name=line.split('  ',1)
                if hashlib.sha256((out/name).read_bytes()).hexdigest()!=digest:raise AssertionError('Evidence inventory mismatch')
            return result,summary
        run.environment=env
        yield paths,receipts,out,run

class EvidenceGateTests(unittest.TestCase):
    def assert_hold(self,result,summary):
        self.assertEqual(result.returncode,2,result.stderr)
        self.assertEqual(summary['status'],'VALIDATION_HOLD')
        for key in ('operationalAllowed','writeAllowed','projectionAllowed','canonicalAdapterApproved','publicationAllowed'):
            self.assertIs(summary[key],False)

    def test_positive_fabricated_receipts_return_zero_but_never_allow_operations(self):
        with fabricated_receipts() as (_,_,_,run):
            result,summary=run();self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(summary['status'],'PASS_DISPOSABLE_FIXTURE_ONLY')
            for key in ('operationalAllowed','writeAllowed','projectionAllowed','publicationAllowed'):self.assertIs(summary[key],False)

    def test_missing_native_does_not_reuse_stale_collected_copy(self):
        with fabricated_receipts() as (paths,receipts,out,run):
            (out/'native-receipt.json').write_text(json.dumps(receipts['native']))
            paths['native'].unlink()
            result,summary=run();self.assert_hold(result,summary)
            self.assertFalse((out/'native-receipt.json').exists())

    def test_malformed_or_nonobject_receipts_hold_and_preserve_inventory(self):
        for key,value in (('native','{broken'),('native','[]'),('models','{broken'),('gate','{broken'),('static','null')):
            with self.subTest(key=key,value=value),fabricated_receipts() as (paths,_,_,run):
                paths[key].write_text(value)
                self.assert_hold(*run())

    def test_unproved_cleanup_cannot_pass(self):
        for key in ('clusterStopped','temporaryDirectoryRemoved'):
            with self.subTest(key=key),fabricated_receipts() as (_,receipts,_,run):
                native=copy.deepcopy(receipts['native']);native[key]=False
                self.assert_hold(*run({'native':native}))

    def test_skipped_expected_failed_or_inconsistent_counts_hold(self):
        for kind in ('native','models','gate'):
            for key,value in (('skipped',1),('expectedFailures',1),('unexpectedSuccesses',1),('failures',1),('errors',1),('testMethods',True)):
                with self.subTest(kind=kind,key=key),fabricated_receipts() as (_,receipts,_,run):
                    changed=copy.deepcopy(receipts[kind]);changed[key]=value
                    self.assert_hold(*run({kind:changed}))

    def test_previous_run_attempt_or_head_receipt_cannot_pass(self):
        for kind in ('native','models','gate'):
            for key,value in (('runId','123455'),('runAttempt','1'),('sourceHead','c'*40),('testedCommit','d'*40)):
                with self.subTest(kind=kind,key=key),fabricated_receipts() as (_,receipts,_,run):
                    changed=copy.deepcopy(receipts[kind]);changed[key]=value
                    self.assert_hold(*run({kind:changed}))

    def test_source_hash_mismatch_cannot_pass(self):
        with fabricated_receipts() as (_,receipts,_,run):
            native=copy.deepcopy(receipts['native']);native['sourceHashes']['reader.py']='0'*64
            result,summary=run({'native':native});self.assert_hold(result,summary)
            self.assertIs(summary['evidenceSourceHashesMatch'],False)

    def test_missing_ci_context_does_not_match_empty_receipt_fields(self):
        for env_key,receipt_key in (('SOURCE_HEAD','sourceHead'),('GITHUB_RUN_ID','runId'),('GITHUB_RUN_ATTEMPT','runAttempt')):
            with self.subTest(env_key=env_key),fabricated_receipts() as (_,receipts,_,run):
                del run.environment[env_key]
                changed=copy.deepcopy(receipts)
                for kind in ('native','models','gate'):changed[kind][receipt_key]=None
                self.assert_hold(*run(changed))

    def test_not_run_receipt_never_satisfies_native_case_count(self):
        with fabricated_receipts() as (_,receipts,_,run):
            native=copy.deepcopy(receipts['native']);native.update(nativeStatus='NOT_RUN_ENVIRONMENT_HOLD',testMethods=0)
            self.assert_hold(*run({'native':native}))

if __name__=='__main__':unittest.main(verbosity=2)
