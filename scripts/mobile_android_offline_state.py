"""Establish observed offline state before installing or launching the APK."""
import re
import subprocess
import time


def ensure_offline(adb, state, save_connectivity, *, monotonic=time.monotonic, sleep=time.sleep):
    adb('reverse', '--remove-all')
    adb('shell', 'cmd', 'connectivity', 'airplane-mode', 'enable')
    adb('shell', 'svc', 'wifi', 'disable')
    try:
        output = adb('shell', 'svc', 'data', 'disable')
        state['mobileDataDisable'] = {'exitCode': 0, 'output': output}
    except subprocess.CalledProcessError as error:
        state['mobileDataDisable'] = {'exitCode': error.returncode, 'output': error.output}
        # API 35 emulator setup returned 20 before any app check. This command
        # controls a telephony preference; it is not proof of actual connectivity.
        # Preserve the error and still require every observed offline guard below.
        if error.returncode != 20:
            raise
    deadline = monotonic() + 30
    while True:
        state['wifiStatus'] = adb('shell', 'cmd', 'wifi', 'status')
        state['wifiSetting'] = adb('shell', 'settings', 'get', 'global', 'wifi_on')
        if state['wifiSetting'] == '0' and re.search(r'(?mi)^wi-?fi is disabled\s*$', state['wifiStatus']):
            break
        assert monotonic() < deadline, 'Wi-Fi did not disable: ' + state['wifiStatus']
        sleep(1)
    state['airplaneMode'] = adb('shell', 'settings', 'get', 'global', 'airplane_mode_on')
    state['mobileDataPreference'] = adb('shell', 'settings', 'get', 'global', 'mobile_data')
    deadline = monotonic() + 30
    while True:
        connectivity = adb('shell', 'dumpsys', 'connectivity')
        save_connectivity(connectivity)
        state['activeDefaultNetwork'] = next((line.strip() for line in connectivity.splitlines()
                                             if line.strip().startswith('Active default network:')), 'missing')
        if state['activeDefaultNetwork'] == 'Active default network: none':
            break
        assert monotonic() < deadline, 'An active default network remains: ' + state['activeDefaultNetwork']
        sleep(1)
    assert state['airplaneMode'] == '1', state
    return state
