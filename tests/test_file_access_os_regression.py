"""Harness guardrails and real owned-file controls; exact backend is reported separately."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import platform
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('file_access_os_regression', ROOT/'scripts/file_access_os_regression.py')
dac = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dac)


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.contract = json.loads((ROOT/dac.PACKAGE).read_bytes())['permissionContract']

    def test_original_six_and_twelve(self):
        result = dac.validate_contract(self.contract)
        self.assertEqual([(r['read'], r['write']) for r in result],
                         [(True, False), (False, False), (True, True), (False, False), (False, False), (True, False)])

    def test_lesson_and_answer_tables_match(self):
        base = ROOT/Path(dac.PACKAGE).parent
        lesson, answers = [(base/name).read_text() for name in ['lesson.ko.md', 'answers.ko.md']]
        for row in dac.validate_contract(self.contract):
            def cells(text):
                matches = [line for line in text.splitlines() if line.startswith('| '+row['code']+' |')]
                self.assertEqual(len(matches), 1)
                return [c.strip() for c in matches[0].split('|')[1:-1]]
            expected = ['허용' if row[k] else '거절' for k in ['read', 'write']]
            self.assertEqual(cells(lesson)[2], {'owner':'소유자', 'group':'그룹', 'other':'기타'}[row['fileClass']])
            self.assertEqual(cells(lesson)[3:5], expected)
            self.assertEqual(cells(answers)[3], ' / '.join(expected))

    def test_each_flipped_expectation_rejected(self):
        for i in range(6):
            for key in ['expectedReadInModel', 'expectedWriteContentInModel']:
                with self.subTest(i=i, key=key):
                    mutated = copy.deepcopy(self.contract)
                    mutated['fixtures'][i][key] = not mutated['fixtures'][i][key]
                    with self.assertRaises(ValueError):
                        dac.validate_contract(mutated)

    def test_owner_and_group_do_not_fall_through(self):
        for i in [3, 4]:
            mutated = copy.deepcopy(self.contract)
            mutated['fixtures'][i]['expectedReadInModel'] = True
            with self.assertRaises(ValueError):
                dac.validate_contract(mutated)

    def test_missing_supplementary_group_detected(self):
        self.contract['fixtures'][0]['actor']['supplementaryGroups'] = []
        with self.assertRaises(ValueError):
            dac.validate_contract(self.contract)

    def test_no_sequential_fixture_state(self):
        original = copy.deepcopy(self.contract)
        dac.validate_contract(self.contract)
        self.assertEqual(self.contract, original)

    def test_unsafe_path_rejected(self):
        self.contract['fixtures'][0]['file']['path'] = '/../../etc/passwd'
        with self.assertRaises(ValueError):
            dac.validate_contract(self.contract)

    def test_special_bits_rejected(self):
        self.contract['fixtures'][0]['file']['mode'] = '4640'
        with self.assertRaises(ValueError):
            dac.validate_contract(self.contract)

    def test_non_boolean_expectation_rejected(self):
        self.contract['fixtures'][0]['expectedReadInModel'] = 1
        with self.assertRaises(ValueError):
            dac.validate_contract(self.contract)

    def test_changed_model_assumptions_rejected(self):
        for key in ['aclAndSpecialBitsIncluded', 'capabilityBypassIncluded', 'kernelAccessTestsRun']:
            with self.subTest(key=key):
                mutated = copy.deepcopy(self.contract)
                mutated[key] = True
                with self.assertRaises(ValueError):
                    dac.validate_contract(mutated)

    def test_missing_fixture_rejected(self):
        self.contract['fixtures'].pop()
        with self.assertRaises(ValueError):
            dac.validate_contract(self.contract)

    def test_id_map_boundaries(self):
        self.assertTrue(dac.id_mapped(0, [[0, 0, 1]]))
        self.assertFalse(dac.id_mapped(1, [[0, 0, 1]]))
        self.assertFalse(dac.id_mapped(1110, [[0, 0, 1]]))

    def test_unmapped_ids_never_call_os_backend(self):
        with patch.object(dac, 'make_tree', side_effect=AssertionError('must not execute')):
            result = dac.exact_fixture(self.contract['fixtures'][0], {'uidMap': [[0, 0, 1]], 'gidMap': [[0, 0, 1]]}, None)
        self.assertEqual(result['status'], 'NOT_RUN')
        self.assertEqual(result['decisionsNotRun'], 2)

    def test_only_eacces_is_model_denial(self):
        for number in [dac.errno.EPERM, dac.errno.EROFS, dac.errno.ENOENT]:
            with self.subTest(number=number), patch.object(dac.os, 'open', side_effect=OSError(number, 'synthetic')):
                result = dac.observed('/synthetic-unused', 'read')
                self.assertIsNone(result['allowed'])
                self.assertEqual(result['status'], 'NOT_RUN')

    def test_eacces_recorded_as_denied(self):
        with patch.object(dac.os, 'open', side_effect=PermissionError(dac.errno.EACCES, 'synthetic')):
            self.assertEqual(dac.observed('/synthetic-unused', 'read'), dict(allowed=False, errno='EACCES'))

    def test_owner_mismatch_is_not_hidden_by_unavailable_write(self):
        # Synthetic observations exercise classification, not kernel permission correctness.
        def injected(path, operation):
            if operation == 'write':
                return dict(allowed=None, errno='EROFS', status='NOT_RUN')
            return dict(allowed=operation == 'search', errno=None if operation == 'search' else 'EACCES')
        fake_identity = dict(fsuid=os.geteuid(), fsgid=os.getegid())
        with patch.object(dac, 'harden', return_value=fake_identity), \
             patch.object(dac, 'observed', side_effect=injected), \
             patch.object(dac, 'child_call', side_effect=lambda callback: callback()):
            result = dac.owner_controls(None)
        case = next(c for c in result['cases'] if c['ownerDigit'] == 4 and c['directorySearchExpected'])
        self.assertEqual(case['status'], 'FAIL')
        self.assertEqual(result['status'], 'FAIL')

    def test_matching_read_is_preserved_when_write_is_not_run(self):
        result = dac.assess_case(dict(allowed=True), dict(allowed=None, errno='EROFS'), [], True, False, [])
        self.assertEqual(result['status'], 'NOT_RUN')
        self.assertEqual(result['decisionComparisons']['read']['status'], 'PASS')
        self.assertEqual(dac.decision_counts([result]), dict(PASS=1, FAIL=0, NOT_RUN=1))

    def test_known_write_mismatch_overrides_unknown_read(self):
        result = dac.assess_case(dict(allowed=None), dict(allowed=True), [], False, False, [])
        self.assertEqual(result['status'], 'FAIL')
        self.assertEqual(dac.decision_counts([result]), dict(PASS=0, FAIL=1, NOT_RUN=1))

    def test_directory_mismatch_overrides_unknown_file_accesses(self):
        result = dac.assess_case(dict(allowed=None), dict(allowed=None), [dict(allowed=False)], True, True, [True])
        self.assertEqual(result['status'], 'FAIL')
        self.assertEqual(result['directoryComparisons'][0]['status'], 'FAIL')
        self.assertEqual(dac.decision_counts([result]), dict(PASS=0, FAIL=0, NOT_RUN=2))

    def test_mixed_decision_counts_are_not_rounded_to_case_pairs(self):
        failed = dac.assess_case(dict(allowed=True), dict(allowed=True), [], True, False, [])
        partial = dac.assess_case(dict(allowed=False), dict(allowed=None), [], False, True, [])
        self.assertEqual(dac.decision_counts([failed, dict(status='NOT_RUN'), partial]), dict(PASS=2, FAIL=1, NOT_RUN=3))

    def test_unknown_observations_never_pass(self):
        result = dac.assess_case(dict(allowed=None), dict(allowed=None), [], True, False, [])
        self.assertEqual(result['status'], 'NOT_RUN')
        self.assertEqual(dac.decision_counts([result]), dict(PASS=0, FAIL=0, NOT_RUN=2))

    def test_non_boolean_observation_cannot_look_like_success(self):
        with self.assertRaises(ValueError):
            dac.compare_observation(dict(allowed=1), True)

    def test_owner_child_error_remains_fail_without_access_claims(self):
        with patch.object(dac, 'child_call', return_value=dict(status='FAIL', reason='synthetic-child-error')):
            result = dac.owner_controls(None)
        self.assertEqual(result['status'], 'FAIL')
        self.assertTrue(all(c['reason'] == 'synthetic-child-error' for c in result['cases']))
        self.assertEqual((result['decisionsPassed'], result['decisionsFailed'], result['decisionsNotRun']), (0, 0, 32))

    @unittest.skipUnless(platform.system() == 'Linux', 'Linux fork required')
    def test_child_setup_failure_is_not_run(self):
        def unavailable():
            raise dac.Unavailable('synthetic identity restriction')
        self.assertEqual(dac.child_call(unavailable)['status'], 'NOT_RUN')

    @unittest.skipUnless(platform.system() == 'Linux', 'Linux fork required')
    def test_child_mismatch_is_failure(self):
        def mismatch():
            dac.require(False, 'synthetic mismatch')
        self.assertEqual(dac.child_call(mismatch)['status'], 'FAIL')

    @unittest.skipUnless(platform.system() == 'Linux', 'Linux fork required')
    def test_real_owner_controls_keep_parent_identity_and_cleanup(self):
        import ctypes
        import tempfile
        libc = ctypes.CDLL(None, use_errno=True)
        before = dac.identity(libc)
        names_before = set(Path(tempfile.gettempdir()).glob('sl-file-access-owner-*'))
        result = dac.owner_controls(libc)
        self.assertEqual(dac.identity(libc), before)
        self.assertEqual(set(Path(tempfile.gettempdir()).glob('sl-file-access-owner-*')), names_before)
        if result['status'] == 'NOT_RUN':
            self.skipTest('supplemental OS controls unavailable; inspect CLI result')
        self.assertEqual(result['status'], 'PASS')
        self.assertEqual(result['decisionsPassed'], 32)


if __name__ == '__main__':
    unittest.main()
