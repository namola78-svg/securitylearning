"""Historical inputs cannot replace current records or inherit authority during integration."""
import copy
import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import run_qnet_input_split as split


class InputSplitTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.repo, self.prior = self.base / 'repo', self.base / 'prior'
        for name in ('ontology', 'scripts', 'tests', 'tests_new_records'):
            shutil.copytree(ROOT / name, self.repo / name, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        fixture = json.loads((ROOT / 'ontology/fixtures/qnet-c01-c12-records-20261021.json').read_text())
        (self.prior / split.PRIOR_MD).parent.mkdir(parents=True)
        (self.prior / split.PRIOR_MD).write_text(fixture['priorMarkdown'], encoding='utf-8')
        self.layout = json.loads((self.repo / split.LAYOUT).read_text())

    def deny(self):
        with self.assertRaises((ValueError, OSError, KeyError, TypeError)):
            split.inspect_inputs(self.repo, self.prior)

    def save_layout(self):
        (self.repo / split.LAYOUT).write_text(json.dumps(self.layout), encoding='utf-8')

    def test_01_current_and_historical_records_have_distinct_roles_and_exact_identity(self):
        layout, rows = split.inspect_inputs(self.repo, self.prior)
        self.assertEqual(len(rows), 21)
        self.assertEqual(sum(r['role'] == 'current' for r in rows), 16)
        self.assertEqual(sum(r['role'] == 'historical' for r in rows), 4)
        for row in layout['historicalRecords']:
            self.assertNotEqual(row['blobSha'], layout['currentRecords'][row['originalPath']])

    def test_02_staging_overlays_only_disposable_history_and_preserves_originals(self):
        before = split.inspect_inputs(self.repo, self.prior)[1]
        work = self.base / 'work'
        work.mkdir()
        historical, current, prior, inventory = split.prepare_workspaces(self.repo, self.prior, work)
        for record in self.layout['historicalRecords']:
            name = record['originalPath']
            self.assertEqual((historical / name).read_bytes(), (self.repo / record['preservedPath']).read_bytes())
            self.assertEqual((current / name).read_bytes(), (self.repo / name).read_bytes())
            self.assertNotEqual((current / name).read_bytes(), (historical / name).read_bytes())
        self.assertEqual(before, inventory)
        self.assertEqual(before, split.inspect_inputs(self.repo, self.prior)[1])
        self.assertEqual((prior / split.PRIOR_MD).read_bytes(), (self.prior / split.PRIOR_MD).read_bytes())

    def test_03_current_cannot_be_silently_replaced_with_historical_snapshot(self):
        row = self.layout['historicalRecords'][0]
        shutil.copyfile(self.repo / row['preservedPath'], self.repo / row['originalPath'])
        self.deny()

    def test_04_history_cannot_be_updated_to_current_values(self):
        row = self.layout['historicalRecords'][0]
        shutil.copyfile(self.repo / row['originalPath'], self.repo / row['preservedPath'])
        self.deny()

    def test_05_all_current_json_and_markdown_bytes_are_sealed(self):
        for name in self.layout['currentRecords']:
            with self.subTest(name=name):
                path = self.repo / name
                raw = path.read_bytes()
                path.write_bytes(raw + b'\n')
                self.deny()
                path.write_bytes(raw)

    def test_06_missing_duplicate_and_cross_role_manifest_entries_fail(self):
        original = copy.deepcopy(self.layout)
        for mutate in ('missing', 'duplicate', 'collapse', 'elsewhere'):
            with self.subTest(mutate=mutate):
                self.layout = copy.deepcopy(original)
                if mutate == 'missing': self.layout['historicalRecords'].pop()
                elif mutate == 'duplicate': self.layout['historicalRecords'][1] = self.layout['historicalRecords'][0]
                elif mutate == 'collapse':
                    row = self.layout['historicalRecords'][0]
                    row['blobSha'] = self.layout['currentRecords'][row['originalPath']]
                else: self.layout['historicalRecords'][0]['preservedPath'] = self.layout['historicalRecords'][0]['originalPath']
                self.save_layout()
                self.deny()

    def test_07_prior_markdown_must_remain_bound_to_its_own_round(self):
        shutil.copyfile(self.repo / split.PRIOR_MD, self.prior / split.PRIOR_MD)
        self.deny()

    def test_08_input_symlinks_and_traversal_are_rejected(self):
        row = self.layout['historicalRecords'][0]
        path = self.repo / row['preservedPath']
        saved = self.base / 'external.json'
        path.rename(saved)
        path.symlink_to(saved)
        self.deny()
        for relative in ('../outside', '/tmp/outside'):
            with self.assertRaises(ValueError):
                split.checked_path(self.repo, relative)

    def test_09_staging_refuses_invalid_inputs_before_creating_workspaces(self):
        (self.repo / self.layout['historicalRecords'][0]['preservedPath']).write_text('{}')
        work = self.base / 'work'
        work.mkdir()
        with self.assertRaises(ValueError):
            split.prepare_workspaces(self.repo, self.prior, work)
        self.assertEqual(list(work.iterdir()), [])

    def test_10_report_directory_cannot_overlap_inputs_or_existing_evidence(self):
        for path in (self.repo / 'ontology/new-report', self.repo / 'scripts/new-report',
                     self.prior / 'new-report', self.repo):
            with self.subTest(path=path), self.assertRaises(ValueError):
                split.new_report_directory(self.repo, self.prior, path)
        target = self.base / 'new-report'
        self.assertEqual(split.new_report_directory(self.repo, self.prior, target), target)
        self.assertFalse(target.exists())

    def test_11_approval_boundary_and_pins_cannot_be_promoted(self):
        for key, value in (('sourceCommit', '0' * 40), ('validatorCommit', '0' * 40),
                           ('approvalBoundary', {'canonicalApprovals': 1})):
            old = self.layout[key]
            self.layout[key] = value
            self.save_layout()
            self.deny()
            self.layout[key] = old
        self.layout['canonicalApproval'] = True
        self.save_layout()
        self.deny()
        del self.layout['canonicalApproval']
        self.layout['approvalBoundary']['canonicalApprovals'] = False
        self.save_layout()
        self.deny()

    def test_12_staged_current_input_contains_only_review_data_not_python_code(self):
        work = self.base / 'work'
        work.mkdir()
        _, current, prior, _ = split.prepare_workspaces(self.repo, self.prior, work)
        paths = [p.relative_to(current).as_posix() for p in current.rglob('*') if p.is_file()]
        self.assertEqual(set(paths), set(self.layout['currentRecords']))
        self.assertEqual(len(paths), 16)
        self.assertFalse(list(current.rglob('*.py')))
        self.assertEqual([p.relative_to(prior) for p in prior.rglob('*') if p.is_file()], [split.PRIOR_MD])

    def test_13_existing_report_directory_is_rejected_before_execution(self):
        report = self.base / 'old-evidence'
        report.mkdir()
        (report / 'keep.txt').write_bytes(b'old evidence')
        with mock.patch.object(split.subprocess, 'run') as process:
            with self.assertRaises(ValueError):
                split.run_suite(self.repo, self.prior, report)
            process.assert_not_called()
        self.assertEqual((report / 'keep.txt').read_bytes(), b'old evidence')

    def fake_pass(self, command, **kwargs):
        count = 291 if '-s' in command and command[command.index('-s') + 1] == 'tests' else 48
        text = f'Ran {count} tests in 0.1s\n\nOK\n' if '-m' in command else ''
        return SimpleNamespace(returncode=0, stdout=text, stderr='')

    def run_recorded(self, report):
        # Mock orchestration results must not look like actual CI suite runs.
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return split.run_suite(self.repo, self.prior, report)

    def test_14_orchestration_keeps_current_arguments_separate_and_checks_actual_counts(self):
        report = self.base / 'new-report'
        before = split.inspect_inputs(self.repo, self.prior)[1]
        with mock.patch.object(split.subprocess, 'run', side_effect=self.fake_pass) as process:
            result = self.run_recorded(report)
        self.assertEqual(result['status'], 'PASS')
        self.assertEqual(len(process.call_args_list), 12)
        for call in process.call_args_list:
            self.assertEqual(Path(call.kwargs['cwd']).name, 'historical')
        self.assertEqual([s['observedTests'] for s in result['steps'][-2:]], [291, 48])
        new_gate = process.call_args_list[9].args[0]
        self.assertEqual(Path(new_gate[2]).name, 'current')
        self.assertEqual(Path(new_gate[3]).name, 'prior')
        self.assertTrue(result['originalInputsUnchanged'])
        self.assertEqual(before, split.inspect_inputs(self.repo, self.prior)[1])

    def test_15_success_exit_with_wrong_test_count_is_rejected(self):
        def wrong_count(command, **kwargs):
            result = self.fake_pass(command, **kwargs)
            if '-m' in command:
                result.stdout = 'Ran 290 tests in 0.1s\nOK\n'
            return result
        with mock.patch.object(split.subprocess, 'run', side_effect=wrong_count):
            result = self.run_recorded(self.base / 'wrong-count-report')
        self.assertEqual(result['status'], 'FAIL')
        self.assertEqual(result['steps'][-1]['observedTests'], 290)
        self.assertEqual(len(result['steps']), 11)

    def test_16_validation_failure_stops_remaining_work_and_never_claims_success(self):
        before = split.inspect_inputs(self.repo, self.prior)[1]
        with mock.patch.object(split.subprocess, 'run', return_value=SimpleNamespace(returncode=1, stdout='', stderr='rejected')) as process:
            result = self.run_recorded(self.base / 'failed-report')
        self.assertEqual(result['status'], 'FAIL')
        self.assertEqual(process.call_count, 1)
        self.assertEqual(result['steps'][0]['exitCode'], 1)
        self.assertEqual(before, split.inspect_inputs(self.repo, self.prior)[1])
