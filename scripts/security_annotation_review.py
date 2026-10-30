"""Read-only C14/C15 source annotation reconciliation; never learner evidence."""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from content_integrity import Checker, ROOT, pointer, semantic_hash, validate_repository, walk

DIRECTORY = 'content/validation/review'
SOURCE = DIRECTORY + '/security-annotations.source.v18.json'
LEDGER = DIRECTORY + '/security-annotations.json'
MARKDOWN = DIRECTORY + '/security-annotations.md'
SOURCE_SHA256 = 'f741571a6e7fd498eeafddba6c60a45787ce4fc64b5285a330c3464d7a16c6f8'
REF_KEYS = {'questionId', 'questionIds', 'otherQuestionsForSameDistinction', 'contentBlockIds',
            'reviewContentBlockIds', 'supportingContentBlockIds', 'historicalReferenceBlockIds',
            'practiceIds', 'objectiveIds', 'sourceObjectiveIds', 'objectiveId', 'assetId',
            'sourceUnitId', 'contentBlockId'}


def serialized_relative(path, root):
    """Stable POSIX paths in persisted read-only provenance records."""
    return path.relative_to(root).as_posix()


def normalized_source_keys(entries):
    """Normalize Checker path keys only in persisted review JSON."""
    return {str(name).replace("\\", "/"): digest for name, digest in entries.items()}


def practice_evidence(checker, root, exercises):
    """Bind inherited records; do not import or execute the teaching harness."""
    directory = root / 'content/drafts/info-process-engineer/c15'
    receipt_path, receipt = checker.local(directory, 'execution.receipt.json', root / SOURCE)
    if receipt_path is None:
        raise ValueError('historical receipt missing')
    if (receipt.get('format') != 'securitylearning.editorial-example-execution-receipt'
            or receipt.get('status') != 'PASSED'
            or receipt.get('scope') != 'LOCAL_PARSED_OBJECT_FUNCTIONS_WITH_SYNTHETIC_CALLBACKS_ONLY'
            or receipt.get('sharedWithC14') is not True
            or receipt.get('doubleCountAcrossModulesAllowed') is not False):
        raise ValueError('historical receipt scope or sharing contract changed')
    files = {'booking_example.py', 'booking-cases.json', 'secure_read_example.py',
             'flow-scenarios.json', 'verify_security_examples.py'}
    if set(receipt['inputFilesSha256']) != files:
        raise ValueError('historical receipt input coverage changed')
    for name, expected in receipt['inputFilesSha256'].items():
        path, _ = checker.local(directory, name, receipt_path)
        if path is None or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError('historical receipt input hash differs')
    booking = checker.read(directory / 'booking-cases.json')['cases']
    book_records = receipt['booking']['records']
    if (len(booking) != 16 or len(book_records) != 16
            or type(receipt['booking']['caseCount']) is not int or receipt['booking']['caseCount'] != 16):
        raise ValueError('historical booking count differs')
    for case, record in zip(booking, book_records):
        if (case['caseId'] != record['caseId'] or record['expectedMatched'] is not True
                or record['inputUnchanged'] is not True
                or semantic_hash({k: record['result'].get(k) for k in ['ok', 'field', 'reason']}) != semantic_hash(case['expected'])):
            raise ValueError('historical booking record does not match declared fixture')
    fixture = checker.read(directory / 'flow-scenarios.json')
    flow = receipt['documentFlow']
    if (len(flow['records']) != 20 or type(flow['scenarioCount']) is not int or flow['scenarioCount'] != 20
            or len(fixture['sourceExpectedRecords']) != 20
            or sum(len(x['steps']) for x in flow['records']) != 22
            or type(flow['requestCount']) is not int or flow['requestCount'] != 22
            or type(receipt['functionCallCount']) is not int or receipt['functionCallCount'] != 38):
        raise ValueError('historical flow or unique function-call count differs')
    for expected, actual in zip(fixture['sourceExpectedRecords'], flow['records']):
        if (expected['caseId'] != actual['caseId'] or actual['passed'] is not True
                or len(expected['steps']) != len(actual['steps'])):
            raise ValueError('historical flow scenario differs')
        for want, got in zip(expected['steps'], actual['steps']):
            if (got['expectedMatched'] is not True or got['inputUnchanged'] is not True
                    or any(semantic_hash(got[k]) != semantic_hash(want[k]) for k in ['result', 'permissionCalls', 'contentCalls', 'inputUnchanged'])):
                raise ValueError('historical flow record does not match declared fixture')
    if flow['sourceHarnessRecovered'] is not False or flow['sourceHistoricalCaseHashReproduced'] is not False:
        raise ValueError('unavailable original harness claimed as recovered')
    required_limits = {'HTTP_OR_PARSER', 'AUTHENTICATION', 'REAL_PERMISSION_SOURCE', 'DATABASE', 'CACHE',
        'ATOMIC_REVOCATION', 'CONCURRENCY', 'TIMING_SIDE_CHANNEL', 'PRODUCTION_LOGGING',
        'PRODUCT_SECURITY', 'SIX_REQUIREMENTS_PLANS'}
    if set(receipt['notExecuted']) != required_limits:
        raise ValueError('historical receipt validation exclusions changed')
    scope_path = root / 'content/drafts/info-process-engineer/c14/verification.scope.json'
    scope = checker.read(scope_path)
    if any(scope[k] is not False for k in ['originalDesignVerificationPlansExecuted', 'sixRequirementsPlansExecuted']):
        raise ValueError('design plans promoted to executed')
    if any(scope[k] != 'NOT_RUN' for k in ['authenticationTest', 'httpTest', 'databaseTest', 'atomicRevocationTest']):
        raise ValueError('unexecuted product scope promoted')
    shared_path, _ = checker.local(scope_path.parent, scope['sharedExecutionReceipt'], scope_path)
    if shared_path != receipt_path or scope['executionCountPolicy'] != 'SAME_SHARED_FLOW_EXECUTION_DO_NOT_ADD_AGAIN_FOR_C14':
        raise ValueError('shared execution reference/count policy changed')
    binding_map = {'C14/EX1': None, 'C14/EX2': 'documentFlow', 'C15/EX1': 'booking', 'C15/EX2': 'documentFlow'}
    bindings = []
    for label, section in binding_map.items():
        exercise = exercises[label]
        target_dir = root / 'content/drafts/info-process-engineer' / label.split('/')[0].lower()
        declared_path, _ = checker.local(target_dir, exercise['currentExecutionRef'], root / SOURCE)
        if declared_path != receipt_path or exercise['sourceExecutionStatusUse'] != 'HISTORICAL_AUTHORING_RECORD_NOT_CURRENT_PRODUCT_TEST':
            raise ValueError('exercise receipt reference or historical meaning changed')
        bindings.append({'target': label, 'sourceEntityId': exercise['sourceEntityId'],
            'declaredExecutionRef': exercise['currentExecutionRef'],
            'declaredReferenceMeaning': 'GENERAL_CONTEXT_ONLY_NOT_RUNTIME_EVIDENCE_FOR_DESIGN_EXERCISE' if section is None else 'HISTORICAL_FUNCTION_RECORD_REFERENCE_ONLY',
            'historicalRunGroup': section,
            'historicalReceipt': None if section is None else {'file': serialized_relative(receipt_path, root),
                'jsonPointer': '/' + section, 'receiptSha256': hashlib.sha256(receipt_path.read_bytes()).hexdigest(),
                'recordStatus': receipt['status'], 'executedAt': receipt['executedAt'],
                'scope': receipt['scope'], 'scenarioCount': 16 if section == 'booking' else 20,
                'functionCallCount': 16 if section == 'booking' else 22},
            'currentRuntimeExecution': 'NOT_RUN', 'humanCompletionObserved': False,
            'expertReview': 'HOLD', 'publicationDecision': 'HOLD', 'publishable': False})
    return {'bindings': bindings, 'uniqueHistoricalRunGroups': 2, 'uniqueHistoricalFunctionCalls': 38,
        'countingMeaning': 'BOOKING16_PLUS_SHARED_FLOW22_ONCE_NOT_SUM_OF_EXERCISE_BINDINGS',
        'receiptVerification': 'DECLARED_RECORD_FIXTURE_REFERENCES_AND_FILE_HASHES_ONLY_NOT_RUNTIME_REEXECUTION',
        'originalHarnessRecovered': False, 'currentRuntimeExecutions': 0,
        'productTests': 'NOT_RUN', 'designVerificationPlansExecuted': False}


def referenced_ids(value):
    ids = set()
    for _, node in walk(value):
        for key in REF_KEYS:
            values = node.get(key, [])
            for item in values if isinstance(values, list) else [values]:
                if isinstance(item, str) and item.startswith('editorial:'):
                    ids.add(item)
    return ids


def build(root=ROOT):
    root = Path(root).resolve()
    common = validate_repository(root)
    if common['status'] != 'PASS':
        raise ValueError('existing editorial integrity failed')
    checker = Checker(root)
    origin = root / SOURCE
    source = checker.read(origin)
    if hashlib.sha256(origin.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError('captured source bytes differ from reviewed pin')
    checker.protected(source, origin)
    for at, node in walk(source):
        for key, expected in [('canonicalId', None), ('canonicalRelationId', None), ('reviewState', 'NOT_REVIEWED')]:
            if key in node and node[key] != expected:
                raise ValueError('source approval escalation: ' + at)
    entities, locations, owners = {}, {}, {}
    module_records, exercises = [], {}
    for candidate, mappings in [('C14', ['M14', 'M24', 'M31', 'M37']), ('C15', ['M15', 'M25'])]:
        directory = root / 'content/drafts/info-process-engineer' / candidate.lower()
        module = checker.read(directory / 'module.json')
        practice = checker.read(directory / 'practice.ko.json')
        exercises.update({candidate + '/' + x['id']: x for x in practice['exercises']})
        snapshot = checker.read(directory / 'source.snapshot.v13.json')
        unit_id = module['editorialEntityId']
        for i, entity in enumerate(snapshot['entities']):
            eid = entity['id']
            if eid in entities and entities[eid] != entity:
                raise ValueError('ambiguous repeated entity')
            entities[eid] = entity
            locations.setdefault(eid, {'label': candidate + '/source', 'file': serialized_relative((directory / 'source.snapshot.v13.json'), root), 'fragment': '/entities/' + str(i)})
        for item in module['assetReviewRecords']:
            if item['id'].endswith('-EXPLANATION') or 'sourceEntityId' not in item:
                continue
            target, _ = checker.local(directory, item['file'], origin, fragment=item.get('fragment', item.get('jsonPointer')))
            if target is None:
                raise ValueError('invalid registered asset location')
            eid = item['sourceEntityId']
            locations[eid] = {'label': candidate + '/' + item['id'], 'file': serialized_relative(target, root),
                              'fragment': item.get('fragment', item.get('jsonPointer', ''))}
            owners[eid] = unit_id
        for i, objective in enumerate(module['learningObjectives']):
            eid = objective['sourceEntityId']
            locations[eid] = {'label': candidate + '/' + objective['id'], 'file': serialized_relative((directory / 'module.json'), root), 'fragment': '/learningObjectives/' + str(i)}
            owners[eid] = unit_id
        for filename in sorted(directory.iterdir()):
            if filename.is_file():
                checker.inputs[serialized_relative(filename, root)] = hashlib.sha256(filename.read_bytes()).hexdigest()
        if [x['mappingCandidateId'] for x in module['mappingReferences']] != mappings:
            raise ValueError('official mapping candidate set changed')
        module_records.append({'candidateId': candidate, 'moduleId': module['moduleId'], 'editorialEntityId': unit_id,
                               'definitionRevision': module['conceptBinding']['definitionRevision'],
                               'definitionSource': module['conceptBinding'], 'mappingCandidateIds': mappings})
    if len(entities) != 89:
        raise ValueError('target entity coverage changed')
    comparisons = source['targetEntityComparisons']
    if {x['entityId'] for x in comparisons} != set(entities) or len(comparisons) != 89:
        raise ValueError('source entity comparison coverage differs')
    for row in comparisons:
        if semantic_hash(entities[row['entityId']]) != row['semanticSha256']:
            raise ValueError('version18 entity differs from registered version13 snapshot')
    external = {x['entityId']: x for x in source['externalEntityReferences']}
    shared_directory = root / 'content/drafts/info-process-engineer/document-read-case'
    shared_metadata = checker.read(shared_directory / 'metadata.json')
    shared_path, shared_snapshot = checker.local(shared_directory, shared_metadata['files']['SOURCE'], origin)
    if shared_path is None:
        raise ValueError('shared source snapshot is unavailable')
    for eid, row in external.items():
        row = dict(row)
        row['repositoryResolution'] = 'SOURCE_ONLY_NOT_DEFINED_IN_C14_C15'
        for i, entity in enumerate(shared_snapshot['entities']):
            if entity['id'] == eid:
                if semantic_hash(entity) != row['semanticSha256']:
                    raise ValueError('shared dependency source changed')
                row['repositoryResolution'] = 'EXISTING_SHARED_CASE_REFERENCE_NOT_NEW_MODULE_ASSET'
                row['localReference'] = {'label': 'shared/source', 'file': serialized_relative(shared_path, root), 'fragment': '/entities/' + str(i)}
        external[eid] = row
    records = source['records']
    expected_counts = {'questionConceptAnnotations/annotations': 20, 'questionConceptAnnotations/boundaryAnnotations': 2,
        'activityConceptAnnotations/annotations': 18, 'objectiveContentLinks/annotations': 8,
        'objectiveContentLinks/contentBlockIndex': 32, 'contentOntologyDraft/concepts': 8,
        'questionConceptAnnotations/misconceptions': 19}
    if dict(Counter(r['collection'] for r in records)) != expected_counts:
        raise ValueError('selected annotation coverage changed')
    concepts = {r['value']['id']: r['value'] for r in records if r['collection'] == 'contentOntologyDraft/concepts'}
    rows, execution_notes, seen = [], [], set()
    for i, record in enumerate(records):
        value, collection = record['value'], record['collection']
        if semantic_hash(value) != record['semanticSha256']:
            raise ValueError('selected source record semantic hash differs')
        identity = value.get('id', value.get('contentBlockId'))
        if identity in seen:
            raise ValueError('duplicate annotation record')
        seen.add(identity)
        unknown = referenced_ids(value) - set(entities) - set(external)
        if unknown:
            raise ValueError('unresolved selected source dependency')
        if collection in ['contentOntologyDraft/concepts', 'questionConceptAnnotations/misconceptions']:
            continue
        eid = value.get('questionId', value.get('assetId', value.get('objectiveId', value.get('contentBlockId'))))
        entity = entities[eid]
        if value['sourceUnitId'] != owners.get(eid):
            raise ValueError('annotation belongs to a different registered module')
        concept_ids = [value.get('primaryConceptId', value.get('unitContextConceptId'))] + value.get('supportingConceptIds', [])
        concept_ids = [x for x in concept_ids if x]
        if any(cid not in concepts for cid in concept_ids):
            raise ValueError('missing selected editorial concept')
        boundary = collection.endswith('/boundaryAnnotations')
        if boundary and ('primaryConceptId' in value or value['objectiveIds'] != []):
            raise ValueError('scope boundary was forced into an assessment concept/objective')
        if entity['kind'] == 'Question':
            actual_hash = semantic_hash({k: entity[k] for k in ['prompt', 'answer', 'explanation']})
            declared_hash = value['questionContentSha256']
        elif entity['kind'] == 'Flashcard':
            actual_hash = semantic_hash({k: entity[k] for k in ['front', 'back']})
            declared_hash = value['sourceContentSha256']
            if value['recallCriterion'] != entity['back']:
                raise ValueError('flashcard recall criterion changed')
        elif entity['kind'] == 'PracticalExercise':
            actual_hash = semantic_hash({k: entity[k] for k in ['title', 'prompt', 'tasks', 'modelAnswer', 'expectedColumns', 'expectedRows', 'rubric', 'sourceTables', 'executionStatus', 'objectiveIds']})
            declared_hash = value['sourceContentSha256']
            if value['rubricReference'] != entity['rubric']:
                raise ValueError('source exercise rubric changed')
            if value.get('referenceEvidence', {}).get('sourceStatusNeedsReview'):
                execution_notes.append({'annotationId': value['id'], 'target': locations[eid],
                    'sourceExecutionStatus': value['sourceExecutionStatus'], 'reviewState': 'HOLD',
                    'note': value['referenceEvidence']['sourceStatusNote'], 'currentRuntimeExecution': False})
        elif entity['kind'] == 'LearningObjective':
            actual_hash, declared_hash = semantic_hash(entity['text']), value['objectiveTextSha256']
        else:
            actual_hash, declared_hash = semantic_hash(entity['content']), value['contentSha256']
        if actual_hash != declared_hash:
            raise ValueError('annotation content hash does not match registered source value')
        refs = []
        for ref in sorted(referenced_ids(value) - {eid, value['sourceUnitId']}):
            refs.append({'entityId': ref, 'localReference': locations.get(ref, external.get(ref, {}).get('localReference')),
                         'scope': 'REGISTERED_TARGET' if ref in entities else external[ref]['repositoryResolution']})
        rows.append({'annotationId': identity, 'collection': collection, 'targetEntityId': eid, 'target': locations[eid],
            'sourcePointer': record['sourcePointer'], 'selectedRecordPointer': '/records/' + str(i) + '/value',
            'sourceValueSha256': record['semanticSha256'], 'boundaryOnly': boundary,
            'editorialConcepts': [{'id': cid, 'code': concepts[cid]['code'], 'label': concepts[cid]['prefLabel']['value']} for cid in concept_ids],
            'meaning': value.get('evaluatedDistinction', value.get('learningFocus', value.get('linkRationale', value.get('structuralPurpose')))),
            'historicalReferenceBlockIds': value.get('historicalReferenceBlockIds', []),
            'references': refs, 'humanReview': {'decision': None, 'reviewer': None, 'evidence': None, 'reviewedOn': None},
            'state': 'PROPOSED', 'canonicalRelationId': None, 'publicationDecision': 'HOLD', 'publishable': False})
    practice_bindings = practice_evidence(checker, root, exercises)
    if checker.errors:
        raise ValueError('shared checker rejected source or local references')
    return {'format': 'securitylearning.security-annotation-review', 'revision': 2,
        'source': source['source'], 'sourceSnapshotSha256': SOURCE_SHA256,
        'modules': module_records, 'inputSha256': dict(sorted(normalized_source_keys(checker.inputs).items())),
        'counts': {'assessmentQuestionAnnotations': 20, 'boundaryQuestionAnnotations': 2, 'activityAnnotations': 18,
                   'objectiveAnnotations': 8, 'blockIndexRecords': 32, 'editorialConcepts': 8, 'misconceptionDrafts': 19,
                   'selectedSourceRecords': 107, 'unchangedUniqueSourceEntities': 89},
        'annotations': rows, 'externalReferences': list(external.values()), 'sourceExecutionNotes': execution_notes,
        'practiceEvidence': practice_bindings,
        'existingModuleReviewWarnings': [
            {**warning, 'file': warning['file'].replace('\\', '/')}
            for warning in common['warnings']], 'expertReview': 'HOLD', 'rightsStatus': 'UNKNOWN',
        'officialMappingApproval': 'HOLD', 'canonicalOntologyApproval': 'HOLD', 'publicationDecision': 'HOLD',
        'publishable': False, 'canonicalWrites': 0, 'officialMappingPromotions': 0, 'learnerEvidenceWrites': 0,
        'learnerDiagnosisPerformed': False, 'learnerCompletionObserved': False, 'newRuntimeExecutions': 0}


def render(data):
    lines = ['# C14·C15 기존 개념 분류·목표 연결 검토 대장', '',
        '2026-10-25 KST. 교재 version18의 기존 제안을 편집 ID로 연결했다. 의미·문항 타당도·학습 성취·공식 매핑 승인이 아니다.', '',
        '기존 모듈의 v13 선택 엔티티89개 값은 현재 v18과 모두 같다. 원고·문항·카드·실습·목표를 새로 집필하거나 module snapshot을 v18로 바꾸지 않았다.', '',
        '[선택 원천](security-annotations.source.v18.json) · [기계 판독 대장](security-annotations.json)', '',
        '20개 평가 문항 + 2개 범위 경계 문항, 카드14개·실습4개, 목표8개와 본문 색인32개를 연결했다. 개념8개·오개념 초안19개는 편집 제안이다.', '',
        '단원 소속 C14/C15와 문항의 세부 평가 개념을 구분한다. 입력 검증·인가·SQL 매개변수화·출력 인코딩을 동일 통제로 승격하지 않는다. 편집 개념 정의는 PR31 draft-1 정의를 개정하지 않는다.', '',
        '| 기존 위치 | 연결 종류 | 편집 주 개념/맥락 | 검토할 구분 |', '| --- | --- | --- | --- |']
    for row in data['annotations']:
        if row['collection'].endswith('/contentBlockIndex'):
            continue
        target = row['target']
        href = '../../' + target['file'].removeprefix('content/')
        if target['fragment']:
            href += '#' + target['fragment']
        meaning = (row['meaning'] or '').replace('|', '\\|').replace('\n', ' ')
        label = row['editorialConcepts'][0]['label'] if row['editorialConcepts'] else '직접 개념 없음'
        kind = '범위 경계: 평가 개념·목표 강제 없음' if row['boundaryOnly'] else row['collection'].split('/')[0]
        lines.append(f"| [{target['label']}]({href}) | {kind} | {label} | {meaning} |")
    lines += ['', '## 실행 상태 표기 검토 — 2건 HOLD', '',
              '아래 원문 상태 문자열을 보존하며 이번 실행 증거로 사용하지 않는다. 실제 원고의 잘못된 표제를 자동으로 정정하거나 성공으로 승격하지 않았다.', '']
    for note in data['sourceExecutionNotes']:
        lines += [f"- {note['target']['label']}: `{note['sourceExecutionStatus']}`. {note['note']}"]
    lines += ['', '## 네 실습의 과거 근거와 현재 실행 구분', '',
        '| 실습 | 참조의 의미 | 과거 근거 | 이번 실행 |', '| --- | --- | --- | --- |']
    for row in data['practiceEvidence']['bindings']:
        record = row['historicalReceipt']
        meaning = '설계 판단·확인 계획. 공통 영수증 경로는 맥락 참고이며 이 실습의 실행 증거가 아님' if record is None else '과거 함수 기록 참고·학습자 완료 관찰 없음'
        evidence = '설계 검증 계획 미실행' if record is None else f"[영수증 {record['jsonPointer']}](../../drafts/info-process-engineer/c15/execution.receipt.json#{record['jsonPointer']}) · {record['scenarioCount']}사례/{record['functionCallCount']}호출"
        lines.append(f"| {row['target']} | {meaning} | {evidence} | NOT_RUN |")
    lines += ['', 'C14/EX2와 C15/EX2는 같은 documentFlow 기록을 참조한다. 고유 과거 호출은 예약16 + 공유 흐름22 = 38회이며 두 실습에 합산하지 않는다. 공유 CAP의18요청/6제약 거절은 이 영수증과 별개다.', '',
        '기존 PASSED·실행 시각·기록·fixture·코드5개 해시를 읽고 대조한 것이며 함수를 재실행하지 않았다. 원래 harness 복구·실제 인증/HTTP/DB·동시 철회·학습자 수행·전문가 승인을 주장하지 않는다. 원천 실행 표기2건 HOLD는 그대로다.']
    lines += ['', '## 외부 참조와 검증 범위', '',
        'C14/C15 밖의 참조8개 중 문항5개는 이 대상 모듈에서 정의하지 않은 원천 참조로 남긴다. 나머지 문항1개·과거 기록 블록1개·CAP-EX1은 기존 공유 snapshot으로 연결한다. 새 모듈 문항이나 실습으로 중복 합산하지 않는다.', '',
        '오개념은 가능한 오해의 편집 초안이며 실제 학습자 진단이 아니다. 지원 본문·과거 기록·UNIT_CONTEXT_ONLY를 구분한다. 전역 collection counts와 baselineBundleSha256은 원천 이력이며 이번 선택 범위의 검증 수나 전체 HTML 바이트 해시가 아니다.', '',
        '기존 C02/C03 목표 차이9건과 여기의 실행 표기2건은 별도 HOLD다. 다른 후속 교재 컬렉션·문항의 전체 반영을 주장하지 않는다.', '',
        '재현: 저장소 루트에서 `python3 scripts/security_annotation_review.py --check`. 기존 Checker·엄격한 JSON/경로/온톨로지/권리 검사를 재사용하고 선택 원천·89개 값·내용 해시·기존 위치와 결정적 JSON/Markdown을 대조한다. 원천 pin은 변경 감지 기준이며 독립 서명이나 사람 승인 증거가 아니다.', '',
        '정식 콘텐츠 엔진은 module/practice/snapshot·공유 및 선언된 학습 안내 문서를 검사한다. 이 별도 검토 대장은 정식 runtime DTO나 새 JSON Schema 승인 대상이 아니라 읽기 전용 결속·재생성 검사 대상이다.', '',
        '**전문가·저작권/허가·정식 온톨로지/공식 매핑·운영 공개 HOLD, rights UNKNOWN, publishable=false.** 새 runtime·learner evidence·canonical 관계·운영 DB/배포 쓰기는 없다.', '']
    return '\n'.join(lines)


def check(root=ROOT):
    root = Path(root).resolve()
    try:
        expected = build(root)
        checker = Checker(root)
        actual = checker.read(root / LEDGER)
        if actual != expected:
            raise ValueError('review JSON is stale, altered or missing a record')
        if checker.read(root / MARKDOWN) != render(expected):
            raise ValueError('review Markdown is stale or altered')
        return {'status': 'PASS', 'scope': 'SELECTED_EXISTING_EDITORIAL_PROPOSALS_ONLY', 'counts': expected['counts'],
                'inputSha256': {**{str(Path(name)): digest for name, digest in expected['inputSha256'].items()},
                                **checker.inputs},
                'sourceExecutionReviewHolds': len(expected['sourceExecutionNotes']), 'existingModuleReviewHolds': 9,
                'practiceEvidenceBindings': 4, 'uniqueHistoricalFunctionCalls': 38,
                'humanDecisions': 0, 'newRuntimeExecutions': 0, 'remoteCI': 'NOT_ASSESSED',
                'productTests': 'NOT_RUN', 'rightsStatus': 'UNKNOWN', 'publicationDecision': 'HOLD', 'publishable': False}
    except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
        return {'status': 'FAIL', 'errorType': type(exc).__name__, 'detail': str(exc), 'publishable': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--check', action='store_true', help='check only; no write operation is available')
    args = parser.parse_args()
    result = check(args.root)
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
