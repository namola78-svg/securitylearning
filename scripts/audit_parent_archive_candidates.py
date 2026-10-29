#!/usr/bin/env python3
"""Bounded read-only HTML/JSON/ZIP digest discovery for seven parent Bundle hashes.

A SHA match is a candidate, NOT proof of historic Library revision authenticity.
No source, ID, rights, authority or publication mutation.
"""
from __future__ import annotations
import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from html.parser import HTMLParser
import json
import os
from pathlib import Path, PurePosixPath
import stat
import sys
import zipfile

from audit_historical_parent_bundle_hashes import PARENTS, PIN145

EXTENSIONS = {'.html', '.htm', '.json', '.zip'}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def strict_json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, 'DUPLICATE_JSON_KEY:' + key)
            result[key] = value
        return result
    return json.loads(raw.decode('utf-8'), object_pairs_hook=unique,
                      parse_constant=lambda s: (_ for _ in ()).throw(
                          ValueError('INVALID_JSON_CONSTANT:' + s)))


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(',', ':'), allow_nan=False).encode('utf-8')


class ScriptExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.active = False
        self.chunks = []
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        if tag == 'script' and dict(attrs).get('id') == 'editorial-learning-bundle':
            require(not self.active, 'NESTED_BUNDLE_SCRIPT')
            self.active = True
            self.chunks = []

    def handle_data(self, value):
        if self.active:
            self.chunks.append(value)

    def handle_endtag(self, tag):
        if tag == 'script' and self.active:
            self.scripts.append(''.join(self.chunks))
            self.active = False


def calculate(raw, extension):
    result = {'RAW_FILE_SHA256': sha256(raw).hexdigest()}
    try:
        if extension in ('.html', '.htm'):
            parser = ScriptExtractor()
            parser.feed(raw.decode('utf-8'))
            parser.close()
            if len(parser.scripts) == 1:
                embedded = parser.scripts[0].encode('utf-8')
                result['EMBEDDED_SCRIPT_SHA256'] = sha256(embedded).hexdigest()
                result['EMBEDDED_CANONICAL_JSON_SHA256'] = sha256(
                    canonical(strict_json(embedded))).hexdigest()
        elif extension == '.json':
            result['CANONICAL_JSON_SHA256'] = sha256(
                canonical(strict_json(raw))).hexdigest()
    except (ValueError, UnicodeError, TypeError, json.JSONDecodeError):
        pass  # Raw bytes remain hashable even without parsable JSON.
    return result


def validate_inventory(obj):
    require(obj.get('status') == 'PASS_SCOPED_PARENT_INVENTORY_EXTERNAL_BYTES_HOLD'
            and obj.get('sourceHead') == PIN145
            and obj.get('declaredParentGroups') == 7
            and obj.get('addedExpansionOccurrences') == 179
            and obj.get('historicalParentGroupsVerified') == 0,
            'PR163_INVENTORY_NOT_PINNED')
    groups = obj.get('groups')
    require(isinstance(groups, list) and len(groups) == 7, 'SEVEN_GROUPS_REQUIRED')
    found = {}
    for group in groups:
        key = group.get('declaredParentBundleSha256')
        require(isinstance(key, str) and key not in found
                and group.get('historicalParentBytesVerified') is False
                and group.get('decision') in (
                    'HISTORICAL_PARENT_BYTES_NOT_VERIFIED',
                    'DIGEST_MATCH_CANDIDATE_LINEAGE_UNPROVEN'),
                'PARENT_GROUP_UNEXPECTED')
        found[key] = group.get('addedEntityOccurrences')
    require(found == PARENTS, 'PARENT_DISTRIBUTION_DRIFT')
    return found


def archive_entries(path, maximum_member, maximum_total, maximum_entries):
    with zipfile.ZipFile(path, 'r') as z:
        infos = z.infolist()
        require(len(infos) <= maximum_entries, 'ZIP_COUNT_EXCEEDED')
        require(sum(i.file_size for i in infos) <= maximum_total,
                'ZIP_TOTAL_SIZE_EXCEEDED')
        for item in infos:
            name = item.filename
            parts = name.split('/')
            require(not name.startswith(('/', '\\')) and '\\' not in name
                    and ':' not in name and
                    all(part not in ('.', '..', '') for part in parts if part != parts[-1])
                    and '..' not in parts and
                    not (item.flag_bits & 1) and
                    not stat.S_ISLNK(item.external_attr >> 16),
                    'UNSAFE_ZIP_MEMBER')
            extension = PurePosixPath(name).suffix.lower()
            if item.is_dir() or extension not in ('.html', '.htm', '.json'):
                continue
            require(item.file_size <= maximum_member, 'ZIP_MEMBER_TOO_LARGE')
            with z.open(item) as stream:
                data = stream.read(maximum_member + 1)
            require(len(data) <= maximum_member and len(data) == item.file_size,
                    'ZIP_MEMBER_LENGTH_INVALID')
            yield path.as_posix() + '!/' + name, extension, data


def scan_roots(roots, max_files=3000, max_file_bytes=64*1024*1024,
               max_member_bytes=32*1024*1024,
               max_zip_total=128*1024*1024, max_zip_entries=3000,
               skipped_oversized=None):
    visited = 0
    for original_root in roots:
        root = Path(original_root).expanduser()
        require(not root.is_symlink(), 'SYMLINK_ROOT_REJECTED')
        root = root.resolve(strict=True)
        require(root.is_file() or root.is_dir(), 'INVALID_SCAN_ROOT')
        entries = []
        if root.is_file():
            entries.append(root)
        else:
            for base, dirs, files in os.walk(root, followlinks=False):
                dirs[:] = sorted(x for x in dirs if not (Path(base)/x).is_symlink())
                for name in sorted(files):
                    p = Path(base)/name
                    if p.suffix.lower() in EXTENSIONS and not p.is_symlink():
                        entries.append(p)
                        require(visited + len(entries) <= max_files,
                                'MAX_FILES_EXCEEDED')
        for p in entries:
            if p.suffix.lower() not in EXTENSIONS:
                continue
            visited += 1
            require(visited <= max_files and not p.is_symlink(),
                    'MAX_FILES_OR_SYMLINK')
            size_bytes = p.stat().st_size
            if size_bytes > max_file_bytes:
                detail = {
                    'path': str(p), 'sizeBytes': size_bytes,
                    'limitBytes': max_file_bytes,
                    'reason': 'SOURCE_FILE_TOO_LARGE',
                }
                if skipped_oversized is not None:
                    skipped_oversized.append(detail)
                    continue
                raise ValueError(
                    'SOURCE_FILE_TOO_LARGE: path={path}; '
                    'size_bytes={sizeBytes}; limit_bytes={limitBytes}'.format(**detail))
            if p.suffix.lower() == '.zip':
                yield from archive_entries(
                    p, max_member_bytes, max_zip_total, max_zip_entries)
            else:
                yield str(p), p.suffix.lower(), p.read_bytes()


def audit(inventory, roots, max_files=3000, report_oversize=False,
          max_file_bytes=64*1024*1024):
    declared = validate_inventory(inventory)
    require(roots, 'EXPLICIT_ROOTS_REQUIRED')
    matches, digest_methods, seen = [], Counter(), set()
    skipped = []
    files = 0
    for location, extension, content in scan_roots(
            roots, max_files=max_files, max_file_bytes=max_file_bytes,
            skipped_oversized=skipped if report_oversize else None):
        files += 1
        for method, digest in calculate(content, extension).items():
            digest_methods[method] += 1
            key = (location, method, digest)
            if digest in declared and key not in seen:
                seen.add(key)
                matches.append({
                    'location': location, 'method': method,
                    'matchedDigest': digest,
                    'expansionOccurrences': declared[digest],
                    'contentSizeBytes': len(content),
                    'classification': 'DIGEST_MATCH_CANDIDATE_LINEAGE_UNVERIFIED',
                    'historicalVersionIdVerified': False,
                })
    return {
        'status': (
            'PASS_SCOPED_ARCHIVE_SEARCH_PARTIAL_EXTERNAL_BYTES_HOLD'
            if skipped else 'PASS_SCOPED_ARCHIVE_SEARCH_HISTORICAL_VERSION_HOLD'),
        'sourceHead': PIN145, 'declaredParentHashGroups': 7,
        'expansionOccurrences': 179,
        'searchedRoots': [str(x) for x in roots],
        'sourceFilesRead': files, 'digestCalculations': dict(digest_methods),
        'inputCoverageComplete': not skipped,
        'skippedOversizedFiles': skipped,
        'skippedOversizedCount': len(skipped),
        'matchingDigestCandidates': matches,
        'candidateMatchCount': len(matches),
        'historicalParentGroupsVerified': 0,
        'rightsStatus': 'UNKNOWN', 'canonicalApproval': 'HOLD',
        'publicationDecision': 'HOLD', 'publishable': False,
        'limits': [
            'Search does not cover paths outside the supplied roots.',
            'A file-level digest match is not authenticated historical version provenance.',
            'Revision metadata and in-document hash strings are not historical source bytes.',
            'Unreadable, unsafe or over-limit files make the scan HOLD, not a clean no-match.',
        ],
    }


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--inventory', type=Path, required=True)
    parser.add_argument('--root', type=Path, action='append', default=[])
    parser.add_argument('--out', type=Path)
    parser.add_argument('--check-only', action='store_true')
    parser.add_argument('--max-files', type=int, default=3000)
    parser.add_argument('--report-oversize', action='store_true')
    args = parser.parse_args(argv)
    try:
        report_path = args.inventory.resolve(strict=True)
        raw = report_path.read_bytes()
        inventory = strict_json(raw)
        validate_inventory(inventory)
        require(args.root and len(args.root) <= 15 and
                len(set(map(str, args.root))) == len(args.root)
                and 0 < args.max_files <= 100000, 'ROOTS_OR_BOUNDS_INVALID')
        require(not any(p.is_symlink() for p in args.root),
                'SYMLINK_ROOT_REJECTED')
        roots = [p.resolve(strict=True) for p in args.root]
        if args.check_only:
            print(json.dumps({
                'status': 'CHECK_ONLY_READY', 'parentGroups': 7,
                'expansionOccurrences': 179, 'rootCount': len(roots),
            }, ensure_ascii=False))
            return 0
        require(args.out is not None, 'OUTPUT_REQUIRED')
        out = args.out.resolve()
        require(not out.exists() and not out.is_relative_to(report_path.parent)
                and not any(out.is_relative_to(p) or p.is_relative_to(out)
                            for p in roots), 'UNSAFE_OR_EXISTING_OUTPUT')
        result = audit(inventory, roots, max_files=args.max_files,
                       report_oversize=args.report_oversize)
        out.mkdir(parents=True)
        result['inventorySha256'] = sha256(raw).hexdigest()
        result['recordedAtUtc'] = datetime.now(timezone.utc).isoformat()
        (out/'parent-archive-candidates.json').write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + '\n',
            encoding='utf-8')
        print(json.dumps({
            'status': result['status'],
            'filesRead': result['sourceFilesRead'],
            'skippedOversizedCount': result['skippedOversizedCount'],
            'inputCoverageComplete': result['inputCoverageComplete'],
            'candidates': result['candidateMatchCount'],
            'historicalParentGroupsVerified': 0,
            'output': str(out),
        }, ensure_ascii=False))
        return 0
    except Exception as exc:
        print(json.dumps({'status': 'HOLD', 'error': str(exc)},
                         ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
