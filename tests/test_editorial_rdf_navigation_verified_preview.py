"""Gate: local preview must originate in this invocation's RDF validation."""
from pathlib import Path
from unittest.mock import patch
import tempfile
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import editorial_rdf_navigation_verified_preview as verified
import editorial_rdf_navigation_preview as preview
from test_editorial_rdf_navigation_preview import synthetic_report


class VerifiedPreviewTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='sl-preview-test-')
        self.addCleanup(self.tmp.cleanup)
        self.output = Path(self.tmp.name) / 'local.html'

    @staticmethod
    def stub_source(root, output):
        import json
        report = synthetic_report()
        output.write_text(json.dumps(report, ensure_ascii=False), encoding='utf-8')
        return report

    def test_validated_source_generates_single_local_html_and_disposes_json(self):
        generated = []
        def checked(root, intermediate):
            generated.append(intermediate)
            return self.stub_source(root, intermediate)
        with patch.object(verified.navigation, 'run', side_effect=checked) as run:
            status = verified.run(self.output)
        run.assert_called_once()
        self.assertEqual(status['status'], 'LOCAL_VERIFIED_PREVIEW')
        self.assertEqual(status['publicationDecision'], 'HOLD')
        self.assertTrue(self.output.read_text(encoding='utf-8').startswith('<!doctype html>'))
        self.assertFalse(generated[0].exists(), 'temporary JSON must be deleted')

    def test_failed_source_validation_never_creates_html(self):
        with patch.object(verified.navigation, 'run', side_effect=ValueError('SHACL_FAIL')):
            with self.assertRaisesRegex(ValueError, 'SHACL_FAIL'):
                verified.run(self.output)
        self.assertFalse(self.output.exists())

    def test_forged_authority_is_rejected_without_html(self):
        def unsafe(root, output):
            report = self.stub_source(root, output)
            report['authority']['publishable'] = True
            output.write_text(__import__('json').dumps(report), encoding='utf-8')
            return report
        with patch.object(verified.navigation, 'run', side_effect=unsafe):
            with self.assertRaisesRegex(ValueError, 'PREVIEW_AUTHORITY_HOLD'):
                verified.run(self.output)
        self.assertFalse(self.output.exists())

    def test_source_output_disagreement_is_rejected(self):
        def altered(root, output):
            report = self.stub_source(root, output)
            altered = dict(report, status='PUBLISHABLE')
            return altered
        with patch.object(verified.navigation, 'run', side_effect=altered):
            with self.assertRaisesRegex(ValueError, 'VERIFIED_PREVIEW_SOURCE_RESULT_DRIFT'):
                verified.run(self.output)
        self.assertFalse(self.output.exists())

    def test_existing_output_never_overwritten_and_no_validation_run(self):
        self.output.write_text('LEAVE ME ALONE', encoding='utf-8')
        with patch.object(verified.navigation, 'run') as run:
            with self.assertRaisesRegex(ValueError, 'VERIFIED_PREVIEW_OUTPUT_MUST_BE_NEW'):
                verified.run(self.output)
            run.assert_not_called()
        self.assertEqual(self.output.read_text(encoding='utf-8'), 'LEAVE ME ALONE')

    def test_non_html_and_nonexistent_parent_are_rejected(self):
        with patch.object(verified.navigation, 'run') as run:
            with self.assertRaisesRegex(ValueError, 'VERIFIED_PREVIEW_HTML_ONLY'):
                verified.run(self.output.with_suffix('.json'))
            with self.assertRaisesRegex(ValueError, 'VERIFIED_PREVIEW_PARENT_MUST_EXIST'):
                verified.run(Path(self.tmp.name) / 'missing' / 'preview.html')
            run.assert_not_called()

    def test_output_within_repository_is_rejected(self):
        with patch.object(verified.navigation, 'run') as run:
            with self.assertRaisesRegex(ValueError, 'VERIFIED_PREVIEW_OUTSIDE_REPOSITORY'):
                verified.run(ROOT / 'no-preview.html')
            run.assert_not_called()

    def test_does_not_offer_user_controlled_input_argument(self):
        with self.assertRaises(SystemExit) as caught:
            verified.main(['--input', 'forged.json', '--output', str(self.output)])
        self.assertEqual(caught.exception.code, 2)
        self.assertFalse(self.output.exists())


if __name__ == '__main__':
    unittest.main()
