import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('six_nav',ROOT/'scripts/six_package_navigation.py')
nav=importlib.util.module_from_spec(spec);spec.loader.exec_module(nav)


class NavigationRegression(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        manifest=json.loads((ROOT/nav.DIR/'inputs.json').read_text())
        paths={p['path'] for p in manifest['files']}
        paths|={str(p.relative_to(ROOT)) for p in (ROOT/nav.DIR).iterdir() if p.is_file()}
        paths|={str(nav.NAV),str(nav.PAGE)}
        for p in paths:
            target=self.root/p;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/p,target)

    def tearDown(self):self.tmp.cleanup()
    def edit(self,path,change):
        f=self.root/path;d=json.loads(f.read_text());change(d);f.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
    def rejected(self,pattern):
        with self.assertRaisesRegex(ValueError,pattern):nav.validate(self.root)
    def test_baseline(self):
        r=nav.validate(self.root)
        self.assertEqual(r['counts']['packageObjectivePaths'],24)
        self.assertEqual(r['preservedSchemaDocumentCount'],15)
        self.assertEqual(r['counts']['ta07ReusedEditorialIds'],10)
    def test_no_teaching_execution(self):
        before=(self.root/nav.SW/'execution.receipt.json').read_bytes()
        with patch('subprocess.run',side_effect=AssertionError('teaching execution forbidden')):
            r=nav.validate(self.root)
        self.assertEqual(r['newTeachingExecutions'],0)
        self.assertEqual(before,(self.root/nav.SW/'execution.receipt.json').read_bytes())
    def test_completion_invented(self):
        self.edit(nav.NAV,lambda d:d['counts'].update(completedProgrammes=1));self.rejected('NAVIGATION_DRIFT')
    def test_reuse_reminted(self):
        self.edit(nav.NAV,lambda d:d['readingReuseBindings'][0].update(packageLessonId='editorial:lesson:invented'));self.rejected('NAVIGATION_DRIFT')
    def test_reading_counts_added_as_unique(self):
        self.edit(nav.NAV,lambda d:d['counts'].update(uniqueReadings=20));self.rejected('NAVIGATION_DRIFT')
    def test_sw_reclassified(self):
        self.edit(nav.NAV,lambda d:d['programmes'][4].update(type='credential'));self.rejected('NAVIGATION_DRIFT')
    def test_new_semantic_candidates_invented(self):
        self.edit(nav.NAV,lambda d:d['counts'].update(newSemanticCandidatesInThisFollowup=3));self.rejected('NAVIGATION_DRIFT')
    def test_semantic_approval_invented(self):
        self.edit(nav.NAV,lambda d:d['swConceptReuse'][0].update(semanticEquivalenceApproved=True));self.rejected('NAVIGATION_DRIFT')
    def test_source_review_promoted_in_nav(self):
        self.edit(nav.NAV,lambda d:d['swConceptReuse'][0].update(sourceReviewState='APPROVED'));self.rejected('NAVIGATION_DRIFT')
    def test_canonical_id_invented(self):
        self.edit(nav.NAV,lambda d:d['swConceptReuse'][0].update(canonicalId='concept:invented'));self.rejected('NAVIGATION_DRIFT')
    def test_objective_path_disconnected(self):
        self.edit(nav.NAV,lambda d:d['objectivePaths'][0].update(question=[]));self.rejected('NAVIGATION_DRIFT')
    def test_parent_definition_changed(self):
        self.edit('content/bridges/handbook-v47/source-values.json',lambda d:d['records'][0]['value'].update(title='changed'));self.rejected('PARENT_INPUT_CHANGED')
    def test_parent_receipt_success_relabel(self):
        self.edit(nav.SW/'execution.receipt.json',lambda d:d.update(actualApplicationExploit='PASS'));self.rejected('PARENT_INPUT_CHANGED')
    def test_parent_schema_weakened(self):
        self.edit(nav.SW/'package.schema.json',lambda d:d['$defs']['package'].update(additionalProperties=True));self.rejected('PARENT_INPUT_CHANGED')
    def test_manifest_weakened(self):
        self.edit(nav.DIR/'inputs.json',lambda d:d.update(files=[]));self.rejected('MANIFEST_CHANGED')
    def test_rendered_handoff_drift(self):
        p=self.root/nav.DIR/'HANDOFF_V6.ko.md';p.write_text(p.read_text().replace('NOT_REVIEWED','APPROVED',1));self.rejected('HANDOFF_RENDER_DRIFT')
    def test_rendered_navigation_drift(self):
        p=self.root/nav.PAGE;p.write_text(p.read_text()+'\n전체 완성!\n');self.rejected('PAGE_RENDER_DRIFT')
    def test_duplicate_json_keys(self):
        p=self.root/nav.NAV;s=p.read_text();p.write_text('{"format":"duplicate",'+s[1:]);self.rejected('DUPLICATE_JSON_KEY')

if __name__=='__main__':unittest.main()
