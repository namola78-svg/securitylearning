"""Replay boundary regressions with synthetic bytes, not real source approvals."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import pr116_pr118_raw_source_review as review


class RawReplayTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(); self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name); self.sources = {}; self.expected = {}
        for key, raw in [('handbook', b'synthetic handbook'), ('catalogDrafts', b'{"drafts":[]}'),
                         ('catalogWorksheet', b'{"reviewItems":[]}')]:
            path = self.root / (key + '.txt'); path.write_bytes(raw); self.sources[key] = path
            self.expected[key] = hashlib.sha256(raw).hexdigest() if key == 'handbook' else hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()

    def test_identity_check_is_read_only(self):
        before = {key: p.read_bytes() for key, p in self.sources.items()}
        _, observed = review.verify_sources(self.sources, self.expected)
        self.assertEqual(set(observed), set(self.sources))
        self.assertEqual(before, {key: p.read_bytes() for key, p in self.sources.items()})

    def test_changed_handbook_rejected(self):
        self.sources['handbook'].write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'RAW_SOURCE_IDENTITY_CHANGED:handbook'):
            review.verify_sources(self.sources, self.expected)

    def test_swapped_historical_files_rejected(self):
        self.sources['catalogDrafts'], self.sources['catalogWorksheet'] = self.sources['catalogWorksheet'], self.sources['catalogDrafts']
        with self.assertRaisesRegex(ValueError, 'RAW_SOURCE_IDENTITY_CHANGED:catalogDrafts'):
            review.verify_sources(self.sources, self.expected)

    def test_missing_third_original_rejected(self):
        self.sources.pop('catalogWorksheet')
        with self.assertRaisesRegex(ValueError, 'ALL_THREE_ORIGINALS_REQUIRED'):
            review.verify_sources(self.sources, self.expected)

    def test_same_path_cannot_fill_two_source_roles(self):
        self.sources['catalogWorksheet'] = self.sources['catalogDrafts']
        with self.assertRaisesRegex(ValueError, 'DUPLICATE_RAW_SOURCE'):
            review.verify_sources(self.sources, self.expected)

    def test_source_symlink_rejected(self):
        p = self.sources['handbook']; p.rename(p.with_suffix('.original')); p.symlink_to(p.with_suffix('.original'))
        with self.assertRaisesRegex(ValueError, 'RAW_SOURCE_SYMLINK'):
            review.verify_sources(self.sources, self.expected)

    def test_existing_result_directory_is_preserved(self):
        checkout = self.root / 'checkout'; checkout.mkdir(); output = self.root / 'past'; output.mkdir()
        marker = output / 'receipt.json'; marker.write_text('past evidence')
        with self.assertRaisesRegex(ValueError, 'OUTPUT_ALREADY_EXISTS'):
            review.check_output(checkout, output, self.sources)
        self.assertEqual(marker.read_text(), 'past evidence')

    def test_checkout_output_rejected(self):
        with self.assertRaisesRegex(ValueError, 'OUTPUT_MUST_BE_OUTSIDE_CHECKOUT'):
            review.check_output(self.root, self.root / 'reports', self.sources)

    def test_output_symlink_rejected(self):
        checkout = self.root / 'checkout'; checkout.mkdir(); target = self.root / 'old'; target.mkdir()
        link = self.root / 'reports'; link.symlink_to(target, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'OUTPUT_SYMLINK'):
            review.check_output(checkout, link, self.sources)

    def test_cli_missing_input_fails_before_output_creation(self):
        output = self.root / 'new-result'
        p = subprocess.run([sys.executable, str(ROOT / 'scripts/pr116_pr118_raw_source_review.py'),
                            '--output', str(output), '--handbook', str(self.sources['handbook']),
                            '--catalog-drafts', str(self.sources['catalogDrafts'])], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2); self.assertIn('--catalog-worksheet', p.stderr)
        self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
