"""Offline source-chain audit for PR116; source identity is not semantic approval."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
from four_package_ontology_review import REVIEW, local, pointer, require, strict_json

CHAIN = REVIEW / 'source-chain.json'
SNAPSHOT = 'content/bridges/handbook-v47/source-values.json'
CATALOG = 'content/validation/ontology-catalog.json'
# Frozen selected values from the exact version47 HTML, separately checked with
# --handbook. Refreshing a leaf's own hash cannot silently replace that capture.
SUPPLEMENT_DIGEST = '70dc068f68369a9aa837ffa7fd56ea407547e5f84e9389b1a4d421a7d0016e1d'


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def render(data):
    lines = ['# 정의의 원문 근거 연결 대조', '',
             '2026-10-25 Asia/Seoul · source identity/참조 무결성 점검 · 의미/권리/공식 매핑 승인 없음', '',
             '고정 교재 version47의 바이트 해시를 확인한 뒤 선택 스냅샷에서 빠진11개 엔티티만 별도로 캡처했다. 기존224개 선택 값과 정의20개는 수정하지 않았다. 근거 참조52개가 가리키는 고유39개 원형을 대조한다. 참조가 존재한다는 사실은 그 자료가 정의 전체를 충분히 입증하거나 관계의 의미가 승인됐다는 뜻이 아니다.', '',
             '## 교재20개 개념의 근거 참조52개', '',
             '| 개념 | 참조 역할 | 원래 ID | 원문 위치 | 캡처 |', '| --- | --- | --- | --- | --- |']
    for c in data['handbookBindings']:
        for ref in c['references']:
            lines.append('| ' + c['labelKo'] + ' | ' + ref['role'] + ' | `' + ref['id'] + '` | `' + ref['sourcePointer'] + '` | ' + ref['capture'] + ' |')
    lines += ['', '## 고정 catalogue17개 정의와 과거 검토표', '',
              '과거 Git blob2개의 원형을 조회하여 각 정의와 해당 검토표 subject를 대조했다. 정의 판/정의/포함·제외 범위는 현재 catalogue와 모두 같고 subjectBindingSha256과 원래 recordSha256도 일치한다. 아래 OPEN/null은 과거 검토표의 상태를 보존한 것이며 새 사람 승인이나 공식 출제기준 검증을 만들지 않았다.', '',
              '| 후보 | 정의 판 | 정의 원형 위치 | 검토 ID | 상태 |', '| --- | --- | --- | --- | --- |']
    for c in data['catalogBindings']:
        lines.append('| ' + c['candidateId'] + ' | ' + c['original']['definitionRevision'] + ' | `' + c['sourcePointer'] + '` | ' + c['reviewId'] + ' | OPEN / human decision=null |')
    lines += ['', '## 검증 범위', '',
              '원형 추가 캡처는 source-chain.json에 별도로 보관한다. source-values.json·ontology-catalog.json·semantic-review.json·기존465관계는 수정하지 않는다. 29개 의미 후보의 분류·근거·질문도 유지한다. 과거 지정 검토자/AI 위임 편집 기록을 개인의 직접 심사 또는 현재 승인으로 전환하지 않는다.', '',
              '기본 CLI는 저장된 선택 값과 해시·ID·역할·pointer·검토표 binding을 검사한다. 원본 HTML/Git blob 전체의 새 바이트 대조는 --handbook/--catalog-drafts/--catalog-worksheet 입력을 제공한 실행에서만 보고한다. 원본을 제공하지 않은 실행의 전체 바이트 재대조는 NOT_PROVIDED이며, 과거 로컬 원본 대조 PASS를 CI의 새 실행으로 표시하지 않는다.', '',
              'canonical ID/관계 승인0 · 권리 UNKNOWN · 전문가/공식 매핑/공개 HOLD · publishable=false', '']
    return '\n'.join(lines)


def validate_chain(root, handbook=None, drafts=None, worksheet=None):
    root = root.resolve()
    data = strict_json(local(root, str(CHAIN)).read_text())
    snapshot = strict_json(local(root, SNAPSHOT).read_text())
    catalog = strict_json(local(root, CATALOG).read_text())
    review = strict_json(local(root, str(REVIEW / 'semantic-review.json')).read_text())
    require(data['source'] == snapshot['source'], 'SOURCE_SNAPSHOT_IDENTITY')
    require(data['catalogSources'] == catalog['sourceFiles'], 'CATALOG_SOURCE_BLOBS')
    require(data['canonicalWrites'] == 0 and type(data['canonicalWrites']) is int
            and data['reviewer'] is None and data['decision'] is None
            and data['rightsStatus'] == 'UNKNOWN' and data['expertApproval'] == 'HOLD'
            and data['publicationDecision'] == 'HOLD' and data['publishable'] is False, 'SOURCE_CHAIN_ESCALATION')
    records = {}
    ids = {}
    for rec in snapshot['records']:
        require(rec['pointer'] not in records, 'DUPLICATE_CAPTURE_POINTER')
        require(digest(rec['value']) == rec['valueSha256'], 'BASE_CAPTURE_HASH')
        records[rec['pointer']] = rec
        if isinstance(rec['value'], dict) and 'id' in rec['value']:
            eid = rec['value']['id']
            require(eid not in ids, 'DUPLICATE_CAPTURE_ENTITY')
            ids[eid] = (rec, 'BASE_CAPTURE')
    base_ids = set(ids)
    require(len(data['additionalHandbookEntities']) == 11, 'ADDITIONAL_CAPTURE_COVERAGE')
    require(digest(data['additionalHandbookEntities']) == SUPPLEMENT_DIGEST, 'ADDITIONAL_CAPTURE_CHANGED')
    for rec in data['additionalHandbookEntities']:
        require(rec['pointer'] not in records and rec['value']['id'] not in ids, 'DUPLICATE_ADDITIONAL_CAPTURE')
        require(bool(re.fullmatch(r'/entities/(0|[1-9][0-9]*)', rec['pointer'])), 'ADDITIONAL_ENTITY_POINTER')
        require(digest(rec['value']) == rec['valueSha256'], 'ADDITIONAL_CAPTURE_HASH')
        records[rec['pointer']] = rec
        ids[rec['value']['id']] = (rec, 'ADDITIONAL_CAPTURE')
    expected_bindings = []
    needed = set()
    for c in review['existingConcepts']:
        if c['kind'] != 'HANDBOOK_EDITORIAL':
            continue
        refs = []
        for role in ('sourceUnitIds', 'definitionEvidenceIds'):
            for eid in c['original'][role]:
                require(eid in ids, 'MISSING_DEFINITION_EVIDENCE')
                rec, capture = ids[eid]
                entity = rec['value']
                allowed = {'Lesson'} if role == 'sourceUnitIds' else {'ContentBlock', 'LearningObjective', 'Question'}
                require(entity.get('kind') in allowed, 'DEFINITION_EVIDENCE_ROLE')
                require(entity.get('canonicalId') is None and entity.get('reviewState') == 'NOT_REVIEWED'
                        and entity.get('rightsStatus') == 'UNKNOWN' and entity.get('publicationDecision') == 'HOLD', 'CAPTURE_STATUS_ESCALATION')
                require(eid.startswith('editorial:'), 'EVIDENCE_NAMESPACE')
                refs.append({'role': role, 'id': eid, 'sourcePointer': rec['pointer'],
                             'valueSha256': rec['valueSha256'], 'kind': entity['kind'], 'capture': capture})
                needed.add(eid)
        expected_bindings.append({'key': c['key'], 'id': c['id'],
                                  'labelKo': c['original']['prefLabel']['value'], 'references': refs})
    require(data['handbookBindings'] == expected_bindings, 'HANDBOOK_BINDING_DRIFT')
    require(set(e['value']['id'] for e in data['additionalHandbookEntities']) == needed - base_ids, 'UNNECESSARY_OR_MISSING_CAPTURE')
    require(len(needed) == 39 and sum(len(x['references']) for x in expected_bindings) == 52, 'HANDBOOK_REFERENCE_COVERAGE')
    require(len(data['catalogBindings']) == 17
            and {c['candidateId'] for c in data['catalogBindings']} == {c['candidateId'] for c in catalog['concepts']}, 'CATALOG_BINDING_COVERAGE')
    fields = ('candidateId', 'canonicalConceptId', 'definitionRevision', 'definitionReviewState', 'definitionKo', 'includedScope', 'excludedScope')
    for binding in data['catalogBindings']:
        c = next(c for c in catalog['concepts'] if c['candidateId'] == binding['candidateId'])
        require({k: binding['original'][k] for k in fields} == {k: c[k] for k in fields}, 'CATALOG_DEFINITION_DRIFT')
        subject = binding['subject']
        pin = next(x for x in catalog['reviewItems'] if x['reviewId'] == binding['reviewId'])
        require(subject['targetId'] == c['candidateId'] == pin['targetId']
                and digest(subject) == pin['subjectBindingSha256'] == binding['subjectBindingSha256'], 'SUBJECT_BINDING_HASH')
        require(subject['recordPointer'] == binding['sourcePointer'] == c['jsonPointer']
                and subject['recordSha256'] == digest(binding['original'])
                and subject['bundleBlobSha'] == catalog['sourceFiles'][0]['blobSha'], 'DEFINITION_RECORD_BINDING')
        require(binding['worksheetStatus'] == 'OPEN' and binding['canonicalApproval'] is None
                and binding['humanReview']['decision'] is None and binding['humanReview']['reviewerName'] is None
                and binding['humanReview']['personalDirectReviewAttestation'] is None, 'HISTORICAL_REVIEW_PROMOTION')
    require(local(root, str(REVIEW / 'source-chain.ko.md')).read_text() == render(data), 'SOURCE_CHAIN_RENDER_DRIFT')
    raw_checks = {'handbook': 'NOT_PROVIDED', 'catalogDrafts': 'NOT_PROVIDED', 'catalogWorksheet': 'NOT_PROVIDED'}
    if handbook is not None:
        raw = handbook.read_bytes()
        require(hashlib.sha256(raw).hexdigest() == snapshot['source']['fileSha256'], 'RAW_HANDBOOK_HASH')
        scripts = re.findall(r'<script[^>]*id="editorial-learning-bundle"[^>]*>(.*?)</script>', raw.decode(), re.S)
        require(len(scripts) == 1, 'HANDBOOK_JSON_SCRIPT')
        original = strict_json(scripts[0])
        for rec in records.values():
            require(pointer(original, rec['pointer']) == rec['value'], 'RAW_HANDBOOK_VALUE_MISMATCH')
        raw_checks['handbook'] = 'PASS_235_SELECTED_VALUES'
    for path, index, label in [(drafts, 0, 'catalogDrafts'), (worksheet, 1, 'catalogWorksheet')]:
        if path is None:
            continue
        raw = path.read_bytes()
        require(hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == catalog['sourceFiles'][index]['blobSha'], 'RAW_CATALOG_BLOB')
        original = strict_json(raw.decode())
        for binding in data['catalogBindings']:
            if index == 0:
                require(pointer(original, binding['sourcePointer']) == binding['original'], 'RAW_CATALOG_DEFINITION')
            else:
                row = next(x for x in original['reviewItems'] if x['reviewId'] == binding['reviewId'])
                require(all(row[k] == binding[k] for k in ('subject', 'humanReview', 'canonicalApproval', 'worksheetStatus')), 'RAW_WORKSHEET_BINDING')
        raw_checks[label] = 'PASS_17_RECORDS'
    return {'status': 'PASS', 'scope': 'SOURCE_IDENTITY_AND_REFERENCE_CHAIN_ONLY',
            'handbookConcepts': 20, 'handbookReferences': 52, 'uniqueHandbookEvidenceEntities': 39,
            'additionalRecoveredEntities': 11, 'catalogDefinitions': 17, 'catalogSubjectBindings': 17,
            'rawSourceChecks': raw_checks, 'semanticApprovals': 0, 'canonicalWrites': 0,
            'rightsStatus': 'UNKNOWN', 'expertApproval': 'HOLD', 'publicationDecision': 'HOLD', 'publishable': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--handbook', type=Path)
    parser.add_argument('--catalog-drafts', type=Path)
    parser.add_argument('--catalog-worksheet', type=Path)
    args = parser.parse_args()
    try:
        from four_package_ontology_review import run
        run(args.root)
        result, code = validate_chain(args.root, args.handbook, args.catalog_drafts, args.catalog_worksheet), 0
    except Exception as exc:
        result, code = {'status': 'FAIL', 'errorType': type(exc).__name__, 'error': str(exc), 'publishable': False}, 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return code


if __name__ == '__main__':
    raise SystemExit(main())
