"""Declared lesson definitions cannot disappear with matching index counts."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from content_integrity import Checker, validate_repository
from editorial_validation import validate_editorial


class LessonDefinitionCoverageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        shutil.copytree(ROOT / 'content', self.root / 'content')
        self.directory = self.root / 'content/drafts/info-process-engineer'
        self.load('c12')

    def load(self, name):
        self.path = self.directory / name / 'module.json'
        self.module = json.loads(self.path.read_text())
        self.practice_path = self.path.parent / self.module['files']['practice']
        self.practice = json.loads(self.practice_path.read_text())

    def save(self):
        self.path.write_text(json.dumps(self.module, ensure_ascii=False, indent=2) + '\n')
        self.practice_path.write_text(json.dumps(self.practice, ensure_ascii=False, indent=2) + '\n')
        ip = self.root / 'content/CANDIDATE_MODULE_INDEX.json'
        index = json.loads(ip.read_text())
        row = next(r for r in index['modules'] if r['candidateId'] == self.module['conceptBinding']['candidateId'])
        for role, path in (('metadata', self.path), ('practice', self.practice_path)):
            raw = path.read_bytes()
            row['files'][role]['blobSha'] = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        counts = {'cards': sum(a['id'].startswith('FC') for a in self.module['assetReviewRecords']),
                  'questions': len(self.practice['questions']), 'exercises': len(self.practice['exercises']),
                  'objectives': len(self.module['learningObjectives'])}
        for local, total in (('cards', 'repositoryCards'), ('questions', 'repositoryQuestions'),
                             ('exercises', 'repositoryExercises'), ('objectives', 'repositoryObjectives')):
            index['counts'][total] += counts[local] - row['repositoryCounts'][local]
        index['counts']['assetHoldRecords'] += len(self.module['assetReviewRecords']) - row['assetHoldRecords']
        row['repositoryCounts'] = counts
        row['assetHoldRecords'] = len(self.module['assetReviewRecords'])
        ip.write_text(json.dumps(index, ensure_ascii=False, indent=2) + '\n')

    def reject(self, code='LESSON_DEFINITION_COVERAGE_MISMATCH'):
        result = validate_repository(self.root, require_index=True)
        self.assertEqual(result['status'], 'FAIL')
        codes = {e['code'] for e in result['errors']}
        self.assertIn(code, codes, result['errors'])
        self.assertFalse(any('HASH_MISMATCH' in c for c in codes), result['errors'])
        self.assertNotIn('INDEX_COUNTS_MISMATCH', codes)
        self.assertNotIn('INDEX_TOTAL_MISMATCH', codes)
        return result

    def test_normal_603_relations_619_owners_and_shared_owner_once_are_read_only(self):
        before = {p: p.read_bytes() for p in (self.root / 'content/drafts').rglob('*') if p.is_file()}
        with patch('socket.socket', side_effect=AssertionError('no network')), \
             patch('subprocess.Popen', side_effect=AssertionError('no example execution')):
            result = validate_repository(self.root, require_index=True)
        self.assertEqual(result['status'], 'PASS', result['errors'])
        self.assertEqual(result['definitionCoverageModulesChecked'], 17)
        self.assertEqual(result['lessonDefinitionRequirementsChecked'], 603)
        self.assertEqual(result['linkedSharedDefinitionsChecked'], 1)
        self.assertEqual(result['moduleEditorialDefinitionIdsChecked'], 619)
        self.assertEqual(result['sharedExercisesChecked'], 1)
        self.assertEqual(result['assetRecordsChecked'], 845)
        self.assertEqual(len(result['technicalSourceCaptureHolds']), 7)
        self.assertEqual(len(result['warnings']), 9)
        self.assertEqual(before, {p: p.read_bytes() for p in before})

    def test_card_removal_with_matching_index_fails(self):
        self.module['assetReviewRecords'] = [a for a in self.module['assetReviewRecords'] if a['id'] != 'FC6']
        self.save()
        self.reject()

    def test_all_card_rows_removal_with_matching_counts_fails(self):
        self.module['assetReviewRecords'] = [a for a in self.module['assetReviewRecords'] if not a['id'].startswith('FC')]
        self.save()
        self.reject()

    def test_card_cannot_disappear_by_retagging_as_supplement(self):
        next(a for a in self.module['assetReviewRecords'] if a['id'] == 'FC6')['id'] = 'SUPPLEMENT'
        self.save()
        self.reject()

    def test_block_and_rights_row_cannot_both_disappear(self):
        self.module['contentBlocks'] = [b for b in self.module['contentBlocks'] if b['id'] != 'B16']
        self.module['assetReviewRecords'] = [a for a in self.module['assetReviewRecords'] if a['id'] != 'B16']
        self.save()
        self.reject()

    def remove_item(self, key):
        item = self.practice[key].pop()
        self.module['assetReviewRecords'] = [a for a in self.module['assetReviewRecords'] if a['id'] not in item['assetIds']]
        field = 'questionMaxPoints' if key == 'questions' else 'exerciseMaxPoints'
        self.practice['scoring'][field] -= item['rubric']['maxPoints']
        self.practice['scoring']['totalMaxPoints'] -= item['rubric']['maxPoints']
        self.save()

    def test_question_pair_and_score_removal_with_matching_index_fails(self):
        self.remove_item('questions')
        self.reject()

    def test_exercise_pair_and_score_removal_with_matching_index_fails(self):
        self.remove_item('exercises')
        self.reject()

    def test_missing_objective_is_checked_without_requiring_question_references(self):
        self.module['learningObjectives'].pop()
        checker = Checker(self.root)
        snapshot = json.loads((self.path.parent / self.module['integratedSource']['snapshotFile']).read_text())
        owner = next(e['id'] for e in snapshot['entities'] if e['kind'] == 'Lesson')
        checker.definition_coverage(self.module, self.practice, snapshot, owner, self.path)
        self.assertIn('LESSON_DEFINITION_COVERAGE_MISMATCH', {e['code'] for e in checker.errors})

    def test_c03_declared_shared_exercise_is_a_reference_and_not_local_points(self):
        self.load('c03')
        checker = Checker(self.root)
        checker.module(self.path)
        self.assertEqual(checker.errors, [])
        self.assertEqual(len(checker.shared_definition_links), 1)
        self.assertEqual(len(self.practice['exercises']), 2)
        self.assertNotIn(checker.shared_definition_links[0][0], checker.editorial_ids)

    def test_c03_shared_link_removal_is_not_inferred_from_context_snapshot(self):
        self.load('c03')
        self.module.pop('linkedSharedExercises')
        self.save()
        self.reject()

    def test_shared_link_cannot_borrow_a_local_module_exercise(self):
        self.load('c03')
        link = self.module['linkedSharedExercises'][0]
        link.update(file='practice.ko.json', jsonPointer='/exercises/0', targetId=self.practice['exercises'][0]['id'])
        self.save()
        self.reject('SHARED_DEFINITION_LINK_INVALID')

    def test_shared_link_cannot_use_different_metadata_owner(self):
        self.load('c03')
        self.module['linkedSharedExercises'][0]['metadata'] = '../c12/module.json'
        self.save()
        self.reject('SHARED_DEFINITION_LINK_INVALID')

    def test_shared_link_duplicate_is_rejected(self):
        self.load('c03')
        self.module['linkedSharedExercises'].append(copy.deepcopy(self.module['linkedSharedExercises'][0]))
        self.save()
        self.reject('SHARED_DEFINITION_LINK_INVALID')

    def test_shared_definition_cannot_be_counted_as_module_points(self):
        self.load('c03')
        self.module['linkedSharedExercises'][0]['includedInModulePoints'] = True
        self.save()
        self.reject('SHARED_DEFINITION_LINK_INVALID')

    def test_shared_boolean_guard_rejects_integer_zero(self):
        self.load('c03')
        self.module['linkedSharedExercises'][0]['includedInModuleExerciseCount'] = 0
        self.save()
        self.reject('SHARED_DEFINITION_LINK_INVALID')

    def test_malformed_shared_collection_rejected(self):
        self.load('c03')
        self.module['linkedSharedExercises'] = {}
        self.save()
        self.reject('SHARED_DEFINITION_LINK_INVALID')

    def test_contextual_entities_are_not_all_forced_into_module_definitions(self):
        self.load('c03')
        snapshot = json.loads((self.path.parent / self.module['integratedSource']['snapshotFile']).read_text())
        snapshot['entities'].append({'id': 'editorial:flashcard:context-only', 'kind': 'Flashcard'})
        checker = Checker(self.root)
        owner = next(e['id'] for e in snapshot['entities'] if e['kind'] == 'Lesson')
        checker.definition_coverage(self.module, self.practice, snapshot, owner, self.path)
        self.assertEqual(checker.errors, [])

    def test_reordered_definition_lists_and_assets_preserve_coverage(self):
        self.module['learningObjectives'].reverse()
        self.module['assetReviewRecords'].reverse()
        self.save()
        result = validate_repository(self.root, require_index=True)
        self.assertEqual(result['status'], 'PASS', result['errors'])

    @unittest.skipUnless(importlib.util.find_spec("jsonschema"), "NOT_RUN: pinned full engine unavailable")
    def test_new_aggregate_rejects_card_deletion_despite_full_schema_and_stability_pass(self):
        self.module['assetReviewRecords'] = [a for a in self.module['assetReviewRecords'] if a['id'] != 'FC6']
        self.save()
        result = validate_editorial(self.root)
        self.assertEqual(result['status'], 'FAIL')
        self.assertIn('LESSON_DEFINITION_COVERAGE_MISMATCH', result['gates']['editorial']['errorCodes'])
        self.assertEqual(result['gates']['fullSchema']['fullSchemaEngine'], 'PASS')
        self.assertEqual(result['gates']['fullSchema']['documents'], 71)
        self.assertEqual(result['gates']['inputStability']['status'], 'PASS')


def invalid_list(field, value):
    def test(self):
        snapshot = json.loads((self.path.parent / self.module['integratedSource']['snapshotFile']).read_text())
        lesson = next(e for e in snapshot['entities'] if e['kind'] == 'Lesson')
        if value == 'DUPLICATE':
            lesson[field].append(lesson[field][0])
        else:
            lesson[field] = copy.deepcopy(value)
        checker = Checker(self.root)
        checker.definition_coverage(self.module, self.practice, snapshot, lesson['id'], self.path)
        self.assertIn('LESSON_DEFINITION_LIST_INVALID', {e['code'] for e in checker.errors})
    return test

for field in ('objectiveIds', 'contentBlockIds', 'questionIds', 'practiceIds', 'flashcardIds'):
    for name, value in [('missing', None), ('scalar', 'editorial:question:scalar'),
                        ('wrong_role', ['editorial:reference:wrong-role']), ('duplicate', 'DUPLICATE')]:
        setattr(LessonDefinitionCoverageTests, 'test_invalid_' + field + '_' + name, invalid_list(field, value))

if __name__ == '__main__':
    unittest.main()
