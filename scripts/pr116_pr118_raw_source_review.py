"""Reproduce the fixed PR120 raw-source review; all three originals are required.

No source downloads, HTML/script/example execution, original result rewrites,
canonical approvals or runtime/database writes are performed.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import pr116_pr118_compatibility as compatibility

EXPECTED_RESULTS = {'handbook': 'PASS_235_SELECTED_VALUES',
                    'catalogDrafts': 'PASS_17_RECORDS', 'catalogWorksheet': 'PASS_17_RECORDS'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def checked_source(path):
    path = Path(path).absolute()
    require(all(not p.is_symlink() for p in [path, *path.parents]), 'RAW_SOURCE_SYMLINK')
    require(path.is_file(), 'RAW_SOURCE_MISSING:' + path.name)
    return path


def verify_sources(sources, expected):
    require(set(sources) == set(EXPECTED_RESULTS) == set(expected), 'ALL_THREE_ORIGINALS_REQUIRED')
    paths = {key: checked_source(path) for key, path in sources.items()}
    require(len(set(paths.values())) == 3, 'DUPLICATE_RAW_SOURCE')
    observed = {}
    for key, path in paths.items():
        raw = path.read_bytes()
        record = {'sha256': hashlib.sha256(raw).hexdigest(),
                  'gitBlobSha': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest(),
                  'sizeBytes': len(raw)}
        field = 'sha256' if key == 'handbook' else 'gitBlobSha'
        require(record[field] == expected[key], 'RAW_SOURCE_IDENTITY_CHANGED:' + key)
        observed[key] = record
    return paths, observed


def check_output(root, output, sources):
    output = Path(output).absolute()
    require(all(not p.is_symlink() for p in [output, *output.parents]), 'OUTPUT_SYMLINK')
    output = output.resolve()
    root = root.resolve()
    require(output != root and root not in output.parents, 'OUTPUT_MUST_BE_OUTSIDE_CHECKOUT')
    require(not output.exists(), 'OUTPUT_ALREADY_EXISTS')
    for path in sources.values():
        path = Path(path).absolute()
        require(output != path and output not in path.parents, 'OUTPUT_OVERLAPS_SOURCE')
    return output


def run(root, output, sources):
    root = Path(root).resolve()
    # Reject output collisions before reading or executing any input.
    output = check_output(root, output, sources)
    manifest = compatibility.inspect_inputs(root)
    snapshot = json.loads(compatibility.local(root, 'content/bridges/handbook-v47/source-values.json').read_text())
    catalog = json.loads(compatibility.local(root, 'content/validation/ontology-catalog.json').read_text())
    expected = {'handbook': snapshot['source']['fileSha256'],
                'catalogDrafts': catalog['sourceFiles'][0]['blobSha'],
                'catalogWorksheet': catalog['sourceFiles'][1]['blobSha']}
    sources, before = verify_sources(sources, expected)
    with tempfile.TemporaryDirectory(prefix='securitylearning-raw-review-') as temporary:
        view = Path(temporary)
        for rec in manifest['baselineFiles']:
            dest = compatibility.local(view, rec['path']); dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(compatibility.verify_record(compatibility.local(root, rec['path']), rec))
        for rec in manifest['profiles']['current']:
            dest = compatibility.local(view, rec['path']); dest.parent.mkdir(parents=True, exist_ok=True)
            source = compatibility.local(root, compatibility.DIRECTORY / 'upstream/current' / rec['path'])
            dest.write_bytes(compatibility.verify_record(source, rec))
        command = [sys.executable, str(view / 'scripts/four_package_source_chain.py'), '--root', str(view),
                   '--handbook', str(sources['handbook']), '--catalog-drafts', str(sources['catalogDrafts']),
                   '--catalog-worksheet', str(sources['catalogWorksheet'])]
        proc = subprocess.run(command, capture_output=True, text=True, timeout=120,
                              env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
        require(proc.returncode == 0, 'RAW_CHAIN_CHECK_FAILED:' + proc.stdout[-500:] + proc.stderr[-500:])
        result = json.loads(proc.stdout)
        require(result['status'] == 'PASS' and result['rawSourceChecks'] == EXPECTED_RESULTS, 'RAW_CHECK_COVERAGE')
        require(result['canonicalWrites'] == 0 and result['semanticApprovals'] == 0
                and result['publishable'] is False and result['rightsStatus'] == 'UNKNOWN'
                and result['expertApproval'] == result['publicationDecision'] == 'HOLD', 'RAW_REVIEW_ESCALATION')
    compatibility.inspect_inputs(root)
    _, after = verify_sources(sources, expected)
    require(before == after, 'RAW_INPUT_CHANGED_DURING_RUN')
    receipt = {'status': 'PASS', 'scope': 'RAW_SOURCE_IDENTITY_IN_FIXED_COMBINED_VIEW_ONLY',
               'pr118FixedHead': manifest['basePr118Head'], 'pr116FixedHead': manifest['currentPr116Head'],
               'rawSourceChecks': result['rawSourceChecks'], 'inputDigests': before, 'inputsUnchangedAfter': True,
               'oldRecordsRewritten': 0, 'canonicalWrites': 0, 'semanticApprovals': 0, 'teachingExecutions': 0,
               'fullSchemaRegressions': 'NOT_RUN_BY_THIS_COMMAND', 'remoteCI': 'NOT_RUN_BY_THIS_COMMAND',
               'validationDecision': 'VALIDATION_HOLD', 'rightsStatus': 'UNKNOWN',
               'expertApproval': 'HOLD', 'publicationDecision': 'HOLD', 'publishable': False}
    # exist_ok=False also prevents a directory created since preflight being reused.
    output.mkdir(parents=True, exist_ok=False)
    (output / 'raw-result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    (output / 'receipt.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--handbook', type=Path, required=True)
    parser.add_argument('--catalog-drafts', type=Path, required=True)
    parser.add_argument('--catalog-worksheet', type=Path, required=True)
    args = parser.parse_args()
    try:
        result = run(args.root, args.output, {'handbook': args.handbook, 'catalogDrafts': args.catalog_drafts,
                                            'catalogWorksheet': args.catalog_worksheet}); code = 0
    except Exception as error:
        result = {'status': 'FAIL', 'error': str(error), 'publishable': False,
                  'remoteCI': 'NOT_RUN_BY_THIS_COMMAND', 'validationDecision': 'VALIDATION_HOLD'}; code = 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return code


if __name__ == '__main__':
    raise SystemExit(main())
