import importlib.util
from pathlib import Path
import subprocess
import unittest

SPEC = importlib.util.spec_from_file_location('offline_state', Path(__file__).resolve().parents[1] / 'scripts/mobile_android_offline_state.py')
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class OfflineStateTests(unittest.TestCase):
    def run_state(self, *, data_exit=0, wifi='0', airplane='1', network='none'):
        state = {}
        saved = []
        elapsed = [0]

        def adb(*args):
            if args == ('shell', 'svc', 'data', 'disable') and data_exit:
                raise subprocess.CalledProcessError(data_exit, ['adb', *args], output='fixture service diagnostic')
            if args == ('shell', 'cmd', 'wifi', 'status'):
                return 'Wifi is disabled' if wifi == '0' else 'Wifi is enabled'
            if args == ('shell', 'settings', 'get', 'global', 'wifi_on'):
                return wifi
            if args == ('shell', 'settings', 'get', 'global', 'airplane_mode_on'):
                return airplane
            if args == ('shell', 'settings', 'get', 'global', 'mobile_data'):
                return '1'
            if args == ('shell', 'dumpsys', 'connectivity'):
                return 'Active default network: ' + network
            return ''

        def sleep(seconds):
            elapsed[0] += seconds

        MODULE.ensure_offline(adb, state, saved.append, monotonic=lambda: elapsed[0], sleep=sleep)
        return state, saved

    def test_all_offline_guards_are_required_after_successful_commands(self):
        state, saved = self.run_state()
        self.assertEqual(state['activeDefaultNetwork'], 'Active default network: none')
        self.assertEqual(state['mobileDataDisable']['exitCode'], 0)
        self.assertTrue(saved)

    def test_exit_20_is_recorded_when_actual_network_is_absent(self):
        state, _ = self.run_state(data_exit=20)
        self.assertEqual(state['mobileDataDisable'], {'exitCode': 20, 'output': 'fixture service diagnostic'})
        self.assertEqual(state['mobileDataPreference'], '1')

    def test_exit_20_does_not_allow_an_active_network(self):
        with self.assertRaisesRegex(AssertionError, 'active default network'):
            self.run_state(data_exit=20, network='100')

    def test_other_command_failures_are_not_suppressed(self):
        with self.assertRaises(subprocess.CalledProcessError):
            self.run_state(data_exit=1)

    def test_exit_20_does_not_allow_wifi_to_remain_enabled(self):
        with self.assertRaisesRegex(AssertionError, 'Wi-Fi did not disable'):
            self.run_state(data_exit=20, wifi='1')

    def test_exit_20_does_not_allow_airplane_mode_off(self):
        with self.assertRaises(AssertionError):
            self.run_state(data_exit=20, airplane='0')


if __name__ == '__main__':
    unittest.main()
