"""Dependency-free, read-only pinned-input preflight for private RDF Drafts.

This checks exact bytes and Git index modes before any pySHACL dependency is
installed. It cannot establish RDF/SHACL conformity or publication authority.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PROFILE = Path('ontology/editorial-rdf-v1')
BASE_MANIFEST_SHA256 = '5b188042468a79b070f8bf5c5713dc8564db3c514bc9f0306fc349cd7cf43334'
SUPPLEMENT_MANIFEST_SHA256 = '51d09c80a27604f8f3c32399f0a3b54d0e93a467bb699be13594fbdbb4068848'
SOURCE_HEAD = '7d5f522302b7dd0f3a9e172cd0cc76d70c11f373'


def require(ok: bool, reason: str) -> None:
    if not ok:
        raise ValueError(reason)


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def git_blob(raw: bytes) -> str:
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def strict(raw: bytes):
    def pairs(rows):
        d = {}
        for key, val in rows:
            require(key not in d, 'DUPLICATE_JSON_KEY')
            d[key] = val
        return d
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda val: (_ for _ in ()).throw(ValueError('INVALID_JSON_NUMBER')))


def resolve_file(root: Path, relative: str) -> Path:
    require(isinstance(relative, str) and relative and '\\' not in relative, 'INVALID_SOURCE_PATH')
    path = Path(relative)
    require(not path.is_absolute() and not any(x in ('', '.', '..') for x in path.parts),
            'INVALID_SOURCE_PATH')
    resolved = (root / path).resolve()
    require(resolved.is_relative_to(root), 'OUTSIDE_REPOSITORY')
    require(resolved.is_file(), 'MISSING_PINNED_FILE:' + relative)
    return resolved


def index_modes(root: Path) -> dict[str, str]:
    # No user credentials or network, and no mutation of the Git index.
    try:
        result = subprocess.run(['git', '-C', str(root), 'ls-files', '-s', '-z'],
                                capture_output=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        raise ValueError('FULL_GIT_CHECKOUT_REQUIRED') from exc
    modes = {}
    for record in result.stdout.split(b'\0'):
        if not record:
            continue
        metadata, filename = record.split(b'\t', 1)
        mode, _, stage = metadata.decode('ascii').split(' ')
        require(stage == '0', 'UNMERGED_GIT_INDEX')
        name = filename.decode('utf-8')
        require(name not in modes, 'DUPLICATE_GIT_INDEX_PATH')
        modes[name] = mode
    return modes


def audit(root: Path, *, base_pin: str = BASE_MANIFEST_SHA256,
          supplement_pin: str = SUPPLEMENT_MANIFEST_SHA256):
    root = root.resolve()
    modes = index_modes(root)
    reports = []
    seen = {}
    for manifest_name, expected_manifest_sha in (('inputs.json', base_pin),
                                                  ('supplemental-inputs.json', supplement_pin)):
        # Use repository-relative POSIX paths on every host, including Windows.
        # The source path validator intentionally rejects backslashes in inputs.
        relative = (PROFILE / manifest_name).as_posix()
        raw = resolve_file(root, relative).read_bytes()
        require(sha256(raw) == expected_manifest_sha, 'MANIFEST_SHA256_DRIFT:' + manifest_name)
        manifest = strict(raw)
        require(manifest['sourceHead'] == SOURCE_HEAD, 'SOURCE_HEAD_DRIFT:' + manifest_name)
        require(isinstance(manifest['files'], list), 'INVALID_MANIFEST_FILES')
        for entry in manifest['files']:
            require(isinstance(entry, dict), 'INVALID_MANIFEST_ROW')
            relative_path = entry['path']
            require(relative_path not in seen or seen[relative_path] ==
                    (entry['sha256'], entry['gitBlobSha'], entry['mode']),
                    'CONFLICTING_PINNED_SOURCE:' + relative_path)
            seen[relative_path] = (entry['sha256'], entry['gitBlobSha'], entry['mode'])
            source = resolve_file(root, relative_path).read_bytes()
            require(sha256(source) == entry['sha256'], 'PINNED_SHA256_DRIFT:' + relative_path)
            require(git_blob(source) == entry['gitBlobSha'], 'PINNED_GIT_BLOB_DRIFT:' + relative_path)
            require(modes.get(relative_path) == entry['mode'], 'PINNED_GIT_MODE_DRIFT:' + relative_path)
            reports.append({'manifest': manifest_name, 'path': relative_path, 'status': 'PASS'})
    return {'status': 'PASS_SCOPED', 'scope': 'PINNED_BYTES_AND_GIT_INDEX_MODE_ONLY',
            'baseSources': sum(r['manifest'] == 'inputs.json' for r in reports),
            'supplementalSources': sum(r['manifest'] == 'supplemental-inputs.json' for r in reports),
            'totalSourceRows': len(reports), 'uniqueFiles': len(seen),
            'rdflib': 'NOT_RUN', 'pyshacl': 'NOT_RUN', 'publicationDecision': 'HOLD',
            'canonicalWrites': 0, 'learnerEvidenceWrites': 0}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    args = parser.parse_args(argv)
    try:
        result = audit(args.root)
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        return 0
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError, UnicodeError) as err:
        print(json.dumps({'status': 'FAIL', 'reason': str(err), 'rdflib': 'NOT_RUN',
                          'pyshacl': 'NOT_RUN', 'publicationDecision': 'HOLD'}, ensure_ascii=False),
              file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
