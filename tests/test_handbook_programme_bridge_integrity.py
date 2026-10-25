"""Mutation regressions for source lineage, audience scope and publication boundaries."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from handbook_programme_bridge import DIRECTORY, safe_path, validate


class HandbookBridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads((ROOT / DIRECTORY / 'bridge.json').read_text())
        cls.snapshot = json.loads((ROOT / DIRECTORY / 'source-values.json').read_text())

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        shutil.copytree(ROOT / DIRECTORY, self.root / DIRECTORY)
        paths = {self.manifest['registry']['path'], self.manifest['statusSource']['path'], 'content/CANDIDATE_MODULE_INDEX.json'}
        paths.update(p['path'] for p in self.manifest['practiceFiles'])
        paths.update(p['path'] for programme in self.manifest['programmes'] for p in programme['repositoryPackages'])
        for relative in paths:
            target = self.root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, target)

    def mutate_json(self, name, operation):
        path = self.root / DIRECTORY / name
        value = json.loads(path.read_text())
        operation(value)
        path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')

    def assert_rejected(self, code=None):
        result = validate(self.root)
        self.assertEqual(result['status'], 'FAIL')
        if code:
            self.assertIn(code, result['errors'])

    def test_original_passes(self):
        result = validate(self.root)
        self.assertEqual(result['status'], 'PASS', result)
        self.assertEqual(result['counts']['questionVariants'], 12)

    def test_program_type_cannot_be_promoted_to_credential(self):
        self.mutate_json('bridge.json', lambda m: next(p for p in m['programmes'] if p['type'] == 'program').update(type='credential'))
        self.assert_rejected('PROGRAMME_SET_INVALID')

    def test_wrong_programme_binding_rejected(self):
        self.mutate_json('bridge.json', lambda m: m['readingBindings'][0].update(programmeId='cred:cppg'))
        self.assert_rejected('AUDIENCE_BINDING_CHANGED')

    def test_official_mapping_claim_rejected(self):
        self.mutate_json('bridge.json', lambda m: m['readingBindings'][0].update(bindingKind='mappedTo', officialCriterionVersion='2026'))
        self.assert_rejected('AUDIENCE_BINDING_CHANGED')

    def test_canonical_identity_rejected(self):
        self.mutate_json('bridge.json', lambda m: m['readingBindings'][0].update(canonicalRelationId='canonical:1'))
        self.assert_rejected('AUDIENCE_BINDING_CHANGED')

    def test_publication_flag_rejected(self):
        self.mutate_json('bridge.json', lambda m: m.update(publishable=True))
        self.assert_rejected('PUBLICATION_BOUNDARY_INVALID')

    def test_syllabus_completion_rejected(self):
        self.mutate_json('bridge.json', lambda m: m['programmes'][0].update(complete=True, overallSyllabusProgressPercent=100))
        self.assert_rejected('COVERAGE_CLAIM_INVALID')

    def test_lost_reading_rejected(self):
        self.mutate_json('bridge.json', lambda m: m['readingBindings'].pop())
        self.assert_rejected('READING_SET_INVALID')

    def test_wrong_shared_concept_rejected(self):
        self.mutate_json('bridge.json', lambda m: m['conceptIndex'][0].update(programmeIds=['cred:cppg']))
        self.assert_rejected('CONCEPT_INDEX_INVALID')

    def test_duplicate_concept_cannot_hide_missing_concept(self):
        self.mutate_json('bridge.json', lambda m: m['conceptIndex'].__setitem__(1, m['conceptIndex'][0]))
        self.assert_rejected('CONCEPT_INDEX_INVALID')

    def test_candidate_module_paths_cannot_be_reassigned(self):
        self.mutate_json('bridge.json', lambda m: m['programmes'][0].update(candidateModulePaths=['content/drafts/info-process-engineer/c01/module.json']))
        self.assert_rejected('CANDIDATE_MODULE_INDEX_INVALID')

    def test_source_text_mutation_rejected(self):
        def change(s):
            s['records'][0]['value']['lessons'][0]['questions'][0]['answer'] = '승인 완료'
        self.mutate_json('source-values.json', change)
        self.assert_rejected('SOURCE_SNAPSHOT_CHANGED')

    def test_td07_objective_links_not_assumed_by_ordinal(self):
        def change(s):
            domain = next(r['value'] for r in s['records'] if r['pointer'] == '/sevenTrackDomainContent')
            lesson = next(l for l in domain['lessons'] if l['code'] == 'TD07')
            # Source Q1 assesses both objectives; Q2 assesses objective 1 only.
            self.assertEqual(len(lesson['questions'][0]['objectiveIds']), 2)
            self.assertEqual(lesson['questions'][1]['objectiveIds'], [lesson['objectiveIds'][0]])
            lesson['questions'][1]['objectiveIds'] = [lesson['objectiveIds'][1]]
        self.mutate_json('source-values.json', change)
        self.assert_rejected('QUESTION_RECIPROCITY_INVALID')

    def test_learner_completion_invention_rejected(self):
        def change(s):
            s['records'][0]['value']['lessons'][0]['worksheet'].update(learnerState='COMPLETED', score=100)
        self.mutate_json('source-values.json', change)
        self.assert_rejected('LEARNER_EVIDENCE_INVALID')

    def test_text_variant_cannot_be_erased(self):
        self.mutate_json('question-reconciliation.json', lambda r: r['variants'].pop())
        self.assert_rejected('RECONCILIATION_CHANGED')

    def test_human_review_cannot_be_invented(self):
        self.mutate_json('question-reconciliation.json', lambda r: r['variants'][0].update(reviewer='approved', decision='ACCEPT'))
        self.assert_rejected('RECONCILIATION_CHANGED')

    def test_existing_github_question_change_requires_reconciliation(self):
        path = self.root / self.manifest['practiceFiles'][0]['path']
        data = json.loads(path.read_text())
        data['questions'][0]['modelAnswer'] = '변경된 답안'
        path.write_text(json.dumps(data, ensure_ascii=False))
        self.assert_rejected('PRACTICE_INPUT_CHANGED')

    def test_existing_package_change_requires_review(self):
        pin = next(p for programme in self.manifest['programmes'] for p in programme['repositoryPackages'])
        path = self.root / pin['path']
        path.write_bytes(path.read_bytes() + b'\n')
        self.assert_rejected('PACKAGE_INPUT_CHANGED')

    def test_historical_execution_receipt_tamper_rejected(self):
        path = self.root / DIRECTORY / 'domain-shell-execution-validation.json'
        path.write_bytes(path.read_bytes() + b'\n')
        self.assert_rejected('HISTORICAL_RECEIPT_CHANGED')

    def test_rendered_content_must_match_imported_text(self):
        page = self.root / DIRECTORY / 'courses' / (self.manifest['programmes'][0]['uiCourseId'] + '.ko.md')
        page.write_text(page.read_text() + '\n추가된 무검토 문장\n')
        self.assert_rejected('RENDERED_COURSE_CHANGED')

    def test_path_traversal_and_symlink_rejected(self):
        for name in ['../outside', '/tmp/outside', 'content/../../outside', 'content\\outside']:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'UNSAFE_PATH'):
                safe_path(self.root, name)
        (self.root / 'escape').symlink_to(self.root.parent, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'UNSAFE_PATH'):
            safe_path(self.root, 'escape/outside')

    def test_duplicate_json_keys_rejected(self):
        path = self.root / DIRECTORY / 'bridge.json'
        path.write_text(path.read_text().replace('"publishable": false', '"publishable": false, "publishable": false'))
        self.assert_rejected('DUPLICATE_JSON_KEY')


if __name__ == '__main__':
    unittest.main()
