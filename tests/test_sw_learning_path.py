import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
spec=importlib.util.spec_from_file_location('swpath',ROOT/'scripts/sw_learning_path.py')
hub=importlib.util.module_from_spec(spec);spec.loader.exec_module(hub)


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        pins=json.loads((ROOT/hub.DIR/'inputs.json').read_text());paths={p['path'] for p in pins['files']}
        paths|={str(p.relative_to(ROOT)) for p in (ROOT/hub.DIR).iterdir() if p.is_file()}
        for p in paths:
            dest=self.root/p;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/p,dest)
    def tearDown(self):self.tmp.cleanup()
    def edit(self,path,fn):
        p=self.root/path;d=json.loads(p.read_text());fn(d);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
    def index(self,fn):self.edit(hub.DIR/'index.json',fn)
    def rejected(self,pattern):
        with self.assertRaisesRegex(ValueError,pattern):hub.validate(self.root)
    def test_baseline(self):
        r=hub.validate(self.root);self.assertEqual(r['schemaDocuments']['total'],19)
        self.assertEqual((r['counts']['swPackages'],r['counts']['swObjectives']),(2,5))
        self.assertEqual(r['comparisonCases'],8)
    def test_new_validator_no_teaching_execution(self):
        receipts=[self.root/hub.TA/'execution.receipt.json',self.root/hub.TD/'execution.receipt.json'];before=[p.read_bytes() for p in receipts]
        with patch('subprocess.run',side_effect=AssertionError('teaching execution forbidden')):r=hub.validate(self.root)
        self.assertEqual(r['newTeachingExecutionsByThisValidator'],0);self.assertEqual(before,[p.read_bytes() for p in receipts])
    def test_read_allow_not_upload_authorization(self):
        self.index(lambda d:d['caseComparisons'][0].update(uploadAuthorization='ALLOW'));self.rejected('INDEX_DRIFT_OR_JSON_TYPE_CHANGE')
    def test_metadata_allow_not_file_safety(self):
        self.index(lambda d:d['caseComparisons'][4].update(fileContentSafety='SAFE'));self.rejected('INDEX_DRIFT_OR_JSON_TYPE_CHANGE')
    def test_bool_true_cannot_be_replaced_by_integer_one(self):
        self.index(lambda d:d['caseComparisons'][7]['input'].update(size=1));self.rejected('INDEX_DRIFT_OR_JSON_TYPE_CHANGE')
    def test_original_expectation_promoted_to_execution(self):
        self.index(lambda d:d['caseComparisons'][0].update(originalExecutionState='PASS'));self.rejected('INDEX_DRIFT_OR_JSON_TYPE_CHANGE')
    def test_reviewer_revocation_and_owner_grant_not_confused(self):
        self.index(lambda d:d['revocationExamples']['ownerGrantSurvives']['after']['response'].update(code='DENY'));self.rejected('INDEX_DRIFT_OR_JSON_TYPE_CHANGE')
    def test_reading_order_not_official_prerequisite(self):
        self.index(lambda d:d.update(readingOrderKind='OFFICIAL_PREREQUISITE'));self.rejected('INDEX_DRIFT_OR_JSON_TYPE_CHANGE')
    def test_concept_definition_not_replaced(self):
        self.index(lambda d:d['conceptDefinitions'][0].update(definitionKo='모든 업로드 안전성 보장'));self.rejected('INDEX_DRIFT_OR_JSON_TYPE_CHANGE')
    def test_semantic_approval_not_invented(self):
        self.index(lambda d:d['conceptDefinitions'][0].update(semanticEquivalenceApproved=True));self.rejected('INDEX_DRIFT_OR_JSON_TYPE_CHANGE')
    def test_workbook_cannot_add_a_package(self):
        self.index(lambda d:d['counts'].update(workbookAddedPackages=1));self.rejected('INDEX_DRIFT_OR_JSON_TYPE_CHANGE')
    def test_learner_score_not_invented(self):
        self.index(lambda d:d.update(learnerState='COMPLETED',score=100));self.rejected('INDEX_DRIFT_OR_JSON_TYPE_CHANGE')
    def test_parent_td_receipt_changed(self):
        self.edit(hub.TD/'execution.receipt.json',lambda d:d.update(actualFileContentSafety='SAFE'));self.rejected('PARENT_INPUT_CHANGED')
    def test_parent_workbook_changed(self):
        self.edit(hub.WB/'worksheet.json',lambda d:d.update(learnerCompletion='COMPLETED'));self.rejected('PARENT_INPUT_CHANGED')
    def test_lineage_cannot_claim_original_refs_updated(self):
        self.edit(hub.DIR/'lineage.json',lambda d:d.update(originalRefsUpdated=True));self.rejected('LINEAGE_DRIFT')
    def test_input_pin_cannot_be_removed(self):
        self.edit(hub.DIR/'inputs.json',lambda d:d.update(files=[]));self.rejected('INPUTS_CHANGED')
    def test_study_path_render_drift(self):
        p=self.root/hub.DIR/'STUDY_PATH.ko.md';p.write_text(p.read_text()+'\n운영 공개 승인\n');self.rejected('PATH_RENDER_DRIFT')
    def test_nonfinite_json_rejected(self):
        p=self.root/hub.DIR/'index.json';p.write_text('{"invalid":NaN}');self.rejected('NONFINITE_JSON')

if __name__=='__main__':unittest.main()
