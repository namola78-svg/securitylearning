"""Black-box native UI + process restart checks, using only Android SDK adb."""
import json
from pathlib import Path
import re
import subprocess
import time
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "mobile/test-results/android"
PACKAGE = "com.securitylearning.demo"
ACTIVITY = PACKAGE + "/.MainActivity"
checks = []
report = {"status": "RUNNING", "checks": checks, "limitations": [
    "One x86_64 emulator; physical ARM64 device and iOS not tested",
    "Force-stop/relaunch, not operating-system low-memory process eviction or device reboot",
]}


def adb(*args):
    return subprocess.check_output(["adb", *args], text=True, stderr=subprocess.STDOUT, timeout=25).strip()


def snapshot():
    adb("shell", "uiautomator", "dump", "/sdcard/securitylearning-window.xml")
    xml = adb("exec-out", "cat", "/sdcard/securitylearning-window.xml")
    (OUT / "last-window.xml").write_text(xml)
    return ET.fromstring(xml)


def match(tree, label):
    return [n for n in tree.iter("node") if label in (n.get("text"), n.get("content-desc"))]


def wait_for(label, seconds=50):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            tree = snapshot()
            if match(tree, label):
                return tree
        except (subprocess.SubprocessError, ET.ParseError):
            pass
        time.sleep(1)
    raise AssertionError("UI not found: " + label)


def tap(label, scroll=False):
    for attempt in range(13 if scroll else 1):
        tree = snapshot()
        nodes = match(tree, label)
        if nodes:
            bounds = [int(n) for n in re.findall(r"\d+", nodes[0].get("bounds", ""))]
            assert len(bounds) == 4 and bounds[3] > bounds[1], (label, bounds)
            adb("shell", "input", "tap", str((bounds[0] + bounds[2]) // 2), str((bounds[1] + bounds[3]) // 2))
            time.sleep(.4)
            return
        if scroll:
            adb("shell", "input", "swipe", "500", "1750", "500", "650", "350")
    raise AssertionError("Cannot tap: " + label)


def selected(tree, label):
    parents = {child: parent for parent in tree.iter() for child in parent}
    for node in match(tree, label):
        while node is not None:
            if node.get("selected") == "true":
                return True
            node = parents.get(node)
    return False


def launch():
    adb("shell", "am", "start", "-W", "-n", ACTIVITY)
    wait_for("오늘의 작은 학습")
    return adb("shell", "pidof", PACKAGE)


try:
    # No Metro reverse tunnel or network is available during the entire UI test.
    adb("reverse", "--remove-all")
    adb("shell", "cmd", "connectivity", "airplane-mode", "enable")
    adb("shell", "svc", "wifi", "disable")
    adb("shell", "svc", "data", "disable")
    # Android changes radio state asynchronously. Match the Wi-Fi state line,
    # rather than unrelated enabled scan/report fields in the command output.
    deadline = time.monotonic() + 30
    while True:
        wifi_status = adb("shell", "cmd", "wifi", "status")
        wifi_setting = adb("shell", "settings", "get", "global", "wifi_on")
        if wifi_setting == "0" and re.search(r"(?mi)^wi-?fi is disabled\s*$", wifi_status):
            break
        assert time.monotonic() < deadline, "Wi-Fi did not disable: " + wifi_status
        time.sleep(1)
    airplane = adb("shell", "settings", "get", "global", "airplane_mode_on")
    mobile_data = adb("shell", "settings", "get", "global", "mobile_data")
    # A no-SIM emulator may retain a mobile-data preference of 1 in airplane
    # mode. ConnectivityService's actual default network is authoritative.
    deadline = time.monotonic() + 30
    while True:
        connectivity = adb("shell", "dumpsys", "connectivity")
        (OUT / "connectivity.txt").write_text(connectivity)
        default_network = next((line.strip() for line in connectivity.splitlines()
                                if line.strip().startswith("Active default network:")), "missing")
        if default_network == "Active default network: none":
            break
        assert time.monotonic() < deadline, "An active default network remains: " + default_network
        time.sleep(1)
    report["network"] = {"airplaneMode": airplane, "wifiSetting": wifi_setting,
                         "wifiStatus": wifi_status, "mobileDataPreference": mobile_data,
                         "activeDefaultNetwork": default_network}
    assert airplane == "1", report["network"]
    report["device"] = {key: adb("shell", "getprop", prop) for key, prop in {
        "api": "ro.build.version.sdk", "release": "ro.build.version.release", "abi": "ro.product.cpu.abi", "fingerprint": "ro.build.fingerprint",
    }.items()}
    adb("install", "-r", str(OUT / "SecurityLearning-Demo-Android-test.apk"))
    adb("logcat", "-c")
    pid1 = launch()
    wait_for("7개 학습 과정")
    checks.append("Embedded bundle starts offline without Metro; seven-programme heading")
    tap("과정·개념 검색")
    wait_for("과정과 개념 검색어")
    tap("과정과 개념 검색어")
    adb("shell", "input", "text", "ISMS")
    adb("shell", "input", "keyevent", "KEYCODE_BACK")
    tap("ISMS-P 인증심사원")
    tree = wait_for("ISMS")
    assert selected(tree, "ISMS-P 인증심사원")
    checks.append("Native text input and course filter selection")
    adb("shell", "am", "force-stop", PACKAGE)
    assert not adb("shell", f"pidof {PACKAGE} || true")
    pid2 = launch()
    assert pid1 != pid2
    tap("과정·개념 검색")
    tree = wait_for("ISMS")
    assert selected(tree, "ISMS-P 인증심사원")
    checks.append("Search query and selected course survive force-stop in a new process")
    adb("shell", "input", "keyevent", "KEYCODE_BACK")
    wait_for("오늘의 작은 학습")
    tap("플래시카드 이어보기")
    wait_for("기억을 꺼내는 카드")
    tap("다음 카드", scroll=True)
    wait_for("식별과 인증의 차이는 무엇인가요?")
    tap("해설 확인", scroll=True)
    wait_for("식별은 주체가 누구인지 표시하는 단계이고, 인증은 주장한 신원이 맞는지 검증하는 단계입니다.")
    checks.append("Native flashcard navigation and reveal")
    adb("shell", "am", "force-stop", PACKAGE)
    assert not adb("shell", f"pidof {PACKAGE} || true")
    pid3 = launch()
    assert pid2 != pid3
    tap("플래시카드 이어보기")
    tap("해설 확인", scroll=True)
    wait_for("식별과 인증의 차이는 무엇인가요?")
    checks.append("Selected second card survives force-stop; explanation starts hidden")
    assert "RECORD_AUDIO" not in adb("shell", "dumpsys", "package", PACKAGE)
    checks.append("Installed package does not request microphone permission")
    report.update(status="PASS", processIds=[pid1, pid2, pid3], offline=True)
except Exception as error:
    report.update(status="FAIL", error=str(error))
    raise
finally:
    (OUT / "native-ui.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    (OUT / "logcat.txt").write_text(adb("logcat", "-d", "-s", "AndroidRuntime:E", "ReactNativeJS:E"))
    print(json.dumps(report, ensure_ascii=False))
