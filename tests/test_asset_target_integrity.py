"""Valid captures and existing files cannot hide a misdirected asset review row."""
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

requires_engine = unittest.skipUnless(importlib.util.find_spec('jsonschema'),
                                     'NOT_RUN: pinned full schema engine unavailable')
CASES = [
    ('lesson_file', 'LESSON', 'answers.ko.md', None, 'ASSET_ROLE_TARGET_MISMATCH'),
    ('question_file', 'Q1', 'answers.ko.md', 'q1', 'ASSET_ROLE_TARGET_MISMATCH'),
    ('exercise_file', 'EX1', 'answers.ko.md', 'ex1', 'ASSET_ROLE_TARGET_MISMATCH'),
    ('block_file', 'B1', 'answers.ko.md', 'q1', 'ASSET_ROLE_TARGET_MISMATCH'),
    ('card_file', 'FC1', 'answers.ko.md', 'q1', 'ASSET_ROLE_TARGET_MISMATCH'),
    ('block_anchor', 'B1', 'lesson.ko.md', 'block-2', 'CONTENT_BLOCK_ANCHOR_MISMATCH'),
]


class AssetTargetIntegrityTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        shutil.copytree(ROOT / 'content', self.root / 'content')
        self.path = self.root / 'content/drafts/info-process-engineer/c12/module.json'
        self.module = json.loads(self.path.read_text())

    def asset(self, asset_id):
        return next(a for a in self.module['assetReviewRecords'] if a['id'] == asset_id)

    def save(self):
        self.path.write_text(json.dumps(self.module, ensure_ascii=False, indent=2) + '\n')
        path = self.root / 'content/CANDIDATE_MODULE_INDEX.json'
        index = json.loads(path.read_text())
        row = next(r for r in index['modules'] if r['candidateId'] == 'C12')
        raw = self.path.read_bytes()
        row['files']['metadata']['blobSha'] = hashlib.sha1(
            b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        path.write_text(json.dumps(index, ensure_ascii=False, indent=2) + '\n')

    def corrupt(self, case):
        _, asset_id, target, fragment, _ = case
        asset = self.asset(asset_id)
        asset['file'] = target
        asset.pop('jsonPointer', None)
        asset['fragment'] = fragment
        self.save()

    def check_module(self):
        checker = Checker(self.root)
        checker.module(self.path)
        return checker.errors

    def test_current_modules_supplementary_assets_and_legacy_fragments_are_preserved(self):
        before = {p: p.read_bytes() for p in (self.root / 'content/drafts').rglob('*') if p.is_file()}
        with patch('socket.socket', side_effect=AssertionError('no network')), \
             patch('subprocess.Popen', side_effect=AssertionError('no example execution')):
            result = validate_repository(self.root, require_index=True)
        self.assertEqual(result['errors'], [])
        self.assertEqual(result['modulesChecked'], 17)
        self.assertEqual(result['assetRecordsChecked'], 848)
        self.assertEqual(result['moduleEditorialDefinitionIdsChecked'], 619)
        self.assertEqual(before, {p: p.read_bytes() for p in before})
        self.assertFalse(result['publishable'])

    def test_equivalent_relative_and_encoded_paths_keep_same_role_target(self):
        for asset_id, target in [('LESSON', './lesson.ko.md'), ('FC1', 'lesson%2Eko.md'),
                                 ('Q1', './practice.ko.json'), ('EX1', 'practice%2Eko.json')]:
            self.asset(asset_id)['file'] = target
        self.save()
        self.assertEqual(self.check_module(), [])

    def test_block_fragment_in_file_url_matches_declared_anchor(self):
        self.asset('B1')['file'] = 'lesson.ko.md#block%2D1'
        self.asset('B1').pop('fragment', None)
        self.save()
        self.assertEqual(self.check_module(), [])

    def test_missing_block_fragment_cannot_cover_declared_section(self):
        self.asset('B1').pop('fragment')
        self.save()
        self.assertIn('CONTENT_BLOCK_ANCHOR_MISMATCH', {e['code'] for e in self.check_module()})

    def test_equivalent_practice_path_cannot_omit_item_pointer(self):
        self.asset('Q1')['file'] = './practice.ko.json'
        self.asset('Q1').pop('jsonPointer')
        self.save()
        self.assertIn('ASSET_POINTER_REQUIRED', {e['code'] for e in self.check_module()})

    def test_equivalent_practice_path_cannot_point_to_another_question(self):
        self.asset('Q1')['file'] = './practice.ko.json'
        self.asset('Q1').pop('jsonPointer')
        self.asset('Q1')['fragment'] = '/questions/1'
        self.save()
        self.assertIn('ASSET_POINTER_TARGET_MISMATCH', {e['code'] for e in self.check_module()})

    def test_block_asset_must_follow_explicit_block_file_declaration(self):
        self.module['contentBlocks'][0]['file'] = '../c13/lesson.ko.md'
        self.save()
        self.assertIn('ASSET_ROLE_TARGET_MISMATCH', {e['code'] for e in self.check_module()})

    def test_another_module_lesson_is_not_this_module_lesson_asset(self):
        self.asset('LESSON')['file'] = '../c13/lesson.ko.md'
        self.save()
        self.assertIn('ASSET_ROLE_TARGET_MISMATCH', {e['code'] for e in self.check_module()})


def target_case(case, aggregate=False):
    def test(self):
        self.corrupt(case)
        if aggregate:
            result = validate_editorial(self.root)
            self.assertEqual(result['status'], 'FAIL')
            self.assertIn(case[4], result['gates']['editorial']['errorCodes'])
            self.assertEqual(result['gates']['fullSchema']['fullSchemaEngine'], 'PASS')
            self.assertEqual(result['gates']['fullSchema']['documents'], 71)
            self.assertEqual(result['gates']['inputStability']['status'], 'PASS')
            self.assertEqual(result['remoteCI'], 'NOT_ASSESSED')
            self.assertFalse(result['publishable'])
        else:
            codes = {e['code'] for e in self.check_module()}
            self.assertIn(case[4], codes)
            self.assertFalse(any('HASH_MISMATCH' in code for code in codes))
    return requires_engine(test) if aggregate else test


for case in CASES:
    setattr(AssetTargetIntegrityTests, 'test_reject_' + case[0], target_case(case))
    setattr(AssetTargetIntegrityTests, 'test_aggregate_reject_' + case[0], target_case(case, aggregate=True))


def kind_case(asset_id):
    def test(self):
        self.asset(asset_id)['kind'] = 'explanation' if asset_id != 'Q1-EXPLANATION' else 'question'
        self.save()
        self.assertIn('ASSET_ROLE_TARGET_MISMATCH', {e['code'] for e in self.check_module()})
    return test


for asset_id in ('LESSON', 'B1', 'FC1', 'Q1', 'EX1', 'Q1-EXPLANATION'):
    setattr(AssetTargetIntegrityTests, 'test_reject_kind_' + asset_id.replace('-', '_').lower(), kind_case(asset_id))


if __name__ == '__main__':
    unittest.main()
