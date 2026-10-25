import copy
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('sw_workbook',ROOT/'scripts/sw_report_workbook.py')
wb=importlib.util.module_from_spec(spec);spec.loader.exec_module(wb)


class WorkbookRegression(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        manifest=json.loads((ROOT/wb.DIR/'source-pins.json').read_text())
        paths={x['path'] for x in manifest['files']}
        paths|={str(p.relative_to(ROOT)) for p in (ROOT/wb.DIR).iterdir() if p.is_file()}
        for p in paths:
            dest=self.root/p;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/p,dest)

    def tearDown(self):self.tmp.cleanup()
    def edit(self,path,fn):
        p=self.root/path;d=json.loads(p.read_text());fn(d);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
    def worksheet(self,fn):self.edit(wb.DIR/'worksheet.json',fn)
    def rejected(self,pattern):
        with self.assertRaisesRegex(ValueError,pattern):wb.validate(self.root)
    def test_baseline_and_resolved_traces(self):
        result=wb.validate(self.root)
        self.assertEqual((result['objectiveTraces'],result['caseExamples'],result['historicalSequenceExamples']),(3,4,2))
        self.assertEqual(result['schemaDocuments'],1)
        self.assertEqual(result['learnerState'],'NOT_OBSERVED')
    def test_no_model_execution_or_receipt_write(self):
        p=self.root/wb.SW/'execution.receipt.json';before=p.read_bytes()
        with patch('subprocess.run',side_effect=AssertionError('execution forbidden')):
            result=wb.validate(self.root)
        self.assertEqual(result['newTeachingExecutions'],0);self.assertEqual(before,p.read_bytes())
    def test_g3_expectation_changed(self):
        self.worksheet(lambda d:d['caseExamples'][2].update(originalExpectedKo='허용'));self.rejected('WORKSHEET_DATA_DRIFT')
    def test_original_execution_promoted(self):
        self.worksheet(lambda d:d['caseExamples'][0].update(originalExecutionState='PASS'));self.rejected('WORKSHEET_DATA_DRIFT')
    def test_learner_answer_invented(self):
        self.worksheet(lambda d:d['sections'][0].update(learnerAnswer='완료된 사용자 답안'));self.rejected('WORKSHEET_DATA_DRIFT')
    def test_learner_observation_invented(self):
        self.worksheet(lambda d:d['caseExamples'][0].update(learnerObservation='직접 성공 확인'));self.rejected('WORKSHEET_DATA_DRIFT')
    def test_completion_or_score_invented(self):
        self.worksheet(lambda d:d.update(learnerCompletion='COMPLETED',score=100));self.rejected('WORKSHEET_DATA_DRIFT')
    def test_objective_reminted(self):
        self.worksheet(lambda d:d['sections'][0].update(objectiveId='editorial:objective:00000000-0000-5000-8000-000000000000'));self.rejected('WORKSHEET_DATA_DRIFT')
    def test_source_objective_pointer_wrong(self):
        self.worksheet(lambda d:d['sections'][0].update(sourceObjectivePointer='content/bridges/handbook-v47/source-values.json#/sevenTrackAccessContent/lessons/6/learningObjectives/0'));self.rejected('WORKSHEET_DATA_DRIFT')
    def test_case_receipt_pointer_swapped(self):
        self.worksheet(lambda d:d['caseExamples'][2].update(receiptPointer=str(wb.SW/'execution.receipt.json')+'#/staticObservations/0'));self.rejected('WORKSHEET_DATA_DRIFT')
    def test_owner_after_revocation_misreported(self):
        self.worksheet(lambda d:d['recordedSequenceExamples'][1]['recordedAfter']['response'].update(code='DENY'));self.rejected('WORKSHEET_DATA_DRIFT')
    def test_actual_exploit_claim_in_report(self):
        self.worksheet(lambda d:d['workedReport'].update(syntheticObservation='실제 운영 서비스 G3 취약점 재현 성공'));self.rejected('WORKSHEET_DATA_DRIFT')
    def test_expert_approval_invented(self):
        self.worksheet(lambda d:d.update(expertApproval='APPROVED'));self.rejected('WORKSHEET_DATA_DRIFT')
    def test_old_receipt_changed(self):
        self.edit(wb.SW/'execution.receipt.json',lambda d:d.update(actualApplicationExploit='PASS'));self.rejected('PARENT_INPUT_CHANGED')
    def test_manifest_weakened(self):
        self.edit(wb.DIR/'source-pins.json',lambda d:d.update(files=[]));self.rejected('MANIFEST_CHANGED')
    def test_schema_weakened(self):
        self.edit(wb.DIR/'worksheet.schema.json',lambda d:d.update(additionalProperties=True));self.rejected('SCHEMA_CHANGED')
    def test_worked_example_render_drift(self):
        p=self.root/wb.DIR/'workbook.ko.md';p.write_text(p.read_text()+'\n학습자 완료 판정\n');self.rejected('WORKBOOK_RENDER_DRIFT')
    def test_duplicate_json_keys(self):
        p=self.root/wb.DIR/'worksheet.json';s=p.read_text();p.write_text('{"format":"duplicate",'+s[1:]);self.rejected('DUPLICATE_JSON_KEY')
    def test_independent_schema_mutations(self):
        from jsonschema import Draft202012Validator
        from referencing import Registry
        def deny(uri):raise AssertionError('external schema fetch:'+str(uri))
        schema=json.loads((self.root/wb.DIR/'worksheet.schema.json').read_text())
        original=json.loads((self.root/wb.DIR/'worksheet.json').read_text())
        validator=Draft202012Validator(schema,registry=Registry(retrieve=deny))
        self.assertFalse(list(validator.iter_errors(original)))
        changes=[lambda d:d.update(learnerState='COMPLETED'),lambda d:d.update(score=100),
                 lambda d:d['sections'][0].update(learnerAnswer='answer'),lambda d:d.update(publishable=True),
                 lambda d:d.update(rightsStatus='APPROVED'),
                 lambda d:d['caseExamples'][2]['recordedSyntheticObservation']['response'].update(content='denied body leak'),
                 lambda d:d['counts'].update(newTeachingExecutions=1)]
        for i,change in enumerate(changes):
            with self.subTest(mutation=i):
                data=copy.deepcopy(original);change(data);self.assertTrue(list(validator.iter_errors(data)))

if __name__=='__main__':unittest.main()
