"""Disposable macOS CI only. Standalone iOS simulator QA; never signs for a store.

Maestro is a host-only QA dependency, not an application dependency. Its driver is
warmed before the network block; the demo is then uninstalled/reinstalled fresh.
PF blocks new non-loopback outbound traffic while leaving established CI traffic
alone. No fake status-bar airplane mode or bundle-export result counts as offline.
"""
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import subprocess
import sys
import tempfile
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "mobile/test-results/ios"
APP_ID = "com.securitylearning.demo"
ANCHOR = "com.apple/securitylearning-offline"
CHECKS = ["offline_korean_launch", "native_search_filter", "search_new_process_restore",
          "native_card_navigation_reveal", "card_new_process_restore", "audio_excluded"]


def run(*args, cwd=ROOT, timeout=120, check=True):
    result = subprocess.run(args, cwd=cwd, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, timeout=timeout)
    if check and result.returncode:
        raise RuntimeError(f"{args[0]} exited {result.returncode}: {result.stdout[-8000:]}")
    return result.stdout


def write(name, value):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def read(name):
    return json.loads((OUT / name).read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare():
    OUT.mkdir(parents=True, exist_ok=True)
    write("native-ui.json", {"status": "NOT_RUN", "platform": "ios", "checks": {
        key: "NOT_RUN" for key in CHECKS}, "limitations": [
        "One iOS simulator, not a physical iPhone or all supported iOS versions",
        "Explicit terminate/relaunch; not low-memory eviction, reboot or background lifecycle coverage",
        "PF blocks new external connections on disposable host; existing host connections are not flushed",
        "Korean POC only; explanation visibility is transient and should restart hidden",
    ]})
    paths = run("git", "ls-files", "-z").split("\0")
    changes = run("git", "status", "--porcelain=v1", "--untracked-files=no").strip()
    assert not changes, changes
    write("source.json", {"requestedHead": os.getenv("SOURCE_HEAD"),
        "checkoutHead": run("git", "rev-parse", "HEAD").strip(),
        "checkoutTree": run("git", "rev-parse", "HEAD^{tree}").strip(),
        "runId": os.getenv("GITHUB_RUN_ID"), "attempt": os.getenv("GITHUB_RUN_ATTEMPT"),
        "trackedChanges": changes, "files": {p: sha(ROOT / p) for p in sorted(paths) if p}})
    write("environment.json", {"macOS": run("sw_vers"), "architecture": run("uname", "-m").strip(),
        "xcode": run("xcodebuild", "-version"), "sdk": run("xcodebuild", "-showsdks"),
        "node": run("node", "--version").strip(), "cocoaPods": run("pod", "--version").strip(),
        "runtimes": json.loads(run("xcrun", "simctl", "list", "runtimes", "--json")),
        "imageOS": os.getenv("ImageOS"), "imageVersion": os.getenv("ImageVersion")})


def build():
    report = {"status": "RUNNING", "configuration": "Release", "signing": "disabled simulator only"}
    write("build.json", report)
    try:
        mobile = ROOT / "mobile"
        # CNG sources are disposable; all editable app/lockfile inputs stay tracked.
        output = run("npx", "expo", "prebuild", "--platform", "ios", "--clean", "--no-install", cwd=mobile, timeout=300)
        (OUT / "prebuild.log").write_text(output)
        output = run("pod", "install", cwd=mobile / "ios", timeout=900)
        (OUT / "pods.log").write_text(output)
        workspace, = list((mobile / "ios").glob("*.xcworkspace"))
        schemes = json.loads(run("xcodebuild", "-list", "-json", "-workspace", str(workspace)))
        scheme = workspace.stem
        assert scheme in schemes["workspace"]["schemes"], schemes
        derived = Path(tempfile.mkdtemp(prefix="securitylearning-ios-build-"))
        with (OUT / "xcodebuild.log").open("w") as log:
            subprocess.run(["xcodebuild", "-workspace", str(workspace), "-scheme", scheme,
                "-configuration", "Release", "-sdk", "iphonesimulator", "-destination", "generic/platform=iOS Simulator",
                "-derivedDataPath", str(derived), "CODE_SIGNING_ALLOWED=NO", "CODE_SIGNING_REQUIRED=NO", "build"],
                cwd=mobile, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=1800)
        app, = list((derived / "Build/Products/Release-iphonesimulator").glob("*.app"))
        info = plistlib.loads((app / "Info.plist").read_bytes())
        assert info["CFBundleIdentifier"] == APP_ID
        assert info["CFBundleSupportedPlatforms"] == ["iPhoneSimulator"]
        assert "NSMicrophoneUsageDescription" not in info
        assert "NSSpeechRecognitionUsageDescription" not in info
        assert "audio" not in info.get("UIBackgroundModes", [])
        bundle = app / "main.jsbundle"
        assert bundle.is_file() and bundle.stat().st_size > 0
        assert bundle.read_bytes()[:8].hex() == "c61fbc03c103191f", "Expected embedded Hermes release bytecode"
        assert not run("git", "status", "--porcelain=v1", "--untracked-files=no").strip(), "CNG changed tracked build inputs"
        run("ditto", "-c", "-k", "--keepParent", str(app), str(OUT / "SecurityLearning-Demo-iOS-simulator.zip"))
        write("native-inputs.json", {str(p.relative_to(mobile)): sha(p)
              for p in sorted((mobile / "ios").rglob("*")) if p.is_file() and
              (p.name in {"Podfile", "Podfile.lock", "Podfile.properties.json", "project.pbxproj", "Info.plist", "AppDelegate.swift"})
              and "Pods" not in p.parts})
        report.update(status="PASS", appPath=str(app), bundleIdentifier=APP_ID,
            minimumOS=info.get("MinimumOSVersion"), supportedPlatforms=info.get("CFBundleSupportedPlatforms"),
            bundleSHA256=sha(bundle), appFiles={str(p.relative_to(app)): sha(p) for p in sorted(app.rglob("*")) if p.is_file()},
            zipSHA256=sha(OUT / "SecurityLearning-Demo-iOS-simulator.zip"), audioExcluded=True)
    except Exception as error:
        report.update(status="FAIL", error=str(error))
        raise
    finally:
        write("build.json", report)


def cleanup():
    # This anchor belongs only to this check on a disposable runner.
    if (OUT / "pf-token.txt").exists():
        run("sudo", "pfctl", "-a", ANCHOR, "-F", "all")
        token = (OUT / "pf-token.txt").read_text().strip()
        run("sudo", "pfctl", "-X", token)
        (OUT / "pf-token.txt").unlink()
        write("network-restored.json", {"status": "PASS", "anchor": ANCHOR})


def checkpoint():
    """Reuse only the pinned, successfully built app, with QA-only overrides."""
    archive = Path(sys.argv[2])
    assert sha(archive) == "b638d3616069a34c319e89785429233957221840ad3d63d66b5095a0efd3fa4b"
    current = read("source.json")
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        built = json.loads(z.read("build.json"))
        source = json.loads(z.read("source.json"))
        assert built["status"] == "PASS" and built["supportedPlatforms"] == ["iPhoneSimulator"]
        assert source["checkoutHead"] == "281bef2a1da39463a9b7cbb118471c1c1d0750e3"
        assert source["runId"] == "39942417178" and source["attempt"] == "1"
        overrides = {"scripts/verify-mobile-ios.py", ".github/workflows/mobile-ios.yml", "mobile/IOS_NATIVE_QA.md"}
        assert current["files"].keys() == source["files"].keys(), "Checkpoint source inventory changed"
        unchanged = [p for p in current["files"] if p not in overrides]
        assert all(current["files"][p] == source["files"][p] for p in unchanged), "App/build source changed; fresh build required"
        app_zip = OUT / "SecurityLearning-Demo-iOS-simulator.zip"
        app_zip.write_bytes(z.read(app_zip.name))
        assert sha(app_zip) == built["zipSHA256"] == "ab934d152174ef1566b3f25b3d4719f565753be6f04ea718f1443c3ae8d3ffbe"
        for name in ["native-inputs.json", "xcodebuild.log", "pods.log", "prebuild.log"]:
            (OUT / name).write_bytes(z.read(name))
        write("build-source.json", source)
        write("build-environment.json", json.loads(z.read("environment.json")))
    unpacked = Path(tempfile.mkdtemp(prefix="securitylearning-ios-checkpoint-"))
    with zipfile.ZipFile(app_zip) as z:
        assert z.testzip() is None
        assert all(not Path(n).is_absolute() and ".." not in Path(n).parts for n in z.namelist())
        for name, digest in built["appFiles"].items():
            assert hashlib.sha256(z.read("SecurityLearningDemo.app/" + name)).hexdigest() == digest
    run("ditto", "-x", "-k", str(app_zip), str(unpacked))
    app = unpacked / "SecurityLearningDemo.app"
    assert plistlib.loads((app / "Info.plist").read_bytes())["CFBundleIdentifier"] == APP_ID
    built.update(appPath=str(app), reusedBuild=True, buildRunId=source["runId"], buildSourceHead=source["checkoutHead"],
                 verificationSourceHead=current["checkoutHead"], unchangedSourceCount=len(unchanged), allowedQAOverrides=sorted(overrides))
    write("build.json", built)


def block_network():
    # Probe a numeric destination to avoid confusing DNS failure with offline.
    probe = ["curl", "--noproxy", "*", "--connect-timeout", "4", "--max-time", "6", "-I", "https://1.1.1.1"]
    subprocess.run(probe, capture_output=True, check=True, timeout=10)
    rules = run("sudo", "pfctl", "-sr")
    assert 'anchor "com.apple/*"' in rules, "PF wildcard anchor is required; offline QA blocked"
    enabled = run("sudo", "pfctl", "-E")
    match = re.search(r"Token\s*:\s*(\d+)", enabled)
    assert match, enabled
    (OUT / "pf-token.txt").write_text(match[1])
    config = OUT / "offline.pf"
    config.write_text("block drop out quick on ! lo0 all\n")
    run("sudo", "pfctl", "-a", ANCHOR, "-f", str(config))
    active = run("sudo", "pfctl", "-a", ANCHOR, "-sr")
    assert "block drop out quick" in active and "lo0" in active, active
    blocked = subprocess.run(probe, capture_output=True, text=True, timeout=10)
    assert blocked.returncode != 0, "External HTTPS connection still succeeds"
    write("network.json", {"status": "PASS", "baselineExternalHTTPS": "PASS", "blockedExternalHTTPSExit": blocked.returncode,
        "rules": active, "pfStatus": run("sudo", "pfctl", "-s", "info"), "scope": "host new IPv4/IPv6 outbound except loopback"})


def verify():
    report = read("native-ui.json")
    report["status"] = "RUNNING"
    device = None
    scratch = Path(tempfile.mkdtemp(prefix="securitylearning-ios-qa-"))
    try:
        app = Path(read("build.json")["appPath"])
        runtimes = json.loads(run("xcrun", "simctl", "list", "runtimes", "--json"))["runtimes"]
        runtime = sorted((r for r in runtimes if r.get("isAvailable") and r["identifier"].startswith("com.apple.CoreSimulator.SimRuntime.iOS-")
                          and any(t["name"].startswith("iPhone") and "Duo" not in t["name"] for t in r.get("supportedDeviceTypes", []))),
                         key=lambda r: tuple(int(n) for n in r["version"].split(".")))[-1]
        # Global devicetypes also includes obsolete iPhones. Select only a type
        # explicitly supported by this runtime, preferring a conventional phone.
        types = [t for t in runtime["supportedDeviceTypes"] if t["name"].startswith("iPhone") and "Duo" not in t["name"]]
        kind = next((t for t in types if t["name"] == "iPhone 17 Pro"), types[0])
        device = run("xcrun", "simctl", "create", "SecurityLearning-iOS-QA", kind["identifier"], runtime["identifier"]).strip()
        report["device"] = {"udid": device, "type": kind, "runtime": runtime}
        run("xcrun", "simctl", "boot", device)
        run("xcrun", "simctl", "bootstatus", device, "-b", timeout=180)
        run("xcrun", "simctl", "spawn", device, "defaults", "write", "NSGlobalDomain", "AppleLanguages", "-array", "ko")
        run("xcrun", "simctl", "install", device, str(app))

        def flow(name, commands):
            path = scratch / (name + ".yaml")
            path.write_text("appId: " + APP_ID + "\n---\n" + commands)
            result = subprocess.run(["maestro", "--device", device, "test", "--format", "junit", "--output", str(OUT / (name + ".xml")),
                "--debug-output", str(scratch / name), str(path)], cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=150)
            (OUT / (name + ".log")).write_text(result.stdout)
            # Retain text diagnostics only, never the driver's screenshots.
            for debug in (scratch / name).rglob("*"):
                if debug.is_file() and debug.suffix in {".json", ".xml", ".log"}:
                    relative = debug.relative_to(scratch / name)
                    target = OUT / "driver-text" / name / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(debug.read_bytes())
            assert result.returncode == 0, result.stdout[-6000:]

        def scroll(label, direction="DOWN"):
            # Maestro text selectors are regular expressions; punctuation in
            # authored card questions must stay literal, including '?' and '.'.
            return "- scrollUntilVisible:\n    element:\n      text: " + json.dumps(re.escape(label), ensure_ascii=False) + "\n    direction: " + direction + "\n    timeout: 30000\n"

        # Prepare native driver online. These observations are not QA passes.
        run("xcrun", "simctl", "launch", device, APP_ID)
        flow("driver-warmup", '- extendedWaitUntil:\n    visible: "오늘의 작은 학습"\n    timeout: 60000\n')
        run("xcrun", "simctl", "terminate", device, APP_ID)
        run("xcrun", "simctl", "uninstall", device, APP_ID)
        run("xcrun", "simctl", "install", device, str(app))
        block_network()
        report["network"] = read("network.json")
        pids = []
        report["processIds"] = pids

        def launch():
            output = run("xcrun", "simctl", "launch", device, APP_ID)
            pid = int(output.strip().split(":")[-1])
            assert pid not in pids, "Expected a new application process"
            pids.append(pid)

        def save_and_terminate(expected):
            container = Path(run("xcrun", "simctl", "get_app_container", device, APP_ID, "data").strip())
            deadline = time.monotonic() + 15
            while True:
                stored = None
                for path in container.rglob("manifest.json"):
                    try:
                        value = json.loads(path.read_text()).get("securitylearning-mobile-preferences-v1")
                        if isinstance(value, str):
                            stored = json.loads(value)
                    except (ValueError, OSError):
                        continue
                if stored and all(stored[section][key] == value for section, key, value in expected):
                    break
                assert time.monotonic() < deadline, "AsyncStorage did not persist expected preferences"
                time.sleep(.25)
            report.setdefault("persistedPreferences", []).append(stored)
            run("xcrun", "simctl", "terminate", device, APP_ID)
            process = subprocess.run(["kill", "-0", str(pids[-1])], capture_output=True)
            assert process.returncode != 0, "Terminated simulator app process is still present"

        launch()
        flow("01-launch", '- extendedWaitUntil:\n    visible: "오늘의 작은 학습"\n    timeout: 60000\n- assertVisible: "직접 작성한 합성 학습 예시입니다. 공식 기출·자격 역량 증명이 아닙니다."\n'
             + scroll("7개 학습 과정") + scroll("과정·개념 검색", "UP"))
        report["checks"]["offline_korean_launch"] = "PASS"
        report["checks"]["audio_excluded"] = "PASS"
        # Shared search includes the course name in a concept's searchable text:
        # ISMS + isms-p returns one course and two concepts, not zero concepts.
        flow("02-search", ''
             + '- tapOn: "과정·개념 검색"\n- tapOn: "과정과 개념 검색어"\n- inputText: "ISMS"\n- hideKeyboard\n'
             + scroll("ISMS-P 인증심사원") + '- tapOn: "ISMS-P 인증심사원"\n- assertVisible:\n    text: "ISMS-P 인증심사원"\n    selected: true\n'
             + scroll("과정 1개 · 개념 2개"))
        report["checks"]["native_search_filter"] = "PASS"
        save_and_terminate([("search", "q", "ISMS"), ("search", "course", "isms-p")])
        launch()
        flow("02-search-restore", '- extendedWaitUntil:\n    visible: "오늘의 작은 학습"\n    timeout: 60000\n'
             + scroll("과정·개념 검색") + '- tapOn: "과정·개념 검색"\n- assertVisible: "ISMS"\n'
             + scroll("ISMS-P 인증심사원") + '- assertVisible:\n    text: "ISMS-P 인증심사원"\n    selected: true\n'
             + scroll("과정 1개 · 개념 2개"))
        report["checks"]["search_new_process_restore"] = "PASS"
        save_and_terminate([("search", "q", "ISMS")])
        launch()
        flow("03-card", '- extendedWaitUntil:\n    visible: "오늘의 작은 학습"\n    timeout: 60000\n'
             + scroll("플래시카드 이어보기") + '- tapOn: "플래시카드 이어보기"\n'
             + scroll("다음 카드") + '- tapOn: "다음 카드"\n'
             + scroll("식별과 인증의 차이는 무엇인가요?", "UP") + '- assertVisible: "식별과 인증의 차이는 무엇인가요[?]"\n'
             + scroll("해설 확인") + '- tapOn: "해설 확인"\n'
             + scroll("식별은 주체가 누구인지 표시하는 단계이고, 인증은 주장한 신원이 맞는지 검증하는 단계입니다."))
        report["checks"]["native_card_navigation_reveal"] = "PASS"
        save_and_terminate([("flashcards", "card", "fc-2")])
        launch()
        flow("04-card-restore", '- extendedWaitUntil:\n    visible: "오늘의 작은 학습"\n    timeout: 60000\n'
             + scroll("플래시카드 이어보기") + '- tapOn: "플래시카드 이어보기"\n'
             + scroll("식별과 인증의 차이는 무엇인가요?") + '- assertVisible: "식별과 인증의 차이는 무엇인가요[?]"\n'
             + scroll("해설 확인") + '- assertVisible: "해설 확인"\n- assertNotVisible: "해설 숨기기"\n- tapOn: "해설 확인"\n'
             + scroll("식별은 주체가 누구인지 표시하는 단계이고, 인증은 주장한 신원이 맞는지 검증하는 단계입니다."))
        report["checks"]["card_new_process_restore"] = "PASS"
        assert read("build.json")["audioExcluded"] is True
        report["checks"]["audio_excluded"] = "PASS"
        report.update(status="PASS", offline=True, processIds=pids)
        (OUT / "pf-counters.txt").write_text(run("sudo", "pfctl", "-a", ANCHOR, "-vvsr"))
    except Exception as error:
        report.update(status="FAIL", error=str(error))
        raise
    finally:
        write("native-ui.json", report)
        cleanup()
        if device:
            run("xcrun", "simctl", "shutdown", device, check=False)
            run("xcrun", "simctl", "delete", device, check=False)


def finalize():
    build_result = read("build.json") if (OUT / "build.json").exists() else {"status": "NOT_RUN"}
    native = read("native-ui.json") if (OUT / "native-ui.json").exists() else {"status": "NOT_RUN"}
    status = "PASS" if build_result["status"] == native["status"] == "PASS" and all(
        native["checks"].get(key) == "PASS" for key in CHECKS) else "VALIDATION_HOLD"
    write("gate.json", {"status": status, "platform": "ios", "build": build_result["status"],
        "native": native["status"], "sourceHead": os.getenv("SOURCE_HEAD"),
        "note": "Android and bundle exports cannot satisfy this gate"})
    assert status == "PASS", "iOS native validation remains on HOLD; inspect build/native reports"


if __name__ == "__main__":
    {"prepare": prepare, "build": build, "checkpoint": checkpoint, "verify": verify, "cleanup": cleanup, "finalize": finalize}[sys.argv[1]]()
