"""Definition ownership is unique; captured copies and references may repeat."""
import copy
from collections import Counter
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

requires_engine = unittest.skipUnless(importlib.util.find_spec('jsonschema'), 'NOT_RUN: pinned full engine unavailable')


class EditorialDefinitionIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        shutil.copytree(ROOT / 'content', self.root / 'content')
        self.directory = self.root / 'content/drafts/info-process-engineer'

    def module(self, candidate='c12'):
        path = self.directory / candidate / 'module.json'
        return path, json.loads(path.read_text(encoding="utf-8"))

    def save_module(self, path, module):
        path.write_text(json.dumps(module, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        # Defects must survive the existing index byte guard to reach ownership.
        index_path = self.root / 'content/CANDIDATE_MODULE_INDEX.json'
        index = json.loads(index_path.read_text(encoding="utf-8"))
        row = next(r for r in index['modules'] if self.root / 'content' / r['files']['metadata']['path'] == path)
        raw = path.read_bytes()
        row['files']['metadata']['blobSha'] = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        index_path.write_text(json.dumps(index, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    def bind_card(self, target_module='c12', target_id='FC2', source_module='c12'):
        source_path, source = self.module(source_module)
        path, target = self.module(target_module)
        original = next(a for a in source['assetReviewRecords'] if a['id'] == 'FC1')
        asset = next(a for a in target['assetReviewRecords'] if a['id'] == target_id)
        for key in ('sourceEntityId', 'sourceReference', 'currentSourceReference'):
            asset[key] = copy.deepcopy(original[key])
        if source_path.parent != path.parent:
            for key in ('sourceReference', 'currentSourceReference'):
                asset[key]['snapshotFile'] = '../' + source_path.parent.name + '/' + asset[key]['snapshotFile']
        self.save_module(path, target)

    def codes(self, result):
        return {e['code'] for e in result['errors']}

    def reject(self, code):
        result = validate_repository(self.root, require_index=True)
        self.assertEqual(result['status'], 'FAIL')
        self.assertIn(code, self.codes(result), result['errors'])
        self.assertFalse(any('HASH_MISMATCH' in e['code'] for e in result['errors']), result['errors'])
        return result

    def test_pinned_content_has_byte_preserving_git_attribute(self):
        # The index contains byte-pinned module files across the draft subtree;
        # a catalog-only exception cannot protect these from core.autocrlf=true.
        attrs = (ROOT / ".gitattributes").read_text(encoding="utf-8").splitlines()
        self.assertIn("content/** -text", attrs)

    def test_normal_619_module_definitions_are_unique_read_only_and_offline(self):
        before = {p: p.read_bytes() for p in (self.root / 'content/drafts').rglob('*') if p.is_file()}
        checker = Checker(self.root)
        with patch('socket.socket', side_effect=AssertionError('no network')), \
             patch('subprocess.Popen', side_effect=AssertionError('no lesson execution')):
            result = checker.run(require_index=True)
        self.assertEqual(result['status'], 'PASS', result['errors'])
        self.assertEqual(result['moduleEditorialDefinitionIdsChecked'], 619)
        self.assertEqual(Counter(eid.split(':')[1] for eid in checker.editorial_ids),
                         {'lesson': 17, 'objective': 71, 'block': 231, 'question': 166, 'practice': 34, 'flashcard': 100})
        self.assertEqual(result['assetRecordsChecked'], 848)
        self.assertEqual(result['sharedExercisesChecked'], 1)
        self.assertFalse(result['publishable'])
        self.assertEqual(before, {p: p.read_bytes() for p in before})

    def test_two_cards_in_one_module_cannot_own_the_same_id(self):
        self.bind_card()
        self.reject('DUPLICATE_EDITORIAL_ID')

    def test_cards_in_different_modules_cannot_own_the_same_id(self):
        self.bind_card('c13', 'FC1', 'c12')
        self.reject('DUPLICATE_EDITORIAL_ID')

    def test_root_lesson_identity_cannot_diverge_from_asset_and_capture(self):
        path, module = self.module()
        module['editorialEntityId'] = 'editorial:lesson:unbound-identity'
        self.save_module(path, module)
        self.reject('LESSON_IDENTITY_MISMATCH')

    def test_lesson_asset_cannot_borrow_a_different_valid_lesson_capture(self):
        path, module = self.module()
        _, other = self.module('c13')
        source = next(a for a in other['assetReviewRecords'] if a['id'] == 'LESSON')
        asset = next(a for a in module['assetReviewRecords'] if a['id'] == 'LESSON')
        for key in ('sourceEntityId', 'sourceReference', 'currentSourceReference'):
            if key in source:
                asset[key] = copy.deepcopy(source[key])
        for key in ('sourceReference', 'currentSourceReference'):
            if key in asset:
                asset[key]['snapshotFile'] = '../c13/' + asset[key]['snapshotFile']
        self.save_module(path, module)
        self.reject('LESSON_IDENTITY_MISMATCH')

    def test_reference_without_asset_id_still_must_match_the_lesson_owner(self):
        path, module = self.module()
        _, other = self.module('c13')
        source = next(a for a in other['assetReviewRecords'] if a['id'] == 'LESSON')
        asset = next(a for a in module['assetReviewRecords'] if a['id'] == 'LESSON')
        asset.pop('sourceEntityId')
        for key in ('sourceReference', 'currentSourceReference'):
            if key in source:
                asset[key] = copy.deepcopy(source[key])
                asset[key]['snapshotFile'] = '../c13/' + asset[key]['snapshotFile']
        self.save_module(path, module)
        self.reject('LESSON_IDENTITY_MISMATCH')

    def test_historical_and_current_card_references_do_not_define_extra_owners(self):
        path, module = self.module()
        card = next(a for a in module['assetReviewRecords'] if a['id'] == 'FC1')
        self.assertEqual(card['sourceReference']['entityId'], card['currentSourceReference']['entityId'])
        card['sourceReferences'] = [copy.deepcopy(card['sourceReference']), copy.deepcopy(card['currentSourceReference'])]
        self.save_module(path, module)
        result = validate_repository(self.root, require_index=True)
        self.assertEqual(result['status'], 'PASS', result['errors'])
        self.assertEqual(result['moduleEditorialDefinitionIdsChecked'], 619)

    def test_legacy_c02_c03_owners_come_from_unique_captured_lessons_without_edits(self):
        checker = Checker(self.root)
        for name in ('c02', 'c03'):
            path, module = self.module(name)
            self.assertNotIn('editorialEntityId', module)
            snapshot = json.loads((path.parent / module['integratedSource']['snapshotFile']).read_text(encoding="utf-8"))
            before = copy.deepcopy((module, snapshot))
            checker.lesson_identity(module, snapshot, path)
            self.assertEqual(before, (module, snapshot))
        self.assertEqual(checker.errors, [])
        self.assertEqual(len(checker.editorial_ids), 2)

    def test_legacy_owner_is_not_guessed_when_no_lesson_is_captured(self):
        path, module = self.module('c02')
        checker = Checker(self.root)
        checker.lesson_identity(module, {'entities': []}, path)
        self.assertIn('LESSON_OWNER_UNRESOLVED', self.codes({'errors': checker.errors}))
        self.assertEqual(checker.editorial_ids, set())

    def test_legacy_owner_is_not_guessed_from_multiple_lessons(self):
        path, module = self.module('c02')
        snapshot = json.loads((path.parent / module['integratedSource']['snapshotFile']).read_text(encoding="utf-8"))
        other = copy.deepcopy(next(e for e in snapshot['entities'] if e['kind'] == 'Lesson'))
        other['id'] = 'editorial:lesson:extra-context'
        snapshot['entities'].append(other)
        checker = Checker(self.root)
        checker.lesson_identity(module, snapshot, path)
        self.assertIn('LESSON_OWNER_UNRESOLVED', self.codes({'errors': checker.errors}))

    def test_explicit_owner_can_select_one_of_multiple_captured_lessons(self):
        path, module = self.module()
        snapshot = json.loads((path.parent / module['integratedSource']['snapshotFile']).read_text(encoding="utf-8"))
        other = copy.deepcopy(next(e for e in snapshot['entities'] if e['kind'] == 'Lesson'))
        other['id'] = 'editorial:lesson:extra-context'
        snapshot['entities'].append(other)
        checker = Checker(self.root)
        checker.lesson_identity(module, snapshot, path)
        self.assertEqual(checker.errors, [])
        self.assertEqual(checker.editorial_ids, {module['editorialEntityId']})

    def test_declared_owner_must_be_present_in_the_integrated_capture(self):
        path, module = self.module()
        checker = Checker(self.root)
        checker.lesson_identity(module, {'entities': []}, path)
        self.assertIn('LESSON_CAPTURE_IDENTITY_MISMATCH', self.codes({'errors': checker.errors}))

    def test_duplicate_lesson_definition_is_rejected_even_for_historical_metadata(self):
        path, module = self.module('c02')
        snapshot = json.loads((path.parent / module['integratedSource']['snapshotFile']).read_text(encoding="utf-8"))
        checker = Checker(self.root)
        checker.lesson_identity(module, snapshot, path)
        checker.lesson_identity(module, snapshot, path)
        self.assertIn('DUPLICATE_EDITORIAL_ID', self.codes({'errors': checker.errors}))

    def test_missing_optional_root_identity_can_use_the_existing_asset_identity(self):
        path, module = self.module()
        del module['editorialEntityId']
        self.save_module(path, module)
        result = validate_repository(self.root, require_index=True)
        self.assertEqual(result['status'], 'PASS', result['errors'])
        self.assertEqual(result['moduleEditorialDefinitionIdsChecked'], 619)

    @requires_engine
    def test_aggregate_duplicate_card_fails_with_valid_hashes_and_stable_inputs(self):
        self.bind_card('c13', 'FC1', 'c12')
        result = validate_editorial(self.root)
        self.assertEqual(result['status'], 'FAIL')
        self.assertIn('DUPLICATE_EDITORIAL_ID', result['gates']['editorial']['errorCodes'])
        self.assertEqual(result['gates']['fullSchema']['fullSchemaEngine'], 'PASS')
        self.assertEqual(result['gates']['fullSchema']['documents'], 71)
        self.assertEqual(result['gates']['inputStability']['status'], 'PASS')

    @requires_engine
    def test_aggregate_lesson_mismatch_fails_with_valid_hashes_and_stable_inputs(self):
        path, module = self.module()
        module['editorialEntityId'] = 'editorial:lesson:unbound-identity'
        self.save_module(path, module)
        result = validate_editorial(self.root)
        self.assertEqual(result['status'], 'FAIL')
        self.assertIn('LESSON_IDENTITY_MISMATCH', result['gates']['editorial']['errorCodes'])
        self.assertEqual(result['gates']['fullSchema']['fullSchemaEngine'], 'PASS')
        self.assertEqual(result['gates']['inputStability']['status'], 'PASS')


if __name__ == '__main__':
    unittest.main()
