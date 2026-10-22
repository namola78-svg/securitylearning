"""Inspect the exact APK that the emulator will install; no signing credentials."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "mobile/test-results/android"
OUT.mkdir(parents=True, exist_ok=True)
apk = OUT / "SecurityLearning-Demo-Android-test.apk"
shutil.copyfile(ROOT / "mobile/android/app/build/outputs/apk/release/app-release.apk", apk)
sdk = Path(os.environ["ANDROID_HOME"])
tools = sdk / "build-tools/37.0.0"


def run(*args):
    return subprocess.check_output([str(a) for a in args], text=True, stderr=subprocess.STDOUT)


badging = run(tools / "aapt", "dump", "badging", apk)
permissions = run(tools / "aapt", "dump", "permissions", apk)
signature = run(tools / "apksigner", "verify", "--verbose", "--print-certs", apk)
assert "name='com.securitylearning.demo'" in badging
assert "application-debuggable" not in badging
assert "android.permission.RECORD_AUDIO" not in permissions
assert "CN=Android Debug" in signature, "Only the template internal-test signer is allowed"
with zipfile.ZipFile(apk) as archive:
    assert archive.testzip() is None
    bundle = archive.read("assets/index.android.bundle")
    assert bundle[:8] == bytes.fromhex("c61fbc03c103191f"), "Expected embedded Hermes bytecode"
    abis = sorted({name.split("/")[1] for name in archive.namelist() if name.startswith("lib/")})
    assert abis == ["arm64-v8a", "x86_64"], abis
    bundle_sha = hashlib.sha256(bundle).hexdigest()
report = {
    "status": "PASS", "apk": apk.name, "bytes": apk.stat().st_size,
    "sha256": hashlib.sha256(apk.read_bytes()).hexdigest(), "abis": abis,
    "embeddedHermesSha256": bundle_sha, "badging": badging,
    "permissions": permissions, "signature": signature,
    "distribution": "Internal demo testing only; public debug signing key; not a store release",
}
(OUT / "apk.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps({key: report[key] for key in ["status", "apk", "bytes", "sha256", "abis"]}))
