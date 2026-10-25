"""Run the pinned offline permission packet in a fresh Linux /tmp directory.

No network, package installation, account changes, mounts or permission grants.
Parent root is required only to construct owned synthetic fixture metadata;
the regression itself checks dropped child identities before exact access tests.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import signal
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
import zipfile

EXPECTED_COMMIT = '95e007848d7abf583db7ca37464716c7e1530198'
SOURCE_PATHS = {
    'AGENTS.md',
    'scripts/file_access_os_regression.py',
    'tests/test_file_access_os_regression.py',
    'content/drafts/info-sec-industrial-engineer/file-access/learning-package.json',
    'content/drafts/info-sec-industrial-engineer/file-access/lesson.ko.md',
    'content/drafts/info-sec-industrial-engineer/file-access/answers.ko.md',
}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def verify_packet(packet):
    manifest = json.loads((packet/'packet-manifest.json').read_bytes())
    if manifest['regressionCommit'] != EXPECTED_COMMIT or set(manifest['inputs']) != SOURCE_PATHS:
        raise ValueError('unexpected packet revision or input paths')
    if digest(Path(__file__).read_bytes()) != manifest['runnerSha256']:
        raise ValueError('runner digest mismatch')
    for name, key in [('START-WINDOWS.cmd', 'launcherSha256'), ('README.md', 'readmeSha256')]:
        if digest((packet/name).read_bytes()) != manifest[key]:
            raise ValueError('packet helper digest mismatch: '+name)
    inputs = {}
    for name, expected in manifest['inputs'].items():
        path = packet/'source'/name
        if path.is_symlink():
            raise ValueError('packet symlink rejected')
        raw = path.read_bytes()
        blob = hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        if digest(raw) != expected['sha256'] or blob != expected['gitBlob']:
            raise ValueError('packet source digest mismatch: '+name)
        inputs[name] = raw
    return manifest, inputs


def command(args, cwd, timeout):
    env = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME', 'PYTHONSTARTUP'}}
    process = subprocess.Popen(args, cwd=cwd, env=env, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, start_new_session=True)
    try:
        stdout, stderr = process.communicate(timeout=timeout)
        return dict(exit=process.returncode, timedOut=False), stdout, stderr
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        stdout, stderr = process.communicate()
        return dict(exit=process.returncode, timedOut=True), stdout, stderr


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-package', action='store_true', help='verify packet only; no OS tests')
    parser.add_argument('--output', type=Path, help='new result ZIP path; existing files are never replaced')
    args = parser.parse_args()
    packet = Path(__file__).resolve().parent
    manifest, inputs = verify_packet(packet)
    if args.check_package:
        print(json.dumps(dict(status='PACKET_HASHES_PASS', inputs=len(inputs), osTestsRun=False)))
        return 0
    if platform.system() != 'Linux' or sys.version_info < (3, 10):
        raise ValueError('Linux with Python 3.10+ required')
    if os.geteuid() != 0:
        raise ValueError('run this packet through WSL --user root; no sudo/account changes are performed')
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    output = (args.output or packet/('SecurityLearning-WSL-Result-'+stamp+'.zip')).resolve()
    if output.exists():
        raise ValueError('result path already exists; choose a new --output path')
    before = {name: digest(raw) for name, raw in inputs.items()}
    evidence = {}
    status, exit_code = 'FAIL', 1
    work_path = None
    try:
        with tempfile.TemporaryDirectory(prefix='sl-wsl-file-access-', dir='/tmp') as directory:
            work = Path(directory)
            work_path = work
            for name, raw in inputs.items():
                path = work/name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
            tests, test_out, test_err = command(
                [sys.executable, '-I', '-m', 'unittest', 'discover', '-s', 'tests',
                 '-p', 'test_file_access_os_regression.py', '-v'], work, 60)
            cli, cli_out, cli_err = command(
                [sys.executable, '-I', 'scripts/file_access_os_regression.py'], work, 120)
            evidence.update({'unittest.stdout.log': test_out, 'unittest.stderr.log': test_err,
                             'os-result.json': cli_out, 'os.stderr.log': cli_err})
            unchanged = all(digest((work/name).read_bytes()) == before[name] for name in inputs)
            packet_unchanged = all(digest((packet/'source'/name).read_bytes()) == before[name] for name in inputs)
            result = None
            try:
                result = json.loads(cli_out)
            except (UnicodeError, ValueError):
                pass
            matching_code = result is not None and result.get('scriptSha256') == before['scripts/file_access_os_regression.py']
            if matching_code and unchanged and packet_unchanged and not tests['timedOut'] and not cli['timedOut'] and tests['exit'] == 0:
                if cli['exit'] == 0 and result.get('status') == 'PASS' and result.get('exactDecisionsPassed') == 12 and result.get('exactDecisionsNotRun') == 0 and result.get('exactDecisionsFailed') == 0:
                    status, exit_code = 'PASS', 0
                elif cli['exit'] == 2 and result.get('status') in {'PARTIAL', 'NOT_RUN'}:
                    status, exit_code = 'PARTIAL', 2
            receipt = dict(format='securitylearning.wsl-file-access-handoff.v1', status=status,
                           createdUtc=datetime.now(timezone.utc).isoformat(), regressionCommit=EXPECTED_COMMIT,
                           runnerSha256=digest(Path(__file__).read_bytes()), sourceSha256=before,
                           python=platform.python_version(), kernel=platform.release(),
                           wslKernelObserved='microsoft' in platform.release().lower(),
                           unittestProcess=tests, osProcess=cli, sourceUnchanged=unchanged,
                           packetUnchanged=packet_unchanged, matchingRegressionCode=matching_code,
                           publishable=False, publicationDecision='HOLD', officialMappingApproval='HOLD',
                           rightsStatus='UNKNOWN', operationalCertification=False)
    finally:
        if work_path is not None and work_path.exists():
            raise RuntimeError('owned staging directory cleanup incomplete')
    receipt['stagingDirectoryRemoved'] = True
    evidence['receipt.json'] = (json.dumps(receipt, ensure_ascii=False, indent=2)+'\n').encode()
    evidence['packet-manifest.json'] = (packet/'packet-manifest.json').read_bytes()
    evidence['evidence-sha256.json'] = (json.dumps({name: digest(raw) for name, raw in evidence.items()}, indent=2)+'\n').encode()
    # Exclusive creation: this is the only output outside newly allocated /tmp trees.
    with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
        for name, raw in sorted(evidence.items()):
            archive.writestr(name, raw)
    print(json.dumps(dict(status=status, resultZip=str(output), exitCode=exit_code,
                          exactOsResult='See os-result.json; never substitute supplemental controls',
                          publicationDecision='HOLD'), ensure_ascii=False, indent=2))
    return exit_code


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as exc:
        print(json.dumps(dict(status='FAIL', detail=str(exc), publicationDecision='HOLD'), ensure_ascii=False), file=sys.stderr)
        sys.exit(1)
