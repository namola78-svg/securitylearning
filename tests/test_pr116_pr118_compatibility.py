"""Input/provenance boundary mutations for the additive compatibility audit."""
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import pr116_pr118_compatibility as review


class CompatibilityTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(); self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        m = review.inspect_inputs(ROOT)
        paths = [r['path'] for r in m['baselineFiles']]
        paths += [str(review.DIRECTORY / 'inputs.json')]
        paths += [str(review.DIRECTORY / 'upstream' / k / r['path']) for k, rows in m['profiles'].items() for r in rows]
        for name in paths:
            p = self.root / name; p.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(ROOT / name, p)

    def test_read_only_complete_profiles(self):
        before = {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        review.inspect_inputs(self.root)
        self.assertEqual(before, {p: p.read_bytes() for p in before})

    def test_old_review_record_cannot_be_overwritten(self):
        p = self.root / 'content/reviews/four-package-ontology-20261025/README.ko.md'; p.write_text('rewritten')
        with self.assertRaisesRegex(ValueError, 'COMPATIBILITY_INPUT_CHANGED'): review.inspect_inputs(self.root)

    def test_captured_upstream_checker_cannot_drift(self):
        p = self.root / review.DIRECTORY / 'upstream/current/scripts/four_package_ontology_review.py'; p.write_text('pass')
        with self.assertRaisesRegex(ValueError, 'COMPATIBILITY_INPUT_CHANGED'): review.inspect_inputs(self.root)

    def test_source_head_cannot_be_relabelled(self):
        p = self.root / review.DIRECTORY / 'inputs.json'; m = json.loads(p.read_text()); m['currentPr116Head'] = '0' * 40; p.write_text(json.dumps(m))
        with self.assertRaisesRegex(ValueError, 'COMPATIBILITY_MANIFEST_CHANGED'): review.inspect_inputs(self.root)

    def test_upstream_file_cannot_be_omitted(self):
        p = self.root / review.DIRECTORY / 'upstream/requested/content/reviews/four-package-ontology-20261025/handoff.ko.md'; p.unlink()
        with self.assertRaises(FileNotFoundError): review.inspect_inputs(self.root)

    def test_symlink_cannot_replace_preserved_content(self):
        p = self.root / 'CANONICAL_DATA_MODEL.md'; p.unlink(); p.symlink_to(ROOT / p.name)
        with self.assertRaisesRegex(ValueError, 'SYMLINK_FORBIDDEN'): review.inspect_inputs(self.root)

    def test_snapshot_path_cannot_escape_root(self):
        with self.assertRaisesRegex(ValueError, 'UNSAFE_PATH'): review.local(self.root, '../outside')

    def test_results_cannot_replace_frozen_review_inputs(self):
        with self.assertRaisesRegex(ValueError, 'OUTPUT_OVERLAPS_INPUT'):
            review.run(self.root, self.root / review.DIRECTORY / 'results')


if __name__ == '__main__':
    unittest.main()
