"""TD07 blank worksheet, scope, source/type and read-only regression checks."""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import sw_metadata_workbook as workbook


class WorkbookTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        manifest = workbook.load(ROOT / workbook.DIR / 'source-pins.json')
        paths = {p['path'] for p in manifest['files']}
        paths |= {str(f.relative_to(ROOT)) for f in (ROOT / workbook.DIR).iterdir() if f.is_file()}
        for name in paths:
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)

    def tearDown(self):
        self.tmp.cleanup()

    def edit(self, change):
        file = self.root / workbook.DIR / 'worksheet.json'
        value = workbook.load(file)
        change(value)
        file.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')

    def rejected(self, pattern='SCHEMA_INVALID|WORKSHEET_SOURCE_OR_SCOPE_DRIFT'):
        with self.assertRaisesRegex(ValueError, pattern):
            workbook.validate(self.root)

    def test_baseline(self):
        result = workbook.validate(self.root)
        self.assertEqual(result['status'], 'PASS')
        self.assertEqual(result['counts']['reusedUniqueQuestions'], 2)
        self.assertEqual(result['jsonPointersChecked'], 18)

    def test_no_teaching_execution_and_receipt_unchanged(self):
        file = self.root / workbook.PACKAGE / 'execution.receipt.json'
        before = file.read_bytes()
        with patch.object(subprocess, 'run', side_effect=AssertionError('teaching execution forbidden')):
            result = workbook.validate(self.root)
        self.assertEqual(result['newTeachingExecutions'], 0)
        self.assertEqual(before, file.read_bytes())

    def test_upper_boundary_changed(self):
        self.edit(lambda d: d['inputContract'].update(maximumBytes=1048575))
        self.rejected()

    def test_bool_replaced_by_integer_not_equal(self):
        self.edit(lambda d: d['caseExamples'][3]['input'].update(size=1))
        self.rejected()

    def test_p2_allowed_invented(self):
        self.edit(lambda d: d['caseExamples'][1]['recordedSyntheticObservation'].update(metadataDecision='ALLOW'))
        self.rejected()

    def test_file_safety_promoted(self):
        self.edit(lambda d: d['caseExamples'][0]['recordedSyntheticObservation'].update(fileContentSafety='SAFE'))
        self.rejected()

    def test_upload_permission_promoted(self):
        self.edit(lambda d: d['caseExamples'][0]['recordedSyntheticObservation'].update(uploadAuthorization='ALLOW'))
        self.rejected()

    def test_original_execution_promoted(self):
        self.edit(lambda d: d['caseExamples'][0].update(originalExecutionState='EXECUTED'))
        self.rejected()

    def test_learner_answer_invented(self):
        self.edit(lambda d: d['questionPractice'][0].update(learnerAnswer='P1은 안전하다.'))
        self.rejected()

    def test_learner_completion_invented(self):
        self.edit(lambda d: d.update(learnerCompletion='COMPLETE'))
        self.rejected()

    def test_score_invented(self):
        self.edit(lambda d: d.update(score=100))
        self.rejected()

    def test_independent_schema_rejects_approval_and_learner_promotions(self):
        from jsonschema import Draft202012Validator
        validator = Draft202012Validator(workbook.load(self.root / workbook.DIR / 'worksheet.schema.json'))
        base = workbook.load(self.root / workbook.DIR / 'worksheet.json')
        changes = [lambda d: d.update(publishable=True), lambda d: d.update(expertApproval='APPROVED'),
                   lambda d: d.update(canonicalId='concept:fake'), lambda d: d.update(officialMappings=['fake']),
                   lambda d: d.update(rightsApproval='APPROVED'), lambda d: d.update(programmeType='credential'),
                   lambda d: d['reportTemplate'].update(observationsAndEvidence='invented')]
        for i, change in enumerate(changes):
            with self.subTest(mutation=i):
                value = copy.deepcopy(base)
                change(value)
                self.assertFalse(validator.is_valid(value))

    def test_source_pointer_swapped(self):
        self.edit(lambda d: d['sections'][0].update(sourceObjectivePointer=d['sections'][1]['sourceObjectivePointer']))
        self.rejected('WORKSHEET_SOURCE_OR_SCOPE_DRIFT')

    def test_reused_question_id_changed(self):
        self.edit(lambda d: d['questionPractice'][0].update(questionId='editorial:question:invented'))
        self.rejected('WORKSHEET_SOURCE_OR_SCOPE_DRIFT')

    def test_worked_report_actual_upload_claim_invented(self):
        self.edit(lambda d: d['workedReport'].update(observationsAndEvidence='실제 서비스에서 업로드 인가를 검증했다.'))
        self.rejected('WORKSHEET_SOURCE_OR_SCOPE_DRIFT')

    def test_original_receipt_modified(self):
        file = self.root / workbook.PACKAGE / 'execution.receipt.json'
        value = workbook.load(file)
        value['actualUploadAuthorization'] = 'PASS'
        file.write_text(json.dumps(value))
        self.rejected('PARENT_INPUT_CHANGED')

    def test_manifest_modified(self):
        file = self.root / workbook.DIR / 'source-pins.json'
        value = workbook.load(file)
        value['files'] = []
        file.write_text(json.dumps(value))
        self.rejected('MANIFEST_CHANGED')

    def test_schema_weakened(self):
        file = self.root / workbook.DIR / 'worksheet.schema.json'
        value = workbook.load(file)
        value['additionalProperties'] = True
        file.write_text(json.dumps(value))
        self.rejected('SCHEMA_CHANGED')

    def test_rendered_workbook_drift(self):
        file = self.root / workbook.DIR / 'workbook.ko.md'
        file.write_text(file.read_text().replace('NOT_EVALUATED', 'SAFE', 1))
        self.rejected('WORKBOOK_RENDER_DRIFT')

    def test_duplicate_json_key(self):
        file = self.root / workbook.DIR / 'worksheet.json'
        file.write_text('{"format":"duplicate",' + file.read_text()[1:])
        self.rejected('DUPLICATE_JSON_KEY')

    def test_package_count_inflated(self):
        self.edit(lambda d: d['counts'].update(newPackages=1))
        self.rejected('WORKSHEET_SOURCE_OR_SCOPE_DRIFT')

    def test_all_learner_fields_remain_blank(self):
        value = workbook.load(self.root / workbook.DIR / 'worksheet.json')
        for s in value['sections']:
            self.assertIsNone(s['learnerExplanation'])
        for q in value['questionPractice']:
            self.assertIsNone(q['learnerAnswer'])
        for case in value['caseExamples']:
            self.assertIsNone(case['learnerPrediction'])
            self.assertIsNone(case['learnerObservation'])
        self.assertTrue(all(x is None for x in value['reportTemplate'].values()))
        self.assertTrue(all(x['learnerAnswer'] is None for x in value['selfCheck']))


if __name__ == '__main__':
    unittest.main()
