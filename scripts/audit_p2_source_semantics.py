#!/usr/bin/env python3
"""Read-only source-bound P2 editorial ID semantic-difference dossier.

Reports evidence, not semantic equivalence or canonical approval. Uses the
immutable PR145 checkout and PR155 validated P1/P2 boundary report.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys

from audit_p1p2_semantic_boundary import (
    PIN145, content_hash, evidence_row, get_pinned, require,
    safe_source, strict_json_bytes,
)

REPORT_STATUS = 'PASS_SCOPED_EVIDENCE_REVIEW_NOT_CANONICAL'
TEXT_FIELDS = ('labelKo', 'titleKo', 'text', 'question', 'description', 'prompt', 'explanation')


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def clean_text(value):
    if not isinstance(value, str):
        return None
    return ' '.join(value.split())


def text_fingerprint(entity):
    fields = {name: clean_text(entity.get(name)) for name in TEXT_FIELDS
              if isinstance(entity.get(name), str)}
    raw = json.dumps(fields, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()
    return {'sha256': sha(raw), 'fields': {k: v[:300] for k, v in fields.items()},
            'fieldNames': sorted(fields), 'present': bool(fields)}


def safe_doc(root: Path, rel: str, source_path: Path):
    """Resolve only explicit local file locators; never follow URLs or symlinks."""
    if not isinstance(rel, str) or not rel or '\\' in rel or ':' in rel or rel.startswith('/'):
        return None
    if any(p in ('', '.', '..') for p in rel.split('/')):
        return None
    path = source_path.parent / rel
    try:
        real = path.resolve(strict=True)
    except (OSError, RuntimeError):
        return None
    if not real.is_relative_to(root) or not real.is_file() or path.is_symlink():
        return None
    return real


def follow_pointer(document, pointer):
    """Read RFC6901 JSON pointer without guessing missing paths."""
    if not isinstance(pointer, str) or not pointer.startswith('/'):
        raise ValueError('LOCATOR_JSON_POINTER_NOT_ABSOLUTE')
    node = document
    for seg in pointer[1:].split('/'):
        if re.search(r'~(?![01])', seg):
            raise ValueError('LOCATOR_JSON_POINTER_BAD_ESCAPE')
        token = seg.replace('~1', '/').replace('~0', '~')
        if isinstance(node, list):
            if not token.isascii() or not token.isdigit() or str(int(token)) != token:
                raise ValueError('LOCATOR_JSON_ARRAY_INDEX_INVALID')
            index = int(token)
            if index >= len(node):
                raise ValueError('LOCATOR_JSON_INDEX_MISSING')
            node = node[index]
        elif isinstance(node, dict):
            if token not in node:
                raise ValueError('LOCATOR_JSON_KEY_MISSING')
            node = node[token]
        else:
            raise ValueError('LOCATOR_JSON_POINTER_NON_CONTAINER')
    return node


def resolve_locator(root, source_file, locator, cache):
    """Describe verifiable locator evidence; explicitly mark unresolved items."""
    if not isinstance(locator, dict):
        return {'status': 'NO_STRUCTURED_LOCATOR'}
    name = locator.get('file')
    if not name:
        return {'status': 'LOCATOR_FILE_NOT_DECLARED'}
    path = safe_doc(root, name, source_file)
    if path is None:
        return {'status': 'LOCATOR_FILE_NOT_RESOLVED', 'declaredFile': str(name)}
    rel = path.relative_to(root).as_posix()
    if rel not in cache:
        cache[rel] = path.read_bytes()
    raw = cache[rel]
    result = {'status': 'LOCATOR_FILE_HASH_VERIFIED', 'path': rel,
              'sha256': sha(raw), 'bytes': len(raw)}
    pointer = locator.get('jsonPointer')
    if pointer is not None:
        if not rel.endswith('.json'):
            return {**result, 'status': 'POINTER_DECLARED_FOR_NON_JSON'}
        try:
            document = strict_json_bytes(raw)
            node = follow_pointer(document, pointer)
        except (ValueError, UnicodeError) as exc:
            return {**result, 'status': 'LOCATOR_JSON_POINTER_UNRESOLVED',
                    'pointer': str(pointer), 'error': str(exc)}
        text = text_fingerprint(node if isinstance(node, dict) else {'text': node})
        return {**result, 'status': 'LOCATOR_JSON_POINTER_VERIFIED',
                'pointer': pointer, 'valueSha256': content_hash(node),
                'textFingerprint': text}
    if locator.get('fragment') is not None:
        return {**result, 'status': 'MARKDOWN_FRAGMENT_NOT_SEMANTICALLY_RESOLVED',
                'fragment': locator['fragment']}
    return result


def occurrence(root, row, uid, tracked, document_cache, locator_cache):
    """Recheck prior occurrence against immutable source, then describe it."""
    verified = evidence_row(root, row, uid, tracked, document_cache)
    rel = verified['path']
    entity_file = safe_source(root, rel, tracked)
    index = int(verified['pointer'].removeprefix('/entities/'))
    entity = document_cache[rel]['entities'][index]
    relations = document_cache[rel].get('relations', [])
    if not isinstance(relations, list):
        raise ValueError('RELATIONS_NOT_LIST:' + rel)
    structural = []
    for i, edge in enumerate(relations):
        if not isinstance(edge, dict):
            continue
        if edge.get('source') == uid or edge.get('target') == uid:
            structural.append({'pointer': f'/relations/{i}',
                               'role': 'source' if edge.get('source') == uid else 'target',
                               'predicate': edge.get('predicate'),
                               'otherId': edge.get('target') if edge.get('source') == uid else edge.get('source'),
                               'state': edge.get('state')})
    structural.sort(key=lambda x: (str(x['predicate']), x['role'],
                                   str(x['otherId']), x['pointer']))
    relation_set = sorted({(str(x['predicate']), str(x['role']),
                            str(x['otherId'])) for x in structural})
    return {**verified, 'text': text_fingerprint(entity),
            'sourceLocator': resolve_locator(root, entity_file, entity.get('locator'), locator_cache),
            'sourceAssetLocatorCheck': resolve_locator(root, entity_file, entity.get('sourceAssetLocator'), locator_cache),
            'relations': structural,
            'relationSignature': [list(x) for x in relation_set],
            'relationCount': len(structural)}


def classify(rows):
    if len(rows) < 2:
        raise ValueError('P2_REQUIRES_TWO_OCCURRENCES')
    def differs(key):
        return len({json.dumps(x.get(key), ensure_ascii=False, sort_keys=True) for x in rows}) > 1
    indicators = []
    if differs('text'):
        indicators.append('ORIGINAL_ENTITY_TEXT_FIELD_DIFFERENCE')
    if differs('relationSignature'):
        indicators.append('PRESERVED_RELATION_CONTEXT_DIFFERENCE')
    if differs('sourceEntityId'):
        indicators.append('SOURCE_ENTITY_REFERENCE_DIFFERENCE_OR_ABSENCE')
    if differs('sourceAssetId'):
        indicators.append('SOURCE_ASSET_REFERENCE_DIFFERENCE_OR_ABSENCE')
    if differs('sourceLocator') or differs('sourceAssetLocatorCheck'):
        indicators.append('SOURCE_LOCATOR_EVIDENCE_DIFFERENCE')
    unresolved = sum(x['sourceLocator']['status'] != 'LOCATOR_JSON_POINTER_VERIFIED' for x in rows)
    if unresolved:
        indicators.append('SOME_SOURCE_LOCATORS_NOT_TEXT_RESOLVED')
    return {'decision': 'P2_SOURCE_SEMANTIC_REVIEW_HOLD',
            'indicators': indicators or ['NO_DISTINGUISHING_EVIDENCE_WITHIN_SCOPED_FIELDS'],
            'locatorsNotTextResolved': unresolved,
            'semanticEquivalenceApproved': False,
            'confirmedDefect': False,
            'confirmedNonDefect': False,
            'nextAction': 'Review original statement, source lineage and relation context individually'}


def analyze(root, report, tracked):
    require(report['status'] == REPORT_STATUS and report['sourceHead'] == PIN145,
            'PR155_REPORT_STATUS_OR_HEAD_DRIFT')
    require(report['candidateCount'] == 50 and
            report['priorityCounts'] == {'P1': 38, 'P2': 12}, 'PR155_SCOPE_DRIFT')
    candidates = [x for x in report['candidates'] if x['priority'] == 'P2']
    require(len(candidates) == 12, 'P2_CANDIDATE_COUNT_DRIFT')
    cache, loccache, results, seen = {}, {}, [], set()
    for c in candidates:
        uid = c['candidateId']
        require(isinstance(uid, str) and uid.startswith('editorial:') and uid not in seen,
                'DUPLICATE_P2_ID')
        seen.add(uid)
        require(c['resolution'] == 'HOLD_NOT_CANONICAL' and
                c['analysis']['decision'] == 'P2_UNRESOLVED_SOURCE_DIFFERENCE_HOLD',
                'P2_PRIOR_DECISION_CHANGED')
        kinds = c['kinds']
        require(isinstance(kinds, list) and len(kinds) == 1, 'P2_KIND_SCOPE_CHANGED')
        origins = [occurrence(root, x, uid, tracked, cache, loccache)
                   for x in c['occurrences']]
        require(len(origins) == c['occurrenceCount'] and len(origins) >= 2 and
                {x['kind'] for x in origins} == set(kinds), 'P2_OCCURRENCE_DRIFT')
        result = classify(origins)
        results.append({'id': uid, 'kind': kinds[0], 'sourceOccurrences': origins,
                        'evidenceAssessment': result, 'status': 'HOLD_NOT_CANONICAL'})
    summary = Counter(flag for r in results for flag in r['evidenceAssessment']['indicators'])
    return {'status': 'PASS_SCOPED_P2_EVIDENCE_NOT_CANONICAL', 'sourceHead': PIN145,
            'p2Candidates': len(results), 'sourceDocumentsInspected': len(cache),
            'locatorFilesRead': len(loccache), 'indicators': dict(sorted(summary.items())),
            'confirmedDefects': 'NOT_DETERMINED', 'confirmedSemanticEquivalences': 0,
            'canonicalApproval': 'HOLD', 'rightsStatus': 'UNKNOWN',
            'publicationDecision': 'HOLD', 'publishable': False,
            'limitations': ['NO_SEMANTIC_EQUIVALENCE_INFERRED',
                            'LOCATOR_HASH_NOT_LICENSE_OR_OWNERSHIP',
                            'MISSING_SOURCE_LOCATOR_NOT_ASSUMED_PASS',
                            'ONLY_P2_TWELVE_CANDIDATES'],
            'candidates': results}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', type=Path, required=True)
    ap.add_argument('--report', type=Path, required=True)
    ap.add_argument('--out', type=Path)
    ap.add_argument('--check-only', action='store_true')
    args = ap.parse_args()
    try:
        root = args.root.resolve(strict=True)
        report_path = args.report.resolve(strict=True)
        tracked = get_pinned(root)
        raw = report_path.read_bytes()
        report = strict_json_bytes(raw)
        result = analyze(root, report, tracked)
        if args.check_only:
            print(json.dumps({'status': 'CHECK_ONLY_READY', 'P2': 12,
                              'documents': result['sourceDocumentsInspected']},
                             ensure_ascii=False))
            return 0
        require(args.out is not None, 'OUTPUT_REQUIRED')
        out = args.out.resolve()
        require(not out.exists() and not out.is_relative_to(root) and
                not out.is_relative_to(report_path.parent), 'UNSAFE_OUTPUT_LOCATION')
        out.mkdir(parents=True)
        result['sourceReportSha256'] = sha(raw)
        result['recordedAt'] = datetime.now(timezone.utc).isoformat()
        (out / 'p2-source-semantic-dossier.json').write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        lines = ['# P2 12건 원본·관계·출처 비교', '',
                 f"- 분석: {result['p2Candidates']}개 ID / {result['sourceDocumentsInspected']}개 엔티티 문서",
                 '- 실행 범위: 비권위 원본 증거 점검; 의미 동일성/확정 결함 미판정', '',
                 '## 확인이 필요한 차이 유형', '', '| 유형 | 건수 |', '|---|---:|']
        lines += [f'| {k} | {v} |' for k, v in result['indicators'].items()]
        lines += ['', '## 후보별 검토 필요 목록', '',
                  '| ID | 종류 | 발생횟수 | 차이/미확인 증거 |',
                  '|---|---|---:|---|']
        for r in result['candidates']:
            lines.append('| ' + ' | '.join([
                r['id'], r['kind'], str(len(r['sourceOccurrences'])),
                ', '.join(r['evidenceAssessment']['indicators'])]) + ' |')
        lines += ['', '> 모든 후보는 HOLD_NOT_CANONICAL. 권리·공식 매핑·운영 공개 미승인.', '']
        (out / 'p2-source-semantic-report.ko.md').write_text(
            '\n'.join(lines), encoding='utf-8')
        print(json.dumps({'status': result['status'], 'P2': 12,
                          'indicators': result['indicators'],
                          'output': str(out)}, ensure_ascii=False))
        return 0
    except Exception as exc:
        print(json.dumps({'status': 'HOLD',
                          'error': type(exc).__name__ + ': ' + str(exc)},
                         ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
