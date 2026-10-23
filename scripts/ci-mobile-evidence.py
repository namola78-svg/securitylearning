"""Preserve setup outcomes and bind a fresh APK to its build and native QA run."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'mobile/test-results/android'
OUT.mkdir(parents=True, exist_ok=True)


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True).strip()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def context():
    files = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT).split(b'\0')
    return {
        'requestedHead': os.environ['SOURCE_HEAD'],
        'checkoutHead': git('rev-parse', 'HEAD'),
        'checkoutTree': git('rev-parse', 'HEAD^{tree}'),
        'runId': os.environ['GITHUB_RUN_ID'],
        'runAttempt': os.environ['GITHUB_RUN_ATTEMPT'],
        'trackedChanges': git('status', '--porcelain=v1', '--untracked-files=no'),
        'sourceSha256': {p.decode(): digest(ROOT / p.decode()) for p in files if p},
    }


mode = sys.argv[1]
if mode == 'start':
    result = context()
    assert not result['trackedChanges'], 'Tracked sources must be clean'
    (OUT / 'setup-context.json').write_text(json.dumps(result, indent=2) + '\n')
elif mode == 'outcomes':
    steps = json.loads(os.environ['STEP_OUTCOMES_JSON'])
    result = {'job': os.environ['GITHUB_JOB'], 'runId': os.environ['GITHUB_RUN_ID'],
              'runAttempt': os.environ['GITHUB_RUN_ATTEMPT'], 'steps': steps}
    (OUT / ('outcomes-' + os.environ['GITHUB_JOB'] + '.json')).write_text(json.dumps(result, indent=2) + '\n')
elif mode == 'bind':
    source = json.loads((OUT / 'source.json').read_text())
    setup = json.loads((OUT / 'setup-context.json').read_text())
    apk = json.loads((OUT / 'apk.json').read_text())
    qa = context()
    for key in ('requestedHead', 'checkoutHead', 'checkoutTree', 'runId', 'runAttempt', 'sourceSha256'):
        assert source[key] == qa[key] == setup[key], key
    assert not source['trackedChanges'] and not qa['trackedChanges']
    assert apk['status'] == 'PASS'
    binary = OUT / 'SecurityLearning-Demo-Android-test.apk'
    assert binary.stat().st_size == apk['bytes']
    assert digest(binary) == apk['sha256'], 'APK digest mismatch'
    result = {'apkSha256': apk['sha256'], 'apkBytes': apk['bytes'], 'build': source, 'qa': qa,
              'historicalApk': {'sourceHead': '11909c80d7e078658a3c6d2c9e458501507b7874',
                                'sha256': '064631570eed021e3d63c64a4d6644ba7d3b954e699ecf197f720054a7703b67',
                                'runId': '39866872311', 'separateHistoricalEvidence': True}}
    (OUT / 'qa-binding.json').write_text(json.dumps(result, indent=2) + '\n')
else:
    raise SystemExit('Unknown evidence command: ' + mode)
