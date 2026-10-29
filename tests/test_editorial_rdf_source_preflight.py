"""Pure offline pin preflight regressions; never substitutes for SHACL."""
import hashlib
import json
from pathlib import Path, PureWindowsPath
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import editorial_rdf_source_preflight as pf


class PinnedSourceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='sl-pin-test-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        # Fixture-only config: preserve LF bytes even on Windows/global autocrlf=true.
        subprocess.run(['git', '-C', str(self.root), 'config', 'core.autocrlf', 'false'], check=True)
        self.rel = 'content/synthetic-source.json'
        self.input = self.root / self.rel
        self.input.parent.mkdir(parents=True)
        self.input.write_bytes(b'{"state":"PROPOSED"}\n')
        row = {'path': self.rel, 'sha256': pf.sha256(self.input.read_bytes()),
               'gitBlobSha': pf.git_blob(self.input.read_bytes()), 'mode': '100644'}
        self.pins = []
        for manifest in ('inputs.json', 'supplemental-inputs.json'):
            path = self.root / pf.PROFILE / manifest
            path.parent.mkdir(parents=True, exist_ok=True)
            content = (json.dumps({'sourceHead': pf.SOURCE_HEAD, 'files': [row]},
                                  separators=(',', ':'))+'\n').encode()
            path.write_bytes(content)
            self.pins.append(pf.sha256(content))
        subprocess.run(['git', '-C', str(self.root), 'add', 'content', 'ontology'], check=True)

    def run_audit(self):
        return pf.audit(self.root, base_pin=self.pins[0], supplement_pin=self.pins[1])

    def test_valid_exact_sources(self):
        report = self.run_audit()
        self.assertEqual((report['baseSources'], report['supplementalSources']), (1,1))
        self.assertEqual(report['uniqueFiles'],1)
        self.assertEqual(report['pyshacl'],'NOT_RUN')
        self.assertEqual(report['publicationDecision'],'HOLD')

    def test_windows_profile_path_does_not_become_backslash_input(self):
        # Emulate WindowsPath semantics on non-Windows CI as well.
        with patch.object(pf, 'PROFILE', PureWindowsPath('ontology/editorial-rdf-v1')):
            report = self.run_audit()
        self.assertEqual(report['status'], 'PASS_SCOPED')
        self.assertEqual(report['totalSourceRows'], 2)

    def test_crlf_or_raw_byte_drift_is_rejected(self):
        self.input.write_bytes(self.input.read_bytes().replace(b'\n', b'\r\n'))
        with self.assertRaisesRegex(ValueError,'PINNED_SHA256_DRIFT'):
            self.run_audit()

    def test_missing_pinned_file_is_rejected(self):
        self.input.unlink()
        with self.assertRaisesRegex(ValueError,'MISSING_PINNED_FILE'):
            self.run_audit()

    def test_git_index_mode_change_is_rejected(self):
        subprocess.run(['git','-C',str(self.root),'update-index','--chmod=+x',self.rel],check=True)
        with self.assertRaisesRegex(ValueError,'PINNED_GIT_MODE_DRIFT'):
            self.run_audit()

    def test_tampered_manifest_is_rejected_before_data(self):
        manifest = self.root / pf.PROFILE / 'inputs.json'
        manifest.write_bytes(manifest.read_bytes()+b' ')
        with self.assertRaisesRegex(ValueError,'MANIFEST_SHA256_DRIFT'):
            self.run_audit()

    def test_path_escape_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'INVALID_SOURCE_PATH'):
            pf.resolve_file(self.root, '../outside.txt')

    def test_unmounted_partial_checkout_reports_not_run(self):
        with tempfile.TemporaryDirectory() as empty:
            with self.assertRaisesRegex(ValueError,'FULL_GIT_CHECKOUT_REQUIRED'):
                pf.audit(Path(empty))

    def test_duplicate_json_key_rejected(self):
        with self.assertRaisesRegex(ValueError,'DUPLICATE_JSON_KEY'):
            pf.strict(b'{"publicationDecision":"HOLD","publicationDecision":"PASS"}')


if __name__ == '__main__':
    unittest.main()
