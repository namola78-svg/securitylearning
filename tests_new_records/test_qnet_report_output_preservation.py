"""Operator-selected report paths must not mutate inputs or existing files."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'tests_new_records'))
import qnet_c01_c12_record_validation as validator
import test_qnet_c01_c12_record_validation as fixtures


class ReportOutputPreservationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        case = fixtures.NewRecordTests()
        case.setUp()
        self.source, self.prior = case.materialize(self.directory)
        self.input_bytes = self.snapshot()

    def snapshot(self):
        return {str(p): p.read_bytes() for root in (self.source, self.prior)
                for p in root.rglob('*') if p.is_file()}

    def run_cli(self, report=None, cwd=None):
        command = [sys.executable, str(ROOT / 'scripts/qnet_c01_c12_record_validation.py'),
                   str(self.source), str(self.prior)]
        if report is not None:
            command += ['--report', str(report)]
        return subprocess.run(command, cwd=cwd, capture_output=True, text=True)

    def deny(self, report, cwd=None):
        result = self.run_cli(report, cwd)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertNotIn('Traceback', result.stderr)
        self.assertEqual(self.snapshot(), self.input_bytes)
        return result

    def test_01_every_current_and_prior_input_is_protected(self):
        for path in self.input_bytes:
            with self.subTest(path=path):
                self.deny(path)

    def test_02_new_paths_inside_either_input_root_are_rejected_without_creation(self):
        for root in (self.source, self.prior):
            path = root / 'new/nested/report.json'
            self.deny(path)
            self.assertFalse((root / 'new').exists())

    def test_03_relative_parent_segments_cannot_hide_an_input_target(self):
        self.deny(Path('scratch/../current') / validator.C01, cwd=self.directory)

    def test_04_symlinked_file_and_parent_aliases_cannot_bypass_input_boundary(self):
        alias = self.directory / 'input-alias'
        alias.symlink_to(self.source, target_is_directory=True)
        self.deny(alias / validator.C01)
        self.deny(alias / 'new-report.json')
        direct = self.directory / 'linked-report.json'
        direct.symlink_to(self.source / validator.C01)
        self.deny(direct)

    def test_05_existing_unrelated_and_hardlinked_files_are_not_overwritten(self):
        external = self.directory / 'existing.json'
        external.write_bytes(b'previous evidence must survive')
        self.deny(external)
        self.assertEqual(external.read_bytes(), b'previous evidence must survive')
        alias = self.directory / 'hardlink.json'
        os.link(self.source / validator.C01, alias)
        self.deny(alias)

    def test_06_existing_directories_and_broken_links_are_rejected(self):
        self.deny(self.directory)
        path = self.directory / 'broken-link.json'
        path.symlink_to(self.directory / 'missing-target.json')
        self.deny(path)
        self.assertFalse((self.directory / 'missing-target.json').exists())

    def test_07_new_external_report_succeeds_with_inputs_unchanged(self):
        path = self.directory / 'outputs/nested/result.json'
        result = self.run_cli(path)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(path.read_text())
        self.assertEqual(data['status'], 'PASS')
        self.assertFalse(data['sourcesReacquired'])
        self.assertEqual(data['publicationDecision'], 'HOLD')
        self.assertEqual(self.snapshot(), self.input_bytes)

    def test_08_malformed_input_creates_no_success_report(self):
        (self.source / validator.C01).write_text('{', encoding='utf-8')
        self.input_bytes = self.snapshot()
        path = self.directory / 'result.json'
        self.deny(path)
        self.assertFalse(path.exists())

    def test_09_unwritable_parent_failure_is_controlled_without_touching_inputs(self):
        parent = self.directory / 'parent-is-a-file'
        parent.write_bytes(b'keep')
        result = self.deny(parent / 'report.json')
        self.assertIn('REPORT_WRITE_ERROR', result.stderr)
        self.assertEqual(parent.read_bytes(), b'keep')

    def test_10_exclusive_creation_preserves_a_file_appearing_after_preflight(self):
        target = self.directory / 'raced-report.json'
        target.write_bytes(b'created by another process')
        with mock.patch.object(validator, 'report_destination', return_value=target):
            with self.assertRaises(FileExistsError):
                validator.write_report(target, self.source, self.prior, {'status': 'PASS'})
        self.assertEqual(target.read_bytes(), b'created by another process')
        self.assertEqual(self.snapshot(), self.input_bytes)

    def test_11_symlink_loop_is_a_controlled_invalid_path(self):
        first, second = self.directory / 'loop-a', self.directory / 'loop-b'
        first.symlink_to(second)
        second.symlink_to(first)
        self.deny(first / 'report.json')

    def test_12_stdout_only_mode_and_previous_report_preservation(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['status'], 'PASS')
        path = self.directory / 'report.json'
        self.assertEqual(self.run_cli(path).returncode, 0)
        before = path.read_bytes()
        self.deny(path)
        self.assertEqual(path.read_bytes(), before)
