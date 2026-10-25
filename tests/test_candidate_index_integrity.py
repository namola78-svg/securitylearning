"""Existing module index must preserve identity, bindings, bytes and HOLD."""
import copy
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from content_integrity import Checker, validate_repository
from editorial_validation import validate_editorial

requires_engine = unittest.skipUnless(importlib.util.find_spec('jsonschema'), 'NOT_RUN: pinned engine unavailable')


class CandidateIndexIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        shutil.copytree(ROOT / 'content', self.root / 'content')
        self.path = self.root / 'content/CANDIDATE_MODULE_INDEX.json'
        self.value = json.loads(self.path.read_text())

    def write(self):
        self.path.write_text(json.dumps(self.value, ensure_ascii=False, indent=2) + '\n')

    def check_index(self, required=True):
        self.write()
        checker = Checker(self.root)
        checker.candidate_index(sorted((self.root / 'content/drafts').rglob('module.json')), required)
        return checker

    def assert_rejected(self, code):
        self.assertIn(code, {e['code'] for e in self.check_index().errors})

    def test_current_index_passes_without_rewriting_sources(self):
        before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in (self.root / 'content').rglob('*') if p.is_file()}
        result = validate_repository(self.root, require_index=True)
        self.assertEqual(result['status'], 'PASS', result['errors'])
        self.assertEqual(result['modulesChecked'], 17)
        self.assertEqual(result['assetRecordsChecked'], 843)
        self.assertFalse(result['publishable'])
        self.assertEqual(before, {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in before})

    def test_duplicate_complete_row_is_not_collapsed_into_a_set(self):
        self.value['modules'].append(copy.deepcopy(self.value['modules'][0]))
        self.assert_rejected('DUPLICATE_ID')
        self.assert_rejected('INDEX_DUPLICATE_MODULE_PATH')

    def test_distinct_path_spelling_cannot_alias_an_existing_module(self):
        self.value['modules'][1]['files']['metadata']['path'] = 'drafts/info-process-engineer/c01/../c01/module.json'
        self.assert_rejected('INDEX_DUPLICATE_MODULE_PATH')

    def test_duplicate_mapping_id_across_rows_is_rejected(self):
        self.value['modules'][1]['mappingCandidates'][0]['id'] = self.value['modules'][0]['mappingCandidates'][0]['id']
        self.assert_rejected('INDEX_DUPLICATE_MAPPING_ID')

    def test_missing_module_row_is_rejected(self):
        self.value['modules'].pop()
        self.assert_rejected('INDEX_MODULE_SET_MISMATCH')

    def test_missing_index_is_required_by_repository_check(self):
        self.path.unlink()
        result = validate_repository(self.root, require_index=True)
        self.assertIn('INDEX_REQUIRED', {e['code'] for e in result['errors']})
        # The explicit partial-fixture API remains useful for isolated modules.
        self.assertEqual(validate_repository(self.root, require_index=False)['status'], 'PASS')

    def test_cli_missing_index_exits_one_with_json_failure(self):
        self.path.unlink()
        run = subprocess.run([sys.executable, str(ROOT / 'scripts/content_integrity.py'), '--root', str(self.root)],
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, 1)
        self.assertIn('INDEX_REQUIRED', {e['code'] for e in json.loads(run.stdout)['errors']})

    @requires_engine
    def test_full_schema_cli_missing_index_exits_one_without_claiming_engine_failure(self):
        self.path.unlink()
        run = subprocess.run([sys.executable, str(ROOT / 'scripts/content_schema_validation.py'), '--root', str(self.root)],
                             capture_output=True, text=True)
        result = json.loads(run.stdout)
        self.assertEqual(run.returncode, 1)
        self.assertEqual(result['fullSchemaEngine'], 'PASS')
        self.assertEqual(result['schemaEngine']['documentCount'], 71)
        self.assertEqual(result['status'], 'FAIL')
        self.assertIn('INDEX_REQUIRED', {e['code'] for e in result['errors']})

    @requires_engine
    def test_aggregate_missing_index_fails_even_with_full_engine_available(self):
        self.path.unlink()
        result = validate_editorial(self.root)
        self.assertEqual(result['status'], 'FAIL')
        self.assertIn('INDEX_REQUIRED', result['gates']['editorial']['errorCodes'])
        self.assertEqual(result['gates']['inputStability']['status'], 'PASS')

    @requires_engine
    def test_aggregate_index_approval_is_rejected_even_when_input_is_stable(self):
        self.value['rightsStatus'] = 'APPROVED'
        self.write()
        result = validate_editorial(self.root)
        self.assertEqual(result['status'], 'FAIL')
        self.assertIn('INDEX_AUTHORITY_INVALID', result['gates']['editorial']['errorCodes'])
        self.assertEqual(result['gates']['inputStability']['status'], 'PASS')


# Independent corruptions of the actual index, never updates to authored data.
MUTATIONS = [
    ('candidate_id', ['modules', 0, 'candidateId'], 'C99', 'INDEX_ID_MISMATCH'),
    ('module_id', ['modules', 0, 'moduleId'], 'editorial:changed', 'INDEX_ID_MISMATCH'),
    ('definition_revision', ['modules', 0, 'definitionRevision'], 'draft-99', 'INDEX_ID_MISMATCH'),
    ('module_revision', ['modules', 0, 'moduleRevision'], 'draft-99', 'INDEX_ID_MISMATCH'),
    ('programme_id', ['modules', 0, 'programmeId'], 'cred:changed', 'INDEX_ID_MISMATCH'),
    ('ontology_commit', ['ontologyBaseline', 'commit'], '0' * 40, 'INDEX_ONTOLOGY_PIN_MISMATCH'),
    ('ontology_blob', ['ontologyBaseline', 'bundleBlob'], '0' * 40, 'INDEX_ONTOLOGY_PIN_MISMATCH'),
    ('lesson_target', ['modules', 0, 'files', 'lesson', 'path'], 'drafts/info-process-engineer/c02/lesson.ko.md', 'INDEX_FILE_TARGET_MISMATCH'),
    ('metadata_blob', ['modules', 0, 'files', 'metadata', 'blobSha'], '0' * 40, 'INDEX_BLOB_HASH_MISMATCH'),
    ('lesson_blob', ['modules', 0, 'files', 'lesson', 'blobSha'], '0' * 40, 'INDEX_BLOB_HASH_MISMATCH'),
    ('answers_blob', ['modules', 0, 'files', 'answers', 'blobSha'], '0' * 40, 'INDEX_BLOB_HASH_MISMATCH'),
    ('practice_blob', ['modules', 0, 'files', 'practice', 'blobSha'], '0' * 40, 'INDEX_BLOB_HASH_MISMATCH'),
    ('source_id', ['modules', 0, 'mappingCandidates', 0, 'sourceId'], 'qnet-changed', 'INDEX_MAPPING_MISMATCH'),
    ('source_locator', ['modules', 0, 'mappingCandidates', 0, 'sourceLocator', 'examMode'], 'PRACTICAL', 'INDEX_MAPPING_MISMATCH'),
    ('mapping_approval', ['modules', 0, 'mappingCandidates', 0, 'mappingStage'], 'APPROVED', 'AUTHORITY_ESCALATION'),
    ('rights_missing', ['rightsStatus'], None, 'INDEX_AUTHORITY_INVALID'),
    ('rights_approved', ['rightsStatus'], 'APPROVED', 'INDEX_AUTHORITY_INVALID'),
    ('publishable_missing', ['publishable'], None, 'INDEX_AUTHORITY_INVALID'),
    ('publishable_true', ['publishable'], True, 'INDEX_AUTHORITY_INVALID'),
    ('row_publishable_missing', ['modules', 0, 'publishable'], None, 'INDEX_AUTHORITY_INVALID'),
    ('row_publication_missing', ['modules', 0, 'publicationDecision'], None, 'INDEX_AUTHORITY_INVALID'),
    ('row_publishable_true', ['modules', 0, 'publishable'], True, 'INDEX_AUTHORITY_INVALID'),
    ('rights_approval_count', ['rightsApprovals'], 1, 'INDEX_AUTHORITY_INVALID'),
    ('expert_approval_count', ['expertApprovals'], 1, 'INDEX_AUTHORITY_INVALID'),
    ('counter_boolean', ['officialMappingApprovals'], False, 'INDEX_AUTHORITY_INVALID'),
    ('canonical_writes', ['canonicalWrites'], 1, 'INDEX_AUTHORITY_INVALID'),
    ('publication', ['operationalPublication'], True, 'INDEX_AUTHORITY_INVALID'),
    ('total_modules', ['counts', 'candidateModules'], 999, 'INDEX_TOTAL_MISMATCH'),
    ('total_questions', ['counts', 'repositoryQuestions'], 999, 'INDEX_TOTAL_MISMATCH'),
    ('total_assets', ['counts', 'assetHoldRecords'], 999, 'INDEX_TOTAL_MISMATCH'),
    ('total_mapping', ['counts', 'unresolvedMappingCandidates'], 999, 'INDEX_TOTAL_MISMATCH'),
    ('total_boolean', ['counts', 'candidateModules'], True, 'INDEX_TOTAL_MISMATCH'),
    ('row_counts', ['modules', 0, 'repositoryCounts', 'questions'], 999, 'INDEX_COUNTS_MISMATCH'),
    ('format_revision', ['formatRevision'], True, 'INDEX_FORMAT_INVALID'),
    ('malformed_rows', ['modules'], {}, 'INDEX_INVALID'),
]


def mutation_test(keys, value, code):
    def test(self):
        target = self.value
        for key in keys[:-1]:
            target = target[key]
        if value is None:
            del target[keys[-1]]
        else:
            target[keys[-1]] = value
        self.assert_rejected(code)
    return test


for name, keys, value, code in MUTATIONS:
    setattr(CandidateIndexIntegrityTests, 'test_reject_' + name, mutation_test(keys, value, code))

if __name__ == '__main__':
    unittest.main()
