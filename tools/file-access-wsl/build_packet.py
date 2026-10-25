"""Build a pinned offline handoff ZIP; no network or OS permission tests."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

COMMIT = '95e007848d7abf583db7ca37464716c7e1530198'
TREE = '1b703f03cac8521df4438756e5e21f1ca7abb200'
PINNED = {
    "AGENTS.md": "bdb0f88874eb2630c223a03abdbb5df9c3072cfb",
    "content/drafts/info-sec-industrial-engineer/file-access/answers.ko.md": "726c172b822416d768a653d2c973c28cec4a24b1",
    "content/drafts/info-sec-industrial-engineer/file-access/learning-package.json": "681329256eb7e141fe3dde058b44948910004366",
    "content/drafts/info-sec-industrial-engineer/file-access/lesson.ko.md": "9b9d3519c109609f11bb4a38322c5522f4208166",
    "scripts/file_access_os_regression.py": "8a3bf9088b6f8e6ba85cd7308007661a16163cc1",
    "tests/test_file_access_os_regression.py": "88d342bdbaa64be241cc667c54ebbeac9d4f0a91"
}
TOP = 'SecurityLearning-WSL-Run-20261025'

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    folder = Path(__file__).resolve().parent
    payload = {}
    inputs = {}
    for name, expected in PINNED.items():
        raw = (root/name).read_bytes()
        blob = hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        if blob != expected:
            raise ValueError('pinned source changed: '+name)
        inputs[name] = dict(gitBlob=blob, sha256=hashlib.sha256(raw).hexdigest())
        payload['source/'+name] = raw
    runner = (folder/'run_wsl.py').read_bytes()
    payload['run_wsl.py'] = runner
    payload['README.md'] = (folder/'README.md').read_bytes()
    payload['START-WINDOWS.cmd'] = (folder/'START-WINDOWS.cmd').read_bytes()
    manifest = dict(format='securitylearning.wsl-packet.v1', regressionCommit=COMMIT,
                    regressionTree=TREE, runnerSha256=hashlib.sha256(runner).hexdigest(),
                    inputs=inputs, launcherSha256=hashlib.sha256(payload['START-WINDOWS.cmd']).hexdigest(),
                    readmeSha256=hashlib.sha256(payload['README.md']).hexdigest(),
                    publicationDecision='HOLD', publishable=False)
    payload['packet-manifest.json'] = (json.dumps(manifest, indent=2)+'\n').encode()
    with zipfile.ZipFile(args.output, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
        for name, raw in sorted(payload.items()):
            info = zipfile.ZipInfo(TOP+'/'+name, date_time=(2026, 10, 25, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, raw)
    print(json.dumps(dict(path=str(args.output), bytes=args.output.stat().st_size,
                         sha256=hashlib.sha256(args.output.read_bytes()).hexdigest(),
                         inputFiles=len(inputs), osTestsRun=False)))

if __name__ == '__main__':
    main()

