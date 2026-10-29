#!/usr/bin/env python3
"""Strict read-only P1/P2 Editorial ID source and kind-boundary review.

Alias candidates are not semantic equivalence, and no rights, source or
Canonical Authority approvals are inferred by this tool.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

PIN145 = '5818411334ca541498dbd9f950df77df3c65cad7'
CONTRACT = 'ontology/editorial-rdf-c02-v1/contract.json'
KIND_PAIRS = {
    ('ContentBlock', 'block'): ('block', 'Block'),
    ('Question', 'question'): ('question', 'Question'),
    ('Flashcard', 'flashcard'): ('flashcard', 'Flashcard'),
    ('LearningObjective', 'objective'): ('objective', 'Objective'),
    ('PracticalExercise', 'practice'): ('practice', 'Practice'),
}
EXPECTED_PAIR_COUNTS = {
    ('ContentBlock', 'block'): 14,
    ('Question', 'question'): 11,
    ('Flashcard', 'flashcard'): 7,
    ('LearningObjective', 'objective'): 4,
    ('PracticalExercise', 'practice'): 2,
}


def require(condition, why):
    if not condition:
        raise ValueError(why)


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def strict_json_bytes(raw):
    def unique(pairs):
        result = {}
        for k, v in pairs:
            require(k not in result, 'DUPLICATE_JSON_KEY:' + k)
            result[k] = v
        return result
    return json.loads(
        raw.decode('utf-8-sig'),
        object_pairs_hook=unique,
        parse_constant=lambda x: (_ for _ in ()).throw(
            ValueError('NON_FINITE_JSON:' + x)),
    )


def content_hash(entity):
    return sha256(json.dumps(
        entity, sort_keys=True, ensure_ascii=False,
        separators=(',', ':')).encode('utf-8'))


def get_pinned(root):
    got = subprocess.check_output(
        ['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip()
    require(got == PIN145, 'INPUT_HEAD_MOVED:' + got)
    dirty = subprocess.check_output(
        ['git', '-C', str(root), 'status', '--porcelain',
         '--untracked-files=no'], text=True).strip()
    require(not dirty, 'TRACKED_SOURCE_DIRTY')
    raw = subprocess.check_output(
        ['git', '-C', str(root), 'ls-files', '-z', '--', 'content'])
    return {x.decode('utf-8') for x in raw.split(b'\0') if x}


def safe_source(root, rel, tracked):
    require(isinstance(rel, str) and rel.startswith('content/')
            and rel.endswith('.json') and '\\' not in rel
            and '..' not in rel.split('/') and not Path(rel).is_absolute(),
            'UNSAFE_SOURCE_PATH')
    require(rel in tracked, 'UNTRACKED_SOURCE_PATH:' + rel)
    path = root / rel
    real = path.resolve(strict=True)
    require(real.is_relative_to(root) and real.is_file() and
            not path.is_symlink(), 'SOURCE_OUTSIDE_CHECKOUT')
    return real


def evidence_row(root, occurrence, uid, tracked, cache):
    rel, ptr = occurrence['path'], occurrence['pointer']
    file = safe_source(root, rel, tracked)
    require(isinstance(ptr, str) and ptr.startswith('/entities/') and
            ptr[len('/entities/'):].isdigit() and
            ptr[len('/entities/'):] == str(int(ptr[len('/entities/'):])),
            'UNSAFE_SOURCE_POINTER')
    if rel not in cache:
        cache[rel] = strict_json_bytes(file.read_bytes())
    document = cache[rel]
    index = int(ptr[len('/entities/'):])
    require(isinstance(document, dict) and
            isinstance(document.get('entities'), list) and
            index < len(document['entities']), 'ENTITY_SOURCE_POINTER_INVALID')
    entity = document['entities'][index]
    require(isinstance(entity, dict) and entity.get('id') == uid and
            entity.get('kind') == occurrence['kind'], 'SOURCE_ENTITY_CHANGED')
    require(content_hash(entity) == occurrence['payloadSha256'],
            'SOURCE_PAYLOAD_CHANGED')
    for field in ('sourceAssetId', 'sourceEntityId', 'locator',
                  'sourceAssetLocator'):
        require(entity.get(field) == occurrence.get(field),
                'SOURCE_PROVENANCE_CHANGED:' + field)
    return {
        'path': rel, 'pointer': ptr, 'kind': entity['kind'],
        'payloadSha256': occurrence['payloadSha256'],
        'sourceAssetId': entity.get('sourceAssetId'),
        'sourceEntityId': entity.get('sourceEntityId'),
        'locator': entity.get('locator'),
        'sourceAssetLocator': entity.get('sourceAssetLocator'),
        'labelPreview': str(entity.get('labelKo') or
                            entity.get('titleKo') or '')[:120],
    }


def same_nonempty(values):
    return bool(values) and all(
        value is not None and value != '' for value in values
    ) and len(set(values)) == 1


def classify_p2(rows):
    if all(r['payloadSha256'] == rows[0]['payloadSha256']
           for r in rows):
        return 'P2_EXACT_PAYLOAD_REUSE_CANDIDATE'
    if same_nonempty([r['sourceEntityId'] for r in rows]):
        return 'P2_SHARED_SOURCE_ENTITY_REFERENCE_REVIEW'
    if (same_nonempty([r['sourceAssetId'] for r in rows]) and
            same_nonempty([
                json.dumps(r['sourceAssetLocator'], sort_keys=True,
                           ensure_ascii=False)
                if r['sourceAssetLocator'] is not None else None
                for r in rows
            ])):
        return 'P2_SHARED_ASSET_AND_LOCATOR_REVIEW'
    return 'P2_UNRESOLVED_SOURCE_DIFFERENCE_HOLD'


def classify_p1(rows, contract_classes):
    pair = tuple(sorted({r['kind'] for r in rows}))
    mappings = {tuple(sorted(k)): v for k, v in KIND_PAIRS.items()}
    require(pair in mappings, 'UNRECOGNIZED_KIND_PAIR:' + repr(pair))
    normalized, rdf_class = mappings[pair]
    require(contract_classes.get(normalized) == rdf_class,
            'ONTOLOGY_CONTRACT_CLASS_CHANGED')
    return {
        'decision': 'P1_KIND_ALIAS_HYPOTHESIS_NOT_SEMANTIC_APPROVAL',
        'authoringKind': normalized, 'rdfClass': rdf_class,
        'contractClassVerified': True,
        'sourceEntityReferenceSame': same_nonempty(
            [r['sourceEntityId'] for r in rows]),
        'sourceAssetIdSame': same_nonempty(
            [r['sourceAssetId'] for r in rows]),
        'sourceAssetLocatorSame': same_nonempty([
            json.dumps(r['sourceAssetLocator'], sort_keys=True,
                       ensure_ascii=False)
            if r['sourceAssetLocator'] is not None else None
            for r in rows
        ]),
        'sourceIdentityProven': False,
        'requiredNextEvidence': 'SOURCE_LINEAGE_AND_ROLE_COMPATIBILITY',
    }


def audit(root, dossier, contract, tracked):
    summary, rows = dossier['summary'], dossier['candidates']
    require(
        summary['status'] == 'PASS_SCOPED_EVIDENCE_NOT_CANONICAL'
        and summary['sourceHead'] == PIN145
        and summary['candidateIdsReviewed'] == 50
        and summary['countsByPriority'] == {'P1': 38, 'P2': 12}
        and summary['confirmedDefects'] == 'NOT_DETERMINED',
        'DOSSIER_SCOPE_NOT_VERIFIED')
    for kind, cls in (
        ('block', 'Block'), ('objective', 'Objective'),
        ('practice', 'Practice'), ('question', 'Question'),
        ('flashcard', 'Flashcard')
    ):
        require(contract['classes'].get(kind) == cls,
                'ONTOLOGY_SCOPE_NOT_VERIFIED')
    require(len(rows) == 50, 'DOSSIER_CANDIDATE_COUNT')
    cache, count, pairs, results, seen = {}, Counter(), Counter(), [], set()
    for row in rows:
        uid, priority = row['candidateId'], row['priority']
        require(isinstance(uid, str) and uid.startswith('editorial:')
                and uid not in seen,
                'DUPLICATE_OR_UNEXPECTED_CANDIDATE_ID')
        seen.add(uid)
        require(priority in ('P1', 'P2') and row['category'] ==
                ('KIND_CONFLICT_ACROSS_CONTAINERS' if priority == 'P1'
                 else 'UNRESOLVED_REUSE_REVIEW_REQUIRED'),
                'UNEXPECTED_CANDIDATE_CATEGORY')
        origins = [
            evidence_row(root, o, uid, tracked, cache)
            for o in row['occurrences']
        ]
        require(len(origins) == row['occurrenceCount'] and
                len(origins) >= 2, 'OCCURRENCE_COUNT_DRIFT')
        require(len({(r['path'], r['pointer']) for r in origins}) ==
                len(origins), 'OCCURRENCE_POINTER_DUPLICATE')
        kinds = sorted({r['kind'] for r in origins})
        require(kinds == row['kindVariants'], 'KIND_VARIANTS_CHANGED')
        if priority == 'P1':
            require(len(kinds) == 2, 'P1_KINDS_NOT_PAIR')
            decision = classify_p1(origins, contract['classes'])
            pairs[tuple(kinds)] += 1
        else:
            require(len(kinds) == 1, 'P2_KIND_VARIANTS_CHANGED')
            decision = {
                'decision': classify_p2(origins),
                'sourceIdentityProven': False,
                'requiredNextEvidence':
                    'SOURCE_LINEAGE_AND_LOCATOR_VERIFICATION',
            }
        results.append({
            'candidateId': uid, 'priority': priority, 'kinds': kinds,
            'occurrenceCount': len(origins),
            'resolution': 'HOLD_NOT_CANONICAL',
            'analysis': decision, 'occurrences': origins,
        })
        count[priority] += 1
    require(count == Counter(P1=38, P2=12), 'P1P2_COUNTS_CHANGED')
    expect = {
        tuple(sorted(pair)): n
        for pair, n in EXPECTED_PAIR_COUNTS.items()
    }
    require(dict(pairs) == expect, 'P1_KINDS_DISTRIBUTION_CHANGED')
    return {
        'status': 'PASS_SCOPED_EVIDENCE_REVIEW_NOT_CANONICAL',
        'sourceHead': PIN145, 'dossierStatus': summary['status'],
        'reportScope':
            'P1P2_TRACKED_DIRECT_ENTITIES_50_NOT_WHOLE_REPOSITORY',
        'candidateCount': len(results),
        'priorityCounts': dict(count),
        'p1KindPairCounts': {
            ' + '.join(k): v for k, v in sorted(pairs.items())
        },
        'decisionCounts': dict(sorted(Counter(
            x['analysis']['decision'] for x in results).items())),
        'sourceDocumentsInspected': len(cache),
        'canonicalApproval': 'HOLD',
        'rightsStatus': 'UNKNOWN',
        'publicationDecision': 'HOLD',
        'confirmedSemanticEquivalences': 0,
        'confirmedDefects': 'NOT_DETERMINED',
        'publishable': False, 'candidates': results,
    }


def output_reports(out, result, dossier_sha, contract_sha):
    require(not out.exists(), 'OUTPUT_ALREADY_EXISTS')
    out.mkdir(parents=True)
    result['evidenceSha256'] = {
        'p1p2Dossier': dossier_sha, 'classContract': contract_sha
    }
    result['createdAt'] = datetime.now(timezone.utc).isoformat()
    (out / 'p1p2-semantic-boundary.json').write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8')
    lines = [
        '# SecurityLearning P1/P2 ID 재사용 의미 경계 증거 검토', '',
        '- 검증된 입력 50개: P1 38, P2 12',
        '- 기존 ontology 클래스 계약과 표기 조합을 대조한 후보 검토이며 의미적 동일성 승인이 아님.',
        '- 확정 결함 수: 미판정. Canonical Approval / Rights / Publication: HOLD.',
        '', '## P1 kind 종류 조합', '',
        '| 조합 | 건수 |', '|---|---:|',
    ]
    for label, num in result['p1KindPairCounts'].items():
        lines.append(f'| {label} | {num} |')
    lines += ['', '## 조사 상태별 후보 건수', '',
              '| 상태 | 건수 |', '|---|---:|']
    for label, num in result['decisionCounts'].items():
        lines.append(f'| {label} | {num} |')
    lines += [
        '', '## 제한', '',
        '- P1은 종류 별칭 가설이며 원본 동일성은 미승인.',
        '- P2는 공유된 출처 필드가 있어도 추가 대조가 필요.',
        '- 추적된 content JSON의 직접 entities[] 범위에 한정.',
        '- 원본 ID, 관계, 권리·승인 상태는 변경하지 않음.', '',
    ]
    (out / 'p1p2-semantic-boundary.ko.md').write_text(
        '\n'.join(lines), encoding='utf-8')


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', required=True, type=Path)
    parser.add_argument('--dossier', required=True, type=Path)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--check-only', action='store_true')
    args = parser.parse_args(argv)
    try:
        root = args.root.resolve(strict=True)
        dossier_path = args.dossier.resolve(strict=True)
        tracked = get_pinned(root)
        raw = dossier_path.read_bytes()
        dossier = strict_json_bytes(raw)
        contract_path = root / CONTRACT
        contract_bytes = contract_path.read_bytes()
        contract = strict_json_bytes(contract_bytes)
        report = audit(root, dossier, contract, tracked)
        if args.check_only:
            print(json.dumps({
                'status': 'CHECK_ONLY_READY', 'P1': 38, 'P2': 12,
                'candidates': report['candidateCount'],
                'sourceDocumentsInspected':
                    report['sourceDocumentsInspected'],
            }, ensure_ascii=False))
            return 0
        require(args.out is not None, 'OUTPUT_REQUIRED')
        out = args.out.resolve()
        require(not out.is_relative_to(root) and
                not out.is_relative_to(dossier_path.parent),
                'UNSAFE_OUTPUT_LOCATION')
        output_reports(out, report, sha256(raw), sha256(contract_bytes))
        print(json.dumps({
            'status': report['status'], 'P1': 38, 'P2': 12,
            'countsByDecision': report['decisionCounts'],
            'output': str(out),
        }, ensure_ascii=False))
        return 0
    except Exception as exc:
        print(json.dumps({
            'status': 'HOLD',
            'error': type(exc).__name__ + ': ' + str(exc),
        }, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
