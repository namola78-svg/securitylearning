"""Synthetic regression gates for read-only historical parent archive scanning."""
from __future__ import annotations
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import audit_parent_archive_candidates as a


def inventory():
    return {
        'status': 'PASS_SCOPED_PARENT_INVENTORY_EXTERNAL_BYTES_HOLD',
        'sourceHead': a.PIN145,
        'declaredParentGroups': 7,
        'addedExpansionOccurrences': 179,
        'historicalParentGroupsVerified': 0,
        'groups': [{
            'declaredParentBundleSha256': digest,
            'addedEntityOccurrences': count,
            'historicalParentBytesVerified': False,
            'decision': 'HISTORICAL_PARENT_BYTES_NOT_VERIFIED',
        } for digest, count in a.PARENTS.items()],
    }


class HistoricalArchiveCandidateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.report = inventory()

    def test_seven_declared_hashes_validate(self):
        self.assertEqual(sum(a.validate_inventory(self.report).values()), 179)

    def test_wrong_source_pin_rejected(self):
        self.report['sourceHead'] = '0' * 40
        with self.assertRaisesRegex(ValueError, 'PR163_INVENTORY_NOT_PINNED'):
            a.validate_inventory(self.report)

    def test_claimed_historical_verification_rejected(self):
        self.report['groups'][0]['historicalParentBytesVerified'] = True
        with self.assertRaisesRegex(ValueError, 'PARENT_GROUP_UNEXPECTED'):
            a.validate_inventory(self.report)

    def test_forged_sha_distribution_rejected(self):
        self.report['groups'][0]['addedEntityOccurrences'] += 1
        with self.assertRaisesRegex(ValueError, 'PARENT_DISTRIBUTION_DRIFT'):
            a.validate_inventory(self.report)

    def test_noncanonical_source_status_rejected(self):
        self.report['status'] = 'CANONICAL'
        with self.assertRaisesRegex(ValueError, 'PR163_INVENTORY_NOT_PINNED'):
            a.validate_inventory(self.report)

    def test_empty_root_list_rejected(self):
        with self.assertRaisesRegex(ValueError, 'EXPLICIT_ROOTS_REQUIRED'):
            a.audit(self.report, [])

    def test_no_digest_match_never_approves(self):
        (self.root / 'latest.html').write_text('<html>latest</html>')
        result = a.audit(self.report, [self.root])
        self.assertEqual(result['historicalParentGroupsVerified'], 0)
        self.assertEqual(result['candidateMatchCount'], 0)
        self.assertFalse(result['publishable'])

    def test_true_hash_match_remains_candidate_only(self):
        p = self.root/'revision.json'
        p.write_text('{"contentRevision":"1.10"}', encoding='utf-8')
        digest = a.calculate(p.read_bytes(), '.json')['RAW_FILE_SHA256']
        original = next(iter(a.PARENTS.items()))
        altered = dict(a.PARENTS)
        altered.pop(original[0])
        altered[digest] = original[1]
        self.report['groups'][0]['declaredParentBundleSha256'] = digest
        with patch.object(a, 'PARENTS', altered):
            result = a.audit(self.report, [p])
        self.assertGreaterEqual(result['candidateMatchCount'], 1)
        self.assertTrue(all(
            x['classification'] == 'DIGEST_MATCH_CANDIDATE_LINEAGE_UNVERIFIED'
            and x['historicalVersionIdVerified'] is False
            for x in result['matchingDigestCandidates']))
        self.assertEqual(result['historicalParentGroupsVerified'], 0)

    def test_default_oversized_file_fails_with_path_size_and_limit(self):
        p = self.root/'large.html'
        p.write_bytes(b'x'*101)
        with self.assertRaisesRegex(
                ValueError, r'SOURCE_FILE_TOO_LARGE: path=.*large\.html; '
                            r'size_bytes=101; limit_bytes=100'):
            list(a.scan_roots([p], max_file_bytes=100))

    def test_opt_in_oversized_file_is_skipped_and_reported(self):
        p = self.root/'large.html'
        p.write_bytes(b'x'*101)
        skipped = []
        self.assertEqual(
            list(a.scan_roots([p], max_file_bytes=100,
                              skipped_oversized=skipped)), [])
        self.assertEqual(skipped, [{
            'path': str(p), 'sizeBytes': 101, 'limitBytes': 100,
            'reason': 'SOURCE_FILE_TOO_LARGE',
        }])

    def test_incomplete_scan_reports_oversized_files_without_approval(self):
        p = self.root/'huge.json'
        with p.open('wb') as stream:
            stream.truncate(64*1024*1024 + 1)
        (self.root/'small.json').write_text('{"hello":"world"}')
        result = a.audit(self.report, [self.root], report_oversize=True)
        self.assertEqual(
            result['status'],
            'PASS_SCOPED_ARCHIVE_SEARCH_PARTIAL_EXTERNAL_BYTES_HOLD')
        self.assertFalse(result['inputCoverageComplete'])
        self.assertEqual(result['skippedOversizedCount'], 1)
        self.assertEqual(result['skippedOversizedFiles'][0]['path'], str(p))
        self.assertEqual(result['sourceFilesRead'], 1)
        self.assertEqual(result['historicalParentGroupsVerified'], 0)
        self.assertFalse(result['publishable'])

    def test_complete_scan_has_empty_oversize_manifest(self):
        p = self.root/'tiny.json'
        p.write_text('{"revision": 1}')
        result = a.audit(self.report, [p], report_oversize=True)
        self.assertEqual(result['status'],
                         'PASS_SCOPED_ARCHIVE_SEARCH_HISTORICAL_VERSION_HOLD')
        self.assertTrue(result['inputCoverageComplete'])
        self.assertEqual(result['skippedOversizedFiles'], [])

    def test_zip_member_scanned_without_extraction(self):
        path = self.root/'backups.zip'
        with zipfile.ZipFile(path, 'w') as archive:
            archive.writestr('old/revision.json', '{"revision":1}')
        result = a.audit(self.report, [path])
        self.assertEqual(result['sourceFilesRead'], 1)
        self.assertEqual(result['candidateMatchCount'], 0)

    def test_zip_traversal_rejected(self):
        path = self.root/'bad.zip'
        with zipfile.ZipFile(path, 'w') as archive:
            archive.writestr('../private.json', '{}')
        with self.assertRaisesRegex(ValueError, 'UNSAFE_ZIP_MEMBER'):
            a.audit(self.report, [path])

    def test_zip_file_limit_rejected(self):
        path = self.root/'large.zip'
        with zipfile.ZipFile(path, 'w') as archive:
            archive.writestr('old/revision.json', 'x' * 101)
        with self.assertRaisesRegex(ValueError, 'ZIP_TOTAL_SIZE_EXCEEDED'):
            list(a.archive_entries(path, 1000, 100, 5))

    def test_zip_member_count_limit_rejected(self):
        path = self.root/'many.zip'
        with zipfile.ZipFile(path, 'w') as archive:
            archive.writestr('one.html', 'x')
            archive.writestr('two.html', 'x')
        with self.assertRaisesRegex(ValueError, 'ZIP_COUNT_EXCEEDED'):
            list(a.archive_entries(path, 1000, 100, 1))

    def test_total_file_limit_rejected(self):
        for i in range(3):
            (self.root/f'{i}.json').write_text('{}')
        with self.assertRaisesRegex(ValueError, 'MAX_FILES_EXCEEDED'):
            a.audit(self.report, [self.root], max_files=2)

    def test_oversize_file_rejected(self):
        (self.root/'too-large.json').write_bytes(b'x'*101)
        with self.assertRaisesRegex(ValueError, 'SOURCE_FILE_TOO_LARGE'):
            list(a.scan_roots([self.root], max_file_bytes=100))

    def test_duplicate_json_key_rejected(self):
        with self.assertRaisesRegex(ValueError, 'DUPLICATE_JSON_KEY'):
            a.strict_json(b'{"id":1,"id":2}')

    def test_embedded_script_digest_distinct_from_canonical_digest(self):
        raw = b'<script id="editorial-learning-bundle">{"z":1, "a":2}</script>'
        d = a.calculate(raw, '.html')
        self.assertEqual(len(d), 3)
        self.assertNotEqual(d['EMBEDDED_SCRIPT_SHA256'],
                            d['EMBEDDED_CANONICAL_JSON_SHA256'])

    def test_input_symlink_not_followed(self):
        source = self.root/'source.html'
        source.write_text('a')
        link = self.root/'link.html'
        try:
            link.symlink_to(source)
        except OSError:
            self.skipTest('Symlinks unavailable')
        result = a.audit(self.report, [self.root])
        self.assertEqual(result['sourceFilesRead'], 1)


if __name__ == '__main__':
    unittest.main()
