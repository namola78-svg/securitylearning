"""Boundary regressions for the additive five-package bridge extension."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import five_package_extension as extension


class FivePackageExtensionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        manifest=json.loads((ROOT/extension.DIRECTORY/'inputs.json').read_text())
        paths={x['path'] for x in manifest['files']}
        paths.update(str(p) for p in [extension.DIRECTORY/'inputs.json',extension.DIRECTORY/'extension-audit.json',extension.NAV,extension.PAGE])
        for name in paths:
            target=self.root/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,target)

    def change(self,path,mutation,refresh=False):
        target=self.root/path;data=json.loads(target.read_text());mutation(data);target.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
        if refresh:
            pins=self.root/extension.DIRECTORY/'inputs.json';manifest=json.loads(pins.read_text());raw=target.read_bytes()
            for rec in manifest['files']:
                if rec['path']==str(path):rec.update(sha256=hashlib.sha256(raw).hexdigest(),gitBlobSha=extension.blob(raw))
            pins.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')

    def test_baseline_read_only(self):
        before={str(p):p.read_bytes() for p in self.root.rglob('*') if p.is_file()};r=extension.run(self.root)
        self.assertEqual((r['entities'],r['internalRelations'],r['newContextCandidates']),(196,607,4))
        self.assertEqual(r['newTeachingExecutions'],0)
        self.assertEqual(before,{str(p):p.read_bytes() for p in self.root.rglob('*') if p.is_file()})

    def test_original_source_pin_is_enforced(self):
        self.change(extension.NEW/'learning-package.json',lambda d:d.update(revision='changed'))
        with self.assertRaisesRegex(ValueError,'EXTENSION_INPUT_CHANGED'):extension.run(self.root)

    def test_all_28_imports_required(self):
        self.change(extension.DIRECTORY/'inputs.json',lambda d:d['importedPackageFiles'].pop())
        with self.assertRaisesRegex(ValueError,'EXTENSION_IMPORT_COVERAGE'):extension.run(self.root)

    def test_wrong_source_commit_rejected(self):
        self.change(extension.DIRECTORY/'inputs.json',lambda d:d.update(packageSourceHead='0'*40))
        with self.assertRaisesRegex(ValueError,'EXTENSION_SOURCE_HEAD'):extension.run(self.root)

    def test_nav_package_omission(self):
        self.change(extension.NAV,lambda d:d['programmes'][-1]['repositoryPackages'].clear())
        with self.assertRaisesRegex(ValueError,'NAVIGATION_DRIFT'):extension.run(self.root)

    def test_nav_type_change(self):
        self.change(extension.NAV,lambda d:next(r for r in d['programmes'] if r['programmeId'].startswith('prog:')).update(type='credential'))
        with self.assertRaisesRegex(ValueError,'NAVIGATION_DRIFT'):extension.run(self.root)

    def test_rendered_nav_change(self):
        p=self.root/extension.PAGE;p.write_text(p.read_text()+'UNREVIEWED CHANGE\n')
        with self.assertRaisesRegex(ValueError,'RENDERED_NAVIGATION_DRIFT'):extension.run(self.root)

    def test_new_internal_edge_direction(self):
        def change(d):
            e=next(x for x in d['relations'] if x['predicate']=='targetsObjective');e['source'],e['target']=e['target'],e['source']
        self.change(extension.NEW/'learning-package.json',change,True)
        with self.assertRaisesRegex(ValueError,'NEW_RELATION_DIRECTION_OR_TYPE'):extension.extension(self.root)

    def test_duplicate_entity_id(self):
        self.change(extension.NEW/'learning-package.json',lambda d:d['entities'][1].update(id=d['entities'][0]['id']),True)
        with self.assertRaisesRegex(ValueError,'NEW_ENTITY_COUNTS_OR_DUPLICATE'):extension.extension(self.root)

    def test_rights_approval(self):
        self.change(extension.NEW/'learning-package.json',lambda d:d['assetReviewRecords'][0].update(status='APPROVED'),True)
        with self.assertRaisesRegex(ValueError,'NEW_RIGHTS_ESCALATION'):extension.extension(self.root)

    def test_official_mapping_rejected(self):
        self.change(extension.NEW/'learning-package.json',lambda d:d.update(officialMappings=[{'copiedFrom':'C11'}]),True)
        with self.assertRaisesRegex(ValueError,'NEW_APPROVAL_ESCALATION'):extension.extension(self.root)

    def test_canonical_id_rejected(self):
        self.change(extension.NEW/'learning-package.json',lambda d:d['entities'][0].update(canonicalId='canon:invented'),True)
        with self.assertRaisesRegex(ValueError,'NEW_ENTITY_ESCALATION'):extension.extension(self.root)

    def test_question_objective_gap(self):
        def mutate(d):
            q=next(n['id'] for n in d['entities'] if n['kind']=='question')
            d['relations']=[e for e in d['relations'] if not(e['source']==q and e['predicate']=='targetsObjective')]
        self.change(extension.NEW/'learning-package.json',mutate,True)
        with self.assertRaisesRegex(ValueError,'NEW_RELATION_COUNT'):extension.extension(self.root)

    def test_context_source_value_disagreement(self):
        def mutate(d):d['selectedValues'][int(self.connections()['connections'][0]['targetSnapshotPointer'].split('/')[2])]['value']['scopeNote']='different'
        self.change(extension.NEW/'source-context.snapshot.json',mutate)
        # Refresh only the package-level transport hash; leave semantic target hash fixed.
        p=self.root/extension.NEW/'source-context.snapshot.json';digest=hashlib.sha256(p.read_bytes()).hexdigest()
        self.change(extension.NEW/'learning-package.json',lambda d:next(f for f in d['files'] if f['path']==p.name).update(sha256=digest),True)
        with self.assertRaisesRegex(ValueError,'CONTEXT_SOURCE_DISAGREEMENT'):extension.extension(self.root)

    def connections(self):return json.loads((self.root/extension.NEW/'concept-connections.json').read_text())

    def test_context_target_change(self):
        self.change(extension.NEW/'concept-connections.json',lambda d:d['connections'][0].update(target='editorial:concept:missing'))
        p=self.root/extension.NEW/'concept-connections.json';digest=hashlib.sha256(p.read_bytes()).hexdigest()
        self.change(extension.NEW/'learning-package.json',lambda d:next(f for f in d['files'] if f['path']==p.name).update(sha256=digest),True)
        with self.assertRaisesRegex(ValueError,'CONTEXT_ENDPOINT'):extension.extension(self.root)

    def test_audit_escalation(self):
        self.change(extension.DIRECTORY/'extension-audit.json',lambda d:d.update(expertApproval='APPROVED'))
        with self.assertRaisesRegex(ValueError,'EXTENSION_AUDIT_DRIFT'):extension.run(self.root)

    def test_audit_counts_changed(self):
        self.change(extension.DIRECTORY/'extension-audit.json',lambda d:d['totals'].update(entities=197))
        with self.assertRaisesRegex(ValueError,'EXTENSION_AUDIT_DRIFT'):extension.run(self.root)

    def test_symlink_input_forbidden(self):
        p=self.root/extension.NEW/'lesson.ko.md';p.unlink();p.symlink_to(ROOT/extension.NEW/'lesson.ko.md')
        with self.assertRaisesRegex(ValueError,'SYMLINK_FORBIDDEN'):extension.run(self.root)


if __name__=='__main__':unittest.main()
