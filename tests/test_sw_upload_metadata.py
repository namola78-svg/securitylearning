"""TD07 contract, evidence boundaries, and editorial mutation regressions."""
import copy
import importlib.util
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
import sw_upload_metadata_review as qa
from sw_object_authorization_review import strict_json, local_schema

spec = importlib.util.spec_from_file_location('td07_model', ROOT / qa.PACKAGE / 'model.py')
model = importlib.util.module_from_spec(spec)
spec.loader.exec_module(model)


class ContractTests(unittest.TestCase):
    def check(self, extension, size, decision, reason):
        self.assertEqual(model.validate_metadata(extension, size), {
            'metadataDecision': decision, 'reason': reason,
            'fileContentSafety': 'NOT_EVALUATED', 'uploadAuthorization': 'NOT_EVALUATED'})

    def test_p1_included_upper_boundary(self):
        self.check('.pdf', 1048576, 'ALLOW', 'METADATA_ALLOW')

    def test_p2_over_upper_boundary(self):
        self.check('.pdf', 1048577, 'REJECT', 'SIZE_RANGE')

    def test_p3_string_not_coerced(self):
        self.check('.pdf', '100', 'REJECT', 'SIZE_TYPE')

    def test_p4_bool_not_integer_contract(self):
        self.check('.pdf', True, 'REJECT', 'SIZE_TYPE')

    def test_lower_boundary(self):
        for size, decision, reason in [(1, 'ALLOW', 'METADATA_ALLOW'), (0, 'REJECT', 'SIZE_RANGE'), (-1, 'REJECT', 'SIZE_RANGE')]:
            with self.subTest(size=size):
                self.check('.pdf', size, decision, reason)

    def test_exact_integer_rejects_float_and_subclass(self):
        class DerivedInt(int):
            pass
        for size in [100.0, False, None, DerivedInt(100)]:
            with self.subTest(type=type(size).__name__):
                self.check('.pdf', size, 'REJECT', 'SIZE_TYPE')

    def test_extension_case_and_suffix_not_normalized(self):
        for extension in ['.PDF', '.pdf.exe', 'pdf', '', None]:
            with self.subTest(extension=extension):
                self.check(extension, 100, 'REJECT', 'EXTENSION')

    def test_allow_and_reject_never_claim_safety_or_permission(self):
        for size in [1, 1048576, 1048577, '100', True]:
            result = model.validate_metadata('.pdf', size)
            self.assertEqual(result['fileContentSafety'], 'NOT_EVALUATED')
            self.assertEqual(result['uploadAuthorization'], 'NOT_EVALUATED')
            self.assertNotIn('safe', result)
            self.assertNotIn('authorized', result)


class EditorialTests(unittest.TestCase):
    def setUp(self):
        self.p = qa.load(ROOT / qa.PACKAGE / 'learning-package.json')

    def test_complete_readonly_review(self):
        result = qa.review(ROOT)
        self.assertEqual(result['status'], 'PASS')
        self.assertEqual(result['newSyntheticCases'], 16)
        self.assertEqual(result['negativeControlsDetected'], 4)

    def test_original_not_run_and_new_execution_separate(self):
        _, td = qa.source_values(ROOT)
        receipt = qa.load(ROOT / qa.PACKAGE / 'execution.receipt.json')
        self.assertEqual(td['caseTable']['executionState'], 'AUTHOR_EXPECTATION_NOT_EXECUTED')
        self.assertEqual(receipt['newSyntheticExecution'], 'EXECUTED')
        self.assertEqual(receipt['originalLessonExecution'], 'NOT_RUN')
        self.assertEqual(receipt['actualUpload'], 'NOT_RUN')

    def test_expected_p1_to_p4_in_receipt(self):
        receipt = qa.load(ROOT / qa.PACKAGE / 'execution.receipt.json')
        rows = receipt['observations'][:4]
        self.assertEqual([x['code'] for x in rows], ['P1', 'P2', 'P3', 'P4'])
        self.assertEqual([x['observed']['reason'] for x in rows], ['METADATA_ALLOW', 'SIZE_RANGE', 'SIZE_TYPE', 'SIZE_TYPE'])
        self.assertEqual(type(rows[2]['input']['size']), str)
        self.assertEqual(type(rows[3]['input']['size']), bool)

    def test_dangling_relation_rejected(self):
        self.p['relations'][0]['target'] = 'editorial:concept:00000000-0000-5000-8000-000000000000'
        with self.assertRaisesRegex(ValueError, 'DANGLING_RELATION'):
            qa.validate_package(ROOT, self.p)

    def test_relation_target_kind_rejected(self):
        relation = next(r for r in self.p['relations'] if r['predicate'] == 'targetsObjective')
        relation['target'] = self.p['concepts'][0]['id']
        with self.assertRaisesRegex(ValueError, 'WRONG_RELATION_TARGET_KIND'):
            qa.validate_package(ROOT, self.p)

    def test_objective_path_gap_rejected(self):
        relation = next(r for r in self.p['relations'] if r['predicate'] == 'targetsObjective' and
                        any(e['id'] == r['source'] and e['kind'] == 'practice' for e in self.p['entities']))
        self.p['relations'].remove(relation)
        self.p['counts']['relations'] -= 1
        with self.assertRaisesRegex(ValueError, 'CONTENT_GRAPH_MISMATCH'):
            qa.validate_package(ROOT, self.p)

    def test_reused_objective_id_changed_rejected(self):
        self.p['objectives'][0]['id'] = self.p['objectives'][1]['id']
        with self.assertRaisesRegex(ValueError, 'OBJECTIVE_REUSE_CHANGED'):
            qa.validate_package(ROOT, self.p)

    def test_concept_definition_changed_rejected(self):
        self.p['concepts'][0]['definitionKo'] = '파일 안전성을 보장한다.'
        with self.assertRaisesRegex(ValueError, 'CONCEPT_REUSE_CHANGED'):
            qa.validate_package(ROOT, self.p)

    def test_wrong_locator_rejected(self):
        self.p['entities'][1]['locator']['jsonPointer'] = '/objectives/1'
        with self.assertRaisesRegex(ValueError, 'LOCATOR_VALUE_MISMATCH'):
            qa.validate_package(ROOT, self.p)

    def test_missing_rights_record_rejected(self):
        self.p['assetReviewRecords'].pop()
        with self.assertRaisesRegex(ValueError, 'RIGHTS_COVERAGE'):
            qa.validate_package(ROOT, self.p)

    def test_approval_promotions_rejected(self):
        mutations = [lambda p: p.update(publishable=True), lambda p: p.update(expertApproval='APPROVED'),
                     lambda p: p.update(officialMappings=['fake']), lambda p: p['programme'].update(type='credential'),
                     lambda p: p['entities'][0].update(canonicalId='fake'),
                     lambda p: p['relations'][0].update(canonicalRelationId='fake'),
                     lambda p: p['assetReviewRecords'][0].update(verificationDecision='APPROVED')]
        for mutate in mutations:
            with self.subTest(mutation=mutations.index(mutate)):
                value = copy.deepcopy(self.p)
                mutate(value)
                with self.assertRaisesRegex(ValueError, 'SCHEMA_INVALID'):
                    qa.validate_package(ROOT, value)

    def test_duplicate_json_and_external_schema_rejected(self):
        with self.assertRaisesRegex(ValueError, 'DUPLICATE_JSON_KEY'):
            strict_json('{"size":1,"size":2}')
        with self.assertRaisesRegex(ValueError, 'EXTERNAL_SCHEMA_REF'):
            local_schema({'$ref': 'https://example.invalid/schema'})

    def test_receipt_scope_forgery_rejected(self):
        receipt = qa.load(ROOT / qa.PACKAGE / 'execution.receipt.json')
        receipt['actualUploadAuthorization'] = 'PASS'
        forged = subprocess.CompletedProcess([], 0, json.dumps(receipt), '')
        with patch.object(qa.subprocess, 'run', return_value=forged):
            with self.assertRaisesRegex(ValueError, 'RECEIPT_MISMATCH'):
                qa.review(ROOT)

    def test_preserved_source_tampering_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / qa.PACKAGE
            folder.mkdir(parents=True)
            shutil.copyfile(ROOT / qa.PACKAGE / 'source-scope.json', folder / 'source-scope.json')
            pin = qa.load(folder / 'source-scope.json')['sourceFilePins'][0]
            file = root / pin['path']
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text('changed')
            with self.assertRaisesRegex(ValueError, 'SOURCE_CHANGED'):
                qa.review(root)

    def test_seven_package_accounting(self):
        before, after = qa.load(ROOT / qa.V6), qa.load(ROOT / qa.V7)
        self.assertEqual(before['counts']['independentPackages'], 6)
        self.assertEqual(after['counts']['independentPackages'], 7)
        self.assertEqual(after['manuscriptAccounting']['newStandaloneLessons'], 0)
        self.assertEqual(after['manuscriptAccounting']['reusedStandaloneLessons'], 1)
        self.assertEqual(len(after['objectivePaths']), 26)


if __name__ == '__main__':
    unittest.main()
