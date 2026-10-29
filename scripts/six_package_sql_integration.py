"""Read-only integration of pinned editorial navigation; never executes teaching models."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path

from six_package_navigation import model as six_model, strict
from content_integrity import Checker, markdown_links
from content_schema_validation import dependencies, reject_external_refs, deny_retrieval

DIRECTORY = Path('content/integrations/six-package-sql-20261026')
NAV = 'content/bridges/handbook-v47/package-extension-v6.json'
TABLE = 'content/drafts/info-process-industrial-engineer/tables-keys/learning-package.json'
SELECT = 'content/drafts/info-process-industrial-engineer/tables-keys/select-reading/learning-supplement.json'
JOIN = 'content/reused/handbook-v47/sql-join/reference-projection.json'
VALUES = 'content/reused/handbook-v47/sql-join/source-values.json'
REVIEW = 'content/reviews/industrial-three-reading-concepts-20261025/concept-review.json'
PROGRAMME = 'cred:info_process_industrial_engineer'
REUSED_SCOPE_ID = 'editorial:concept:6ce5ba0e-9cbe-513f-a4ae-2ad40e13f4e2'
HEADS = {'pr123': '2006a63a2619ac45f83af6939f87a984d869c620',
         'pr125': 'c8fcd3ff4f49a6caca9be20e24c2b153cd5b2ddf'}
ANCESTOR = '6d436e3ad66e4688994bd555a11539530c5c7296'
INPUT_SHA256 = '9c29023561a4e9dbbef1470ed7532612d00d7ca68f50a6c34d5620f4e77a4893'


def require(ok, code):
    if not ok:
        raise ValueError(code)


def local(root, path):
    p = root / path
    require(not p.is_symlink(), 'SYMLINK_FORBIDDEN')
    p = p.resolve(strict=True)
    require(p.is_relative_to(root.resolve()) and p.is_file(), 'NONLOCAL_FILE')
    return p


def read(root, path):
    return strict(local(root, path).read_text())


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def blob(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def held(d):
    require(d['publishable'] is False and d['rightsStatus'] == 'UNKNOWN'
            and d['publicationDecision'] == 'HOLD' and d['officialMappings'] == [],
            'APPROVAL_ESCALATION')


def objective_paths(package):
    nodes = {e['id']: e for e in package['entities']}
    require(len(nodes) == len(package['entities']), 'DUPLICATE_SUPPLEMENT_ID')
    edges = {(e['source'], e['predicate'], e['target']) for e in package['relations']}
    require(len(edges) == len(package['relations']), 'DUPLICATE_SUPPLEMENT_RELATION')
    require(all(a in nodes and b in nodes for a, _, b in edges), 'DANGLING_SUPPLEMENT_RELATION')
    result = []
    for o in package['objectives']:
        kinds = {k: sorted(a for a, pred, b in edges if pred == 'targetsObjective'
                          and b == o['id'] and nodes[a]['kind'] == k)
                 for k in ['block', 'question', 'flashcard', 'practice']}
        explanations = sorted({b for a, pred, b in edges if pred == 'hasExplanation'
                               and a in kinds['question'] and nodes[b]['kind'] == 'explanation'})
        require(all(kinds.values()) and explanations, 'SELECT_OBJECTIVE_PATH_GAP')
        result.append({'programmeId': PROGRAMME, 'packageId': package['packageId'],
                       'objectiveId': o['id'], 'objectiveCode': o['code'], **kinds,
                       'explanationViaQuestion': explanations})
    require(len(result) == 4, 'SELECT_OBJECTIVE_COUNT')
    return result


def model(root):
    root = Path(root).resolve()
    nav = read(root, NAV)
    require(nav == six_model(root), 'PRESERVED_NAVIGATION_DRIFT')
    table, supplement, join, values, review = [read(root, p) for p in [TABLE, SELECT, JOIN, VALUES, REVIEW]]
    for d in [table, supplement, join, review]:
        held(d)
    require(table['programme'] == supplement['programme'] == review['programme'], 'SQL_AUDIENCE_DRIFT')
    require(table['programme']['id'] == PROGRAMME
            and table['programme']['bindingKind'] == 'EDITORIAL_AUDIENCE_ONLY'
            and table['programme']['officialCriterionVersion'] is None, 'OFFICIAL_SCOPE_INFERENCE')
    require(join['audienceProposal'] == {'programmeId': PROGRAMME,
            'kind': 'EDITORIAL_COMPANION_READING_NOT_OFFICIAL_COVERAGE', 'state': 'PROPOSED'},
            'JOIN_OWNERSHIP_INFERENCE')

    # Register definitions, not every repeated reference/projection of an ID.
    occurrences = {}
    for row in nav['programmes']:
        for declaration in row['repositoryPackages']:
            p = read(root, declaration['path'])
            for entity in p['entities']:
                require(entity['id'] not in occurrences, 'DUPLICATE_PACKAGE_ID')
                occurrences[entity['id']] = [{'scope': 'INDEPENDENT_PACKAGE',
                    'sourcePath': declaration['path'], 'programmeId': row['programmeId']}]
    require(len(occurrences) == 226, 'PACKAGE_ID_COUNT')
    for entity in supplement['entities']:
        require(entity['id'] not in occurrences, 'SUPPLEMENT_ID_COLLISION')
        occurrences[entity['id']] = [{'scope': 'SELECT_SUPPLEMENT', 'sourcePath': SELECT,
                                      'programmeId': PROGRAMME}]
    require(len(occurrences) == 263, 'SUPPLEMENT_ID_COUNT')
    ids = join['preservedEditorialIds']
    require(len(ids) == len(set(ids)) == 22, 'DUPLICATE_JOIN_ID')
    reused = sorted(set(ids) & set(occurrences))
    require(reused == [REUSED_SCOPE_ID], 'UNEXPECTED_CROSS_SCOPE_ID_COLLISION')
    original = next(r['value'] for r in values['records'] if r['value']['id'] == REUSED_SCOPE_ID)
    reused_concept = next(c for c in nav['swConceptReuse'] if c['editorialId'] == REUSED_SCOPE_ID)
    require(original['definition'] == reused_concept['definitionKo']
            and original['prefLabel']['value'] == reused_concept['labelKo']
            and original['code'] == reused_concept['code'], 'REUSED_DEFINITION_DRIFT')
    for identifier in ids:
        occurrences.setdefault(identifier, []).append({'scope': 'JOIN_SOURCE_REFERENCE',
            'sourcePath': VALUES, 'programmeId': None})
    require(len(occurrences) == 284, 'SCOPED_UNIQUE_ID_COUNT')

    records = {r['id']: r for r in review['sourceRecords']}
    require(len(records) == len(review['sourceRecords']) == 14, 'DUPLICATE_REVIEW_SOURCE_ID')
    for r in records.values():
        require(r['id'] in occurrences, 'REVIEW_SOURCE_NOT_IN_SCOPED_REGISTRY')
        require(r['programmeId'] == (None if r['sourcePath'] == VALUES else PROGRAMME),
                'REVIEW_SOURCE_OWNERSHIP_INFERENCE')
    candidates = review['candidates']
    candidate_ids = [c['id'] for c in candidates]
    require(len(candidate_ids) == len(set(candidate_ids)) == 10
            and not set(candidate_ids) & set(occurrences), 'DUPLICATE_COMPARISON_ID')
    refs = []
    for i, c in enumerate(candidates):
        held(c)
        require(c['state'] == 'PROPOSED' and c['canonicalRelationId'] is None
                and c['semanticEquivalenceApproved'] is False
                and c['reviewer'] is None and c['decision'] is None, 'CANDIDATE_APPROVAL_ESCALATION')
        require(c['source'] in records and c['target'] in records, 'DANGLING_BOUNDARY_REFERENCE')
        require(records[c['target']]['kind'] == 'concept'
                and records[c['source']]['kind'] == ('objective' if c['code'] == 'R10' else 'concept'),
                'BOUNDARY_KIND_DRIFT')
        refs.append({'id': c['id'], 'code': c['code'], 'sourcePath': REVIEW,
                     'sourcePointer': '/candidates/' + str(i), 'source': c['source'], 'target': c['target'],
                     'candidateKind': c['candidateKind'], 'sourceKind': records[c['source']]['kind'],
                     'targetKind': records[c['target']]['kind'], 'state': 'PROPOSED',
                     'canonicalRelationId': None, 'semanticEquivalenceApproved': False,
                     'sourceProgrammeId': records[c['source']]['programmeId'],
                     'targetProgrammeId': records[c['target']]['programmeId']})
    require({c['code'] for c in candidates} == {f'R{i:02}' for i in range(1, 11)}, 'BOUNDARY_COVERAGE')
    reading = values['records'][0]['value']
    sql = [
        {'order': 1, 'titleKo': '테이블·키', 'scope': 'EXISTING_PACKAGE',
         'path': (Path(TABLE).parent / 'lesson.ko.md').as_posix(), 'editorialId': table['packageId'],
         'objectiveIds': [o['id'] for o in table['objectives']], 'programmeId': PROGRAMME,
         'bindingKind': 'EDITORIAL_AUDIENCE_ONLY', 'objectiveTreatment': 'ALREADY_IN_PRESERVED_24'},
        {'order': 2, 'titleKo': 'SELECT 보충', 'scope': 'EXISTING_SUPPLEMENT',
         'path': (Path(SELECT).parent / 'lesson.ko.md').as_posix(), 'editorialId': supplement['packageId'],
         'objectiveIds': [o['id'] for o in supplement['objectives']], 'programmeId': PROGRAMME,
         'bindingKind': 'EDITORIAL_AUDIENCE_ONLY', 'objectiveTreatment': 'FOUR_SEPARATE_SUPPLEMENT_PATHS'},
        {'order': 3, 'titleKo': '기존 JOIN 읽기', 'scope': 'REUSED_HANDBOOK_READING',
         'path': 'content/reused/handbook-v47/sql-join/reader.ko.md', 'editorialId': reading['id'],
         'objectiveIds': reading['objectiveIds'], 'programmeId': None,
         'bindingKind': 'EDITORIAL_COMPANION_READING_NOT_OFFICIAL_COVERAGE',
         'objectiveTreatment': 'TWO_SOURCE_REFERENCES_NOT_COMPLETE_PACKAGE_PATHS'}]
    existing_table_paths = [p for p in nav['objectivePaths'] if p['programmeId'] == PROGRAMME]
    require({p['objectiveId'] for p in existing_table_paths} == set(sql[0]['objectiveIds'])
            and len(existing_table_paths) == 5, 'TABLE_OBJECTIVE_PATH_DRIFT')
    return {'format': 'securitylearning.six-package-sql-integration', 'formatRevision': 1,
        'schemaStatus': 'PROPOSED_EDITORIAL_NAVIGATION_NOT_RUNTIME_DTO', 'ancestor': ANCESTOR,
        'sourceHeads': HEADS, 'preservedCounts': copy.deepcopy(nav['counts']),
        'additionalScopes': {'selectSupplementEntities': 37, 'selectInternalRelations': 111,
            'selectObjectivePaths': 4, 'joinReusedIds': 22, 'joinDeclaredReferences': 33,
            'joinObjectiveReferences': 2, 'boundaryCandidateReferences': 10,
            'boundaryConceptToConcept': 9, 'boundaryObjectiveToConcept': 1,
            'knownCrossScopeReusedIds': 1, 'scopedUniqueDefinitionIds': 284,
            'newAuthoredQuestions': 0, 'newConceptDefinitions': 0,
            'newSemanticCandidates': 0, 'newCanonicalRelations': 0},
        'countingBoundary': '284 IS ONLY THE UNION OF 226 PACKAGE IDS, 37 SUPPLEMENT IDS AND 22 JOIN IDS MINUS ONE REUSED ID; NOT A WHOLE-REPOSITORY TOTAL. COMPARISON REFERENCES DO NOT ADD DEFINITIONS OR INTERNAL RELATIONS.',
        'packageObjectivePaths': copy.deepcopy(nav['objectivePaths']),
        'sqlSequence': sql, 'sequenceMeaning': 'EDITORIAL_READING_ORDER_NOT_OFFICIAL_PREREQUISITE',
        'selectObjectivePaths': objective_paths(supplement), 'boundaryCandidateRefs': refs,
        'knownReuse': [{'id': REUSED_SCOPE_ID, 'code': 'S-EVIDENCE-SCOPE',
            'definitionKo': original['definition'], 'occurrences': occurrences[REUSED_SCOPE_ID],
            'treatment': 'PRESERVE_ONE_EDITORIAL_ID_AND_DEFINITION_WITH_SEPARATE_CONTEXTS_NO_OWNERSHIP_TRANSFER'}],
        'preservedHolds': {'sourceUnitDifferences': 6, 'originalFixtureBytesAvailable': False,
            'displaySqlMatchesDeclaredShaCount': 0, 'displaySqlTotal': 6,
            'countVersusAffectedRows': 'HOLD_PRESERVE_R09_SJQ04_REFERENCE',
            'originalTA07ExecutionState': 'NOT_RUN', 'concurrencyAndCache': 'NOT_RUN'},
        'canonicalWrites': 0, 'learnerEvidenceWrites': 0, 'officialMappings': [],
        'reviewer': None, 'decision': None, 'semanticEquivalenceApproved': False,
        'officialMappingApproval': 'HOLD', 'expertApproval': 'HOLD', 'rightsStatus': 'UNKNOWN',
        'publicationDecision': 'HOLD', 'publishable': False}


def render(data):
    lines = ['# 6패키지 + SQL 읽기 통합 후보', '',
        '2026-10-26 Asia/Seoul · PR #123과 #125 고정 HEAD의 별도 통합 후보 · 공개 HOLD', '',
        '[6패키지 기존 탐색](../../bridges/handbook-v47/PACKAGES_V6.ko.md) · '
        '[24개 목표 경로와 통합 색인](index.json) · [누적 변경·의존성](lineage.json) · [검증 기록](validation.json)', '',
        '6패키지의 226개 편집 엔티티·726개 내부 관계·24개 학습목표 경로를 그대로 보존했다. '
        '테이블·키의 5개 목표는 이미 그 24개에 포함된다. SELECT 보충 37엔티티·111관계·4목표 경로, '
        'JOIN 22개 기존 ID·33개 선언 참조·2개 원래 목표 참조와 경계 후보10건은 별도 집계다. '
        '24+4+2를 30개 완성 패키지 경로로 표시하지 않는다. 신규 원고·문항·개념 정의·의미 후보 집필은0이다.', '',
        '## SQL 읽는 순서', '', '| 순서 | 읽기 | 목표 처리 |', '| --- | --- | --- |']
    treatments = ['기존24개 중5개, 중복 합산 없음', '보충4개 경로, 패키지 수 증가 없음', '기존2개 목표 참조, 완전한 패키지 경로로 간주하지 않음']
    for stage, treatment in zip(data['sqlSequence'], treatments):
        path = Path(stage['path']).relative_to('content').as_posix()
        lines.append(f"| {stage['order']} | [{stage['titleKo']}](../../{path}) | {treatment} |")
    lines += ['', '이는 편집 읽기 순서 제안이며 공식 선수 관계나 출제범위 승인이 아니다. '
        '정보처리산업기사 대상 안내는 EDITORIAL_AUDIENCE_ONLY/COMPANION 제안이다. '
        'JOIN 원형에는 새 과정 소속을 부여하지 않았다.', '',
        '## 개념 경계10건', '',
        '[양쪽 원형 정의·근거·유지할 구분](../../reviews/industrial-three-reading-concepts-20261025/handoff.ko.md) · '
        '[학습자용 읽기 V3](../../INFO_PROCESS_INDUSTRIAL_READING_PATH_20261025_V3.md)', '',
        '| 후보 | 분류 | 원형 종류 |', '| --- | --- | --- |']
    for c in data['boundaryCandidateRefs']:
        lines.append(f"| {c['code']} | {c['candidateKind']} | {c['sourceKind']} → {c['targetKind']} |")
    lines += ['', '공통 핵심2·사례 적용1·과정 맥락1·구분 필요5·검증 범위 지원1이다. '
        'R10은 목표→개념이며 개념 동일성 후보로 집계하지 않는다. 모두 기존 PROPOSED 후보를 참조한다. '
        'R09의 SJQ04→S-DB-ROWCOUNT 원래 포인터·질문·답·해설을 보존하며 COUNT 집계와 처리/영향 행 수를 자동 통합하지 않는다.', '',
        '## ID 재사용과 소속 경계', '',
        '`S-EVIDENCE-SCOPE`는 SW TA07과 JOIN이 공유하는 기존 편집 ID/정의다. '
        '226+37+22의 범위에서 한 번 중복되므로 고유 정의 ID는284개다. '
        '이는 해당 세 집합만의 합집합이며 저장소 전체 고유 자산 수가 아니다. '
        '검토표 sourceRecords·후보 참조를 새 정의로 재집계하지 않는다. '
        'SW 패키지의 독자 문맥과 JOIN 원래 단원 문맥을 구별하고 과정 소속을 전파하지 않는다.', '',
        '## 검증과 미확정 사항', '',
        '공통 조상 6d436e3부터 #123은 #121→#123의34개 추가, #125는 #119→#122→#125의68개 추가다. '
        '누적 변경 경로 교집합0·변경/삭제0, 양쪽 원형1080개 파일의 바이트를 보존한다. '
        '기존 schema/catalogue/lock/검증기와 입력 핀·과거 결과는 수정하지 않았다. '
        '기존 V5의5패키지/196엔티티/607관계는 그 시점의 고정 집계이며 V6/통합 집계와 구분한다.', '',
        'JOIN 원고/문항의 단원 차이6건, 원본 fixture 바이트 미확보, 표시 SQL SHA와 선언값0/6일치를 HOLD로 보존했다. '
        'TA07 원본 NOT_RUN·동시 철회/캐시 NOT_RUN도 유지한다. '
        '새 통합 검증과 이번에 다시 실행한 보존 회귀 결과는 validation.json/로그에 기록하며 이전 PR의 PASS와 구별한다. '
        '원격 CI는 별도 관찰한다. 미실행 검사를 PASS로 표시하지 않는다.', '',
        '재현: `python scripts/six_package_sql_integration.py` 및 '
        '`python -m unittest discover -s tests -p test_six_package_sql_integration.py -v`.', '',
        'canonical/학습 evidence 쓰기0·semanticEquivalenceApproved=false·officialMappings=[]·검토자/판정 null·'
        '공식 매핑/전문가/권리 확인/공개 HOLD·rightsStatus=UNKNOWN·publishable=false. '
        '운영 DB·main 병합·배포·콘텐츠 공개는 수행하지 않는다.', '']
    return '\n'.join(lines)


def validate(root):
    root = Path(root).resolve()
    manifest_raw = local(root, DIRECTORY / 'inputs.json').read_bytes()
    require(digest(manifest_raw) == INPUT_SHA256, 'INTEGRATION_INPUT_MANIFEST_CHANGED')
    manifest = strict(manifest_raw.decode())
    require(manifest['ancestor'] == ANCESTOR and manifest['sourceHeads'] == HEADS, 'LINEAGE_DRIFT')
    seen = set()
    for e in manifest['files']:
        require(e['path'] not in seen, 'DUPLICATE_INPUT_PIN')
        seen.add(e['path'])
        raw = local(root, e['path']).read_bytes()
        require(digest(raw) == e['sha256'] and blob(raw) == e['gitBlobSha'], 'PRESERVED_INPUT_CHANGED:' + e['path'])
    require(len(seen) == 1080, 'PRESERVATION_COVERAGE')
    require(sum(e['inAncestor'] for e in manifest['files']) == 978
            and sum(e['inPr123'] for e in manifest['files']) == 1012
            and sum(e['inPr125'] for e in manifest['files']) == 1046, 'SOURCE_TREE_COVERAGE')
    lineage = read(root, DIRECTORY / 'lineage.json')
    require(lineage['ancestor'] == ANCESTOR and lineage['counts'] == {
        'ancestorBlobs': 978, 'pr123Blobs': 1012, 'pr125Blobs': 1046,
        'pr123AddedFromAncestor': 34, 'pr125AddedFromAncestor': 68,
        'unionBlobs': 1080, 'overlappingDeltaPaths': 0, 'differentSamePathBlobs': 0}, 'LINEAGE_COUNTS_DRIFT')
    expected, actual = model(root), read(root, DIRECTORY / 'index.json')
    schema = read(root, DIRECTORY / 'integration.schema.json')
    versions = dependencies()
    from jsonschema import Draft202012Validator
    from referencing import Registry
    reject_external_refs(schema)
    Draft202012Validator.check_schema(schema)
    errors = list(Draft202012Validator(schema, registry=Registry(retrieve=deny_retrieval)).iter_errors(actual))
    require(not errors, 'INTEGRATION_SCHEMA_INVALID')
    require(actual == expected, 'INTEGRATION_INDEX_DRIFT')
    require(local(root, DIRECTORY / 'README.ko.md').read_text() == render(expected), 'INTEGRATION_RENDER_DRIFT')
    checker = Checker(root)
    page = local(root, DIRECTORY / 'README.ko.md')
    for ref in markdown_links(page.read_text()):
        checker.local(page.parent, ref, page, 'integration-link')
    require(not checker.errors, 'INTEGRATION_LOCAL_LINK_FAILURE:' + str(checker.errors))
    for e in manifest['files']:
        require(digest(local(root, e['path']).read_bytes()) == e['sha256'], 'INPUT_CHANGED_DURING_INTEGRATION')
    return {'status': 'PASS', 'scope': 'PINNED_COMBINED_TREE_NAVIGATION_SCHEMA_AND_ID_GUARDS_ONLY',
        'sourceHeads': HEADS, 'preservedSourceFiles': 1080, 'preservedPackageObjectivePaths': 24,
        'separateSelectObjectivePaths': 4, 'joinObjectiveReferencesOnly': 2,
        'boundaryCandidateReferences': 10, 'scopedUniqueDefinitionIds': 284, 'knownReusedIds': 1,
        'schemaDocuments': 1, 'localLinksChecked': len(markdown_links(page.read_text())),
        'dependencies': versions, 'newTeachingExecutions': 0, 'canonicalWrites': 0,
        'learnerEvidenceWrites': 0, 'remoteCI': 'NOT_RUN', 'productTests': 'NOT_RUN',
        'officialMappingApproval': 'HOLD', 'semanticApproval': 'HOLD',
        'rightsStatus': 'UNKNOWN', 'publicationDecision': 'HOLD', 'publishable': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        result = validate(args.root)
        code = 0
    except Exception as exc:
        result = {'status': 'FAIL', 'errorType': type(exc).__name__, 'error': str(exc), 'publishable': False}
        code = 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(code)
