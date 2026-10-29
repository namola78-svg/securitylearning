#!/usr/bin/env python3
"""Create/verify a non-authoritative successor source manifest, without Codex.

Operates only on the isolated SecurityLearning PR137 Windows portability candidate.
Does NOT edit historical pins, grant approvals, create commits, push, or merge.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import tempfile

BASE_SHA = '7a9c325c69544631c9dff7440ec96dedcc3436cb'
BRANCH = 'fix/pr137-windows-portability-20261029-162453-007695'
OLD_MANIFEST = 'content/integrations/seven-package-companions-20261026/inputs.json'
NEW_VERIFIER = 'scripts/successor_source_contract_v2.py'
NEW_MANIFEST = 'ontology/successor-source-contract-v2/manifest.json'
MODIFIED = (
    'scripts/content_integrity.py',
    'scripts/editorial_input_stability.py',
    'scripts/editorial_review_handoff.py',
    'scripts/process_basics_review.py',
    'scripts/scheduling_basics_review.py',
    'scripts/security_annotation_review.py',
    'scripts/seven_package_companion_integration.py',
    'scripts/six_package_sql_integration.py',
)
MODIFIED_PINNED = {
    'scripts/content_integrity.py',
    'scripts/editorial_input_stability.py',
    'scripts/editorial_review_handoff.py',
    'scripts/process_basics_review.py',
    'scripts/security_annotation_review.py',
    'scripts/six_package_sql_integration.py',
}


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def blob(raw: bytes) -> str:
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def git(root: Path, *args: str) -> str:
    result = subprocess.run(['git', '-C', str(root), *args], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if result.returncode:
        raise RuntimeError(f'git {args[0]} failed: {result.stderr.strip()}')
    return result.stdout.strip()


def git_paths(root: Path, *args: str) -> set[str]:
    process = subprocess.run(['git', '-C', str(root), *args], capture_output=True)
    if process.returncode:
        raise RuntimeError(f'git {args[0]} failed: {process.stderr.decode("utf-8", errors="replace")}')
    return {p for p in process.stdout.decode('utf-8').split('\0') if p}


def ensure_path(path: str) -> str:
    if (not isinstance(path, str) or not path or '\\' in path or '\x00' in path
            or ':' in path or path.startswith('/') or path.startswith('//')):
        raise ValueError(f'unsafe/non-portable path: {path!r}')
    pieces = PurePosixPath(path).parts
    if any(p in ('..', '.') for p in path.split('/')) or '/'.join(pieces) != path:
        raise ValueError(f'non-canonical path: {path!r}')
    return path


def read_file(root: Path, rel: str) -> bytes:
    ensure_path(rel)
    path = root.joinpath(*rel.split('/'))
    if path.is_symlink():
        raise ValueError(f'symlink forbidden: {rel}')
    resolved = path.resolve(strict=True)
    resolved.relative_to(root.resolve(strict=True))
    if not resolved.is_file():
        raise ValueError(f'not a regular file: {rel}')
    return resolved.read_bytes()


def check_roots(run: Path, candidate: Path) -> Path:
    run = run.resolve(strict=True)
    original = (run / 'pr-137').resolve(strict=True)
    candidate = candidate.resolve(strict=True)
    if original == candidate or run not in candidate.parents or run not in original.parents:
        raise ValueError('worktrees must be distinct and inside designated run directory')
    for root in (original, candidate):
        if Path(git(root, 'rev-parse', '--show-toplevel')).resolve() != root:
            raise ValueError(f'unexpected git root: {root}')
    if git(original, 'rev-parse', 'HEAD') != BASE_SHA:
        raise ValueError('historical original HEAD changed')
    if git(original, 'status', '--porcelain', '--untracked-files=no'):
        raise ValueError('immutable original has tracked changes')
    if git(candidate, 'branch', '--show-current') != BRANCH:
        raise ValueError('candidate branch mismatch')
    ancestor = subprocess.run(['git', '-C', str(candidate),
        'merge-base', '--is-ancestor', BASE_SHA, 'HEAD'],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if ancestor.returncode != 0:
        raise ValueError('candidate HEAD is not descended from immutable original')
    return original

def check_historical(original: Path, candidate: Path) -> tuple[dict[str, dict], str]:
    source = read_file(original, OLD_MANIFEST)
    if read_file(candidate, OLD_MANIFEST) != source:
        raise ValueError('historical manifest bytes modified in candidate')
    obj = json.loads(source.decode('utf-8'))
    pins = obj.get('files')
    if not isinstance(pins, list) or len(pins) != 1179:
        raise ValueError('historical manifest does not have exactly 1179 files')
    bypath: dict[str, dict] = {}
    for record in pins:
        rel = ensure_path(record['path'])
        if rel in bypath:
            raise ValueError(f'duplicate historical path: {rel}')
        raw = read_file(original, rel)
        if sha(raw) != record['sha256'] or blob(raw) != record['gitBlobSha']:
            raise ValueError(f'historical source pin does not match: {rel}')
        bypath[rel] = record
    if set(MODIFIED_PINNED) != set(MODIFIED) & bypath.keys():
        raise ValueError('changed-pin classification differs from expected contract')
    for rel, p in bypath.items():
        if rel not in MODIFIED:
            now = read_file(candidate, rel)
            if sha(now) != p['sha256'] or blob(now) != p['gitBlobSha']:
                raise ValueError(f'unchanged historical source drifted: {rel}')
    return bypath, sha(source)


def changed_paths(candidate: Path, manifest_must_exist: bool) -> None:
    # Compare against pinned original, not current HEAD, so the contract remains
    # valid after the successor changes are committed.
    tracked = git_paths(candidate, 'diff', '--name-only', '-z', BASE_SHA, '--')
    untracked = git_paths(candidate, 'ls-files', '--others', '--exclude-standard', '-z')
    allowed = set(MODIFIED) | {NEW_VERIFIER}
    if manifest_must_exist:
        allowed.add(NEW_MANIFEST)
    actual = tracked | untracked
    if actual != allowed:
        raise ValueError(f'successor file set differs: missing={sorted(allowed-actual)} unexpected={sorted(actual-allowed)}')
    if tracked & untracked:
        raise ValueError('file is both tracked and untracked')

def make_manifest(original: Path, candidate: Path, pinned: dict, oldsha: str) -> dict:
    changes = []
    for rel in MODIFIED:
        old = read_file(original, rel)
        new = read_file(candidate, rel)
        if old == new:
            raise ValueError(f'expected changed source is unchanged: {rel}')
        p = pinned.get(rel)
        if p and (sha(old) != p['sha256'] or blob(old) != p['gitBlobSha']):
            raise ValueError(f'historical pin changed for: {rel}')
        changes.append({
            'path': rel, 'historicallyPinned': p is not None,
            'historicalSha256': sha(old), 'historicalGitBlobSha': blob(old),
            'candidateSha256': sha(new), 'candidateGitBlobSha': blob(new),
        })
    return {
        'format': 'securitylearning.windows-portability-successor-source-contract',
        'version': 2,
        'baselineHead': BASE_SHA,
        'candidateBranch': BRANCH,
        'historical': {
            'manifestPath': OLD_MANIFEST,
            'manifestSha256': oldsha,
            'pinCount': 1179,
            'historicalPinVerdict': 'MATCHED_ON_IMMUTABLE_ORIGINAL_ONLY',
            'supersedesHistoricalPins': False,
        },
        'sourceChanges': changes,
        'verifier': {'path': NEW_VERIFIER, 'sha256': sha(read_file(candidate, NEW_VERIFIER))},
        'execution': {'remoteCI': 'NOT_ASSESSED', 'productTests': 'NOT_RUN',
                      'canonicalWrites': 0, 'learnerEvidenceWrites': 0},
        'authority': {'semanticApproval': 'HOLD', 'officialMappingApproval': 'HOLD',
                      'rightsStatus': 'UNKNOWN', 'publicationDecision': 'HOLD',
                      'publishable': False},
        'limitations': [
            'Local byte provenance, not an independent signature or a production authority.',
            'Modified inherited source files do not pass the old 1179-file pin contract.',
            'The candidate source requires independent semantic and regression validation.',
            'No permission to change Canonical Authority, Evidence, or operating databases.',
        ],
    }


def verify_manifest(m: dict, regenerated: dict) -> None:
    if m != regenerated:
        raise ValueError('successor manifest differs from actual source, or authority metadata was altered')
    if m['authority'] != {
        'semanticApproval': 'HOLD', 'officialMappingApproval': 'HOLD',
        'rightsStatus': 'UNKNOWN', 'publicationDecision': 'HOLD', 'publishable': False,
    }:
        raise ValueError('authority escalation')
    rows = m['sourceChanges']
    names = [x['path'] for x in rows]
    if len(set(names)) != len(names) or set(names) != set(MODIFIED):
        raise ValueError('missing, duplicate, or extra changed file')


def selftest() -> int:
    m = {
        'authority': {'semanticApproval': 'HOLD', 'officialMappingApproval': 'HOLD',
                      'rightsStatus': 'UNKNOWN', 'publicationDecision': 'HOLD', 'publishable': False},
        'sourceChanges': [{'path': p} for p in MODIFIED],
    }
    verify_manifest(m, m)
    cases = [
        lambda x: x.update(authority={**x['authority'], 'publicationDecision': 'APPROVED'}),
        lambda x: x['sourceChanges'].pop(),
        lambda x: x['sourceChanges'].append({'path': MODIFIED[0]}),
        lambda x: x['sourceChanges'][0].update(path='scripts/../bad.py'),
        lambda x: x['sourceChanges'][0].update(path='scripts\\bad.py'),
        lambda x: x['sourceChanges'].append({'path': 'content/forged.json'}),
    ]
    for idx, change in enumerate(cases):
        fixture = json.loads(json.dumps(m))
        change(fixture)
        try:
            verify_manifest(fixture, m)
        except ValueError:
            pass
        else:
            raise AssertionError(f'negative test {idx + 1} incorrectly passed')
    for bad in ('../x', 'C:/x', '/root/x', 'a\\b', 'a/../b', 'a//b', 'a/./b'):
        try:
            ensure_path(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f'unsafe path accepted: {bad}')
    return len(cases) + 7


def do_bootstrap(run: Path, candidate: Path) -> None:
    original = check_roots(run, candidate)
    target = candidate / NEW_VERIFIER
    dest = candidate / NEW_MANIFEST
    if target.exists() or dest.exists():
        raise ValueError('new contract files already exist; use verify, do not overwrite')
    # Before adding new files, only eight tracked modifications should be present.
    if git_paths(candidate, 'diff', '--name-only', '-z', 'HEAD') != set(MODIFIED):
        raise ValueError('unexpected tracked candidate changes')
    if git_paths(candidate, 'ls-files', '--others', '--exclude-standard', '-z'):
        raise ValueError('unexpected untracked files in candidate; refusing bootstrap')
    pinned, oldsha = check_historical(original, candidate)
    testcount = selftest()
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(Path(__file__).resolve(), target)
    m = make_manifest(original, candidate, pinned, oldsha)
    dest.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(m, ensure_ascii=False, indent=2, sort_keys=True) + '\n'
    dest.write_text(text, encoding='utf-8', newline='\n')
    do_verify(run, candidate)
    print(f'CREATED: {target}\nCREATED: {dest}')
    print(f'NEGATIVE_TESTS: {testcount} PASS')


def do_verify(run: Path, candidate: Path) -> None:
    original = check_roots(run, candidate)
    changed_paths(candidate, manifest_must_exist=True)
    pinned, oldsha = check_historical(original, candidate)
    expected = make_manifest(original, candidate, pinned, oldsha)
    actual = json.loads(read_file(candidate, NEW_MANIFEST).decode('utf-8'))
    verify_manifest(actual, expected)
    tests = selftest()
    print('PASS_SCOPED_MANIFEST_INTEGRITY_NOT_CANONICAL')
    print(f'Original 1179 pins: matched | Candidate changed files: {len(MODIFIED)} | Negative tests: {tests} PASS')
    print('No historical pin update, commit, push, merge, or publication approval.')


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action', choices=('bootstrap','verify','selftest'))
    ap.add_argument('--run-dir', type=Path)
    ap.add_argument('--candidate', type=Path)
    args = ap.parse_args()
    if args.action == 'selftest':
        print('PASS_NEGATIVE_TESTS:', selftest())
        return 0
    if not args.run_dir or not args.candidate:
        ap.error('--run-dir and --candidate are required')
    if args.action == 'bootstrap':
        do_bootstrap(args.run_dir, args.candidate)
    else:
        do_verify(args.run_dir, args.candidate)
    return 0

if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, FileNotFoundError, RuntimeError, AssertionError, KeyError, OSError) as exc:
        print(f'FAIL_CLOSED: {type(exc).__name__}: {exc}', file=sys.stderr)
        raise SystemExit(2)
