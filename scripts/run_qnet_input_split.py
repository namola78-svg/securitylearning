"""Run unchanged historical validators against an isolated overlay, with separate current data.

No source checkout, approval state or original input is written. Only a new
report directory and disposable workspaces are created. No source bodies are fetched.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    from .qnet_review_validation import load_json, git_blob_sha
except ImportError:
    from qnet_review_validation import load_json, git_blob_sha

ROOT = Path(__file__).resolve().parents[1]
LAYOUT = Path('ontology/qnet-input-layout-v1.json')
PRIOR_MD = Path('ontology/QNET_INFO_PROCESS_ENGINEER_REVISED_DRAFTS_20261020.md')
PRIOR_SHA = 'a957097bdd5a34662a5dfd828ac77f2bcf29a5ab'
SOURCE_COMMIT = '55bcbeb9c6c790c9059344828e9d11d50d6020a6'
VALIDATOR_COMMIT = 'e98264af192b398498ade9a240e0232414847e5a'
CONFLICTS = {f'ontology/QNET_INFO_PROCESS_ENGINEER_{part}_20261020.{ext}'
             for part in ('C12_EVIDENCE', 'REVISED_DRAFTS') for ext in ('json', 'md')}
HISTORICAL_CLIS = (
    'qnet_review_validation.py', 'qnet_supplement_validation.py',
    'qnet_worksheet_validation.py', 'qnet_revision_validation.py',
    'qnet_recorded_snapshot_validation.py', 'qnet_c11_validation.py',
    'qnet_c11_recorded_evidence_validation.py',
)


def checked_path(root, relative):
    relative = Path(relative)
    if relative.is_absolute() or '..' in relative.parts:
        raise ValueError('input path must be a bounded relative path')
    root = root.resolve()
    path = root / relative
    for i in range(1, len(relative.parts) + 1):
        if root.joinpath(*relative.parts[:i]).is_symlink():
            raise ValueError('input symlink is not accepted: ' + str(relative))
    if not path.resolve().is_relative_to(root):
        raise ValueError('input path escapes checkout')
    return path


def inspect_inputs(repo, prior):
    layout = load_json(repo / LAYOUT)
    if set(layout) != {'format', 'sourceCommit', 'validatorCommit', 'currentRecords', 'historicalRecords', 'approvalBoundary'}:
        raise ValueError('unknown input layout fields')
    if layout['format'] != 'QNET_REVIEW_INPUT_LAYOUT_V1':
        raise ValueError('unknown input layout')
    if (layout['sourceCommit'], layout['validatorCommit']) != (SOURCE_COMMIT, VALIDATOR_COMMIT):
        raise ValueError('source/validator pins changed; review the layout explicitly')
    if {r['originalPath'] for r in layout['historicalRecords']} != CONFLICTS or len(layout['historicalRecords']) != 4:
        raise ValueError('historical inventory must contain exactly the four conflicting paths')
    if len(layout['currentRecords']) != 16:
        raise ValueError('current record inventory must contain all 16 pinned review records')
    boundary = {'canonicalApprovals': 0, 'personalHumanApprovals': 0,
        'officialMappingsCreated': 0, 'reusePermissionsGranted': 0, 'publicationDecision': 'HOLD'}
    if json.dumps(layout['approvalBoundary'], sort_keys=True) != json.dumps(boundary, sort_keys=True):
        raise ValueError('layout must not create approval authority')
    rows = []

    def check(role, root, path, expected):
        data = checked_path(root, path).read_bytes()
        actual = git_blob_sha(data)
        if actual != expected:
            raise ValueError(role + ':' + str(path) + ':GIT_BLOB_MISMATCH')
        rows.append({'role': role, 'path': str(path), 'bytes': len(data), 'blobSha': actual})

    for path, sha in layout['currentRecords'].items():
        if not path.startswith('ontology/') or Path(path).suffix not in ('.json', '.md'):
            raise ValueError('current checkout supplies data only')
        check('current', repo, path, sha)
    for row in layout['historicalRecords']:
        if set(row) != {'originalPath', 'preservedPath', 'blobSha'}:
            raise ValueError('unknown historical record fields')
        expected_path = 'ontology/history/pr14/' + row['originalPath']
        if row['preservedPath'] != expected_path:
            raise ValueError('historical record is not in its separate namespace')
        if row['blobSha'] == layout['currentRecords'][row['originalPath']]:
            raise ValueError('historical/current roles must not collapse')
        check('historical', repo, row['preservedPath'], row['blobSha'])
    check('prior-markdown', prior, PRIOR_MD, PRIOR_SHA)
    return layout, rows


def prepare_workspaces(repo, prior, directory):
    """Validate all subjects before copying; overlay history only in a new directory."""
    layout, inventory = inspect_inputs(repo, prior)
    historical, current, past = [directory / name for name in ('historical', 'current', 'prior')]
    for root in (historical, current, past):
        root.mkdir(exist_ok=False)
    for name in ('scripts', 'tests', 'tests_new_records', 'ontology'):
        shutil.copytree(repo / name, historical / name,
            ignore=shutil.ignore_patterns('__pycache__', '*.pyc', 'history'))
    for record in layout['historicalRecords']:
        shutil.copyfile(repo / record['preservedPath'], historical / record['originalPath'])
    for relative in layout['currentRecords']:
        target = current / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(repo / relative, target)
    (past / PRIOR_MD).parent.mkdir(parents=True)
    shutil.copyfile(prior / PRIOR_MD, past / PRIOR_MD)
    return historical, current, past, inventory


def new_report_directory(repo, prior, output):
    if output.is_symlink():
        raise ValueError('report directory must not be a symlink')
    output = output.resolve()
    if output.exists():
        raise ValueError('report directory already exists; choose a new path')
    protected = [repo / p for p in ('ontology', 'scripts', 'tests', 'tests_new_records', 'tests_input_split')]
    protected.append(prior)
    if any(output.is_relative_to(p.resolve()) for p in protected):
        raise ValueError('report directory overlaps protected inputs/code')
    return output


def run_suite(repo, prior, report_dir):
    report_dir = new_report_directory(repo, prior, report_dir)
    layout, before = inspect_inputs(repo, prior)
    report_dir.mkdir(parents=True, exist_ok=False)
    steps = []
    with tempfile.TemporaryDirectory(prefix='qnet-input-split-') as temporary:
        historical, current, past, _ = prepare_workspaces(repo, prior, Path(temporary))
        commands = [(Path(name).stem, [sys.executable, 'scripts/' + name], None) for name in HISTORICAL_CLIS]
        commands += [
            ('current-c11', [sys.executable, 'scripts/qnet_c11_current_context_validation.py', str(current)], None),
            ('current-c12', [sys.executable, 'scripts/qnet_c12_current_context_validation.py', str(current)], None),
            ('current-new-records', [sys.executable, 'scripts/qnet_c01_c12_record_validation.py', str(current), str(past),
                                   '--report', str(report_dir / 'current-new-records.json')], None),
            ('historical-regressions', [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'], 291),
            ('new-record-regressions', [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests_new_records', '-v'], 48),
        ]
        for name, command, count in commands:
            try:
                result = subprocess.run(command, cwd=historical, capture_output=True, text=True, timeout=180)
                text = result.stdout + result.stderr
                code = result.returncode
            except subprocess.TimeoutExpired as exc:
                text, code = str(exc), 2
            observed = re.findall(r'Ran (\d+) tests in ', text) if count is not None else []
            if count is not None and code == 0 and observed != [str(count)]:
                text += '\nEXPECTED_TEST_COUNT_MISMATCH\n'
                code = 1
            with (report_dir / (name + '.log')).open('x', encoding='utf-8') as log:
                log.write(text)
            steps.append({'name': name, 'exitCode': code, 'expectedTests': count,
                          'observedTests': int(observed[0]) if len(observed) == 1 else None,
                          'status': 'PASS' if code == 0 else 'FAIL'})
            print(name + ': ' + steps[-1]['status'], flush=True)
            if count is not None:
                print('testSummary=' + json.dumps(steps[-1]), flush=True)
            if code:
                print(text[-6000:], file=sys.stderr)
                break
    _, after = inspect_inputs(repo, prior)
    result = {'status': 'PASS' if len(steps) == 12 and all(s['exitCode'] == 0 for s in steps) and before == after else 'FAIL',
        'sourceCommit': layout['sourceCommit'], 'historicalValidatorCommit': layout['validatorCommit'],
        'inventory': before, 'steps': steps, 'originalInputsUnchanged': before == after,
        'historicalAndCurrentInputsSeparated': True, 'sourceBodiesReacquired': False,
        'wholeMeaningVerified': False, 'humanApprovalsCreated': 0, 'canonicalApprovalsCreated': 0,
        'officialMappingsCreated': 0, 'reusePermissionsGranted': 0, 'publicationDecision': 'HOLD'}
    with (report_dir / 'input-split-result.json').open('x', encoding='utf-8') as output:
        output.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prior-root', type=Path, required=True)
    parser.add_argument('--report-dir', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = run_suite(ROOT, args.prior_root, args.report_dir)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
        print('QNET_INPUT_SPLIT_INVALID: ' + str(exc), file=sys.stderr)
        return 2
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
