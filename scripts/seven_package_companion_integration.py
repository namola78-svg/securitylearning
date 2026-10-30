"""Read-only successor navigation preserving the PR129 integration and three companions."""
from pathlib import Path
import argparse
import copy
import json

import six_package_sql_integration as prior
from sw_upload_metadata_review import validate_package as td_package, objective_paths as td_paths
from content_schema_validation import dependencies, reject_external_refs, deny_retrieval
from content_integrity import Checker, markdown_links

DIRECTORY = Path('content/integrations/seven-package-companions-20261026')
V7 = 'content/bridges/handbook-v47/package-extension-v7.json'
TD = 'content/drafts/sw-weakness/upload-metadata/learning-package.json'
OS = 'content/drafts/info-process-industrial-engineer/process-basics/learning-supplement.json'
CONTEXT = 'content/drafts/info-process-industrial-engineer/process-basics/concept-connections.json'
WORKBOOK = 'content/drafts/sw-weakness/object-authorization/report-workbook/worksheet.json'
INPUT_SHA256 = 'ef77c0e127960c7988dd1f2ada5ba9690f68415683b9bc42f60b0e5aadb75e26'
HEADS = {'pr129': '461b94a5bbb1d7aa52f1213f36d6a4e3971b8cb7',
         'pr126': 'f96de98b0b0a9d58f7ad41807ad890386089a5b6',
         'pr127': 'e5f66f17749bc5b220d89b4deb9d1fd0cfc9864e',
         'pr128': '49647b4bc4be84bfb191983bd942d5b3ba967ce7'}

require, read, local = prior.require, prior.read, prior.local


def model(root):
    root = Path(root).resolve()
    old = prior.model(root)
    nav, td, os, workbook, context = [read(root, p) for p in [V7, TD, OS, WORKBOOK, CONTEXT]]
    for d in [nav, td, os, workbook, context]:
        prior.held(d)
    td_package(root, td)  # Schema and source fidelity only; no subprocess/model execution.
    require(nav['objectivePaths'] == old['packageObjectivePaths'] + td_paths(td), 'V7_PATH_PREFIX_DRIFT')
    require(len(nav['objectivePaths']) == 26, 'V7_OBJECTIVE_COUNT')
    require(os['programme']['id'] == prior.PROGRAMME and os['programme']['type'] == 'credential'
            and os['programme']['bindingKind'] == 'EDITORIAL_AUDIENCE_ONLY'
            and os['programme']['officialCriterionVersion'] is None, 'OS_PROGRAMME_INFERENCE')
    require(workbook['programmeId'] == 'prog:sw_weakness_diagnostician'
            and workbook['programmeType'] == 'program', 'WORKBOOK_PROGRAMME_TYPE')
    require(workbook['learnerState'] == workbook['learnerCompletion'] == 'NOT_OBSERVED'
            and workbook['score'] is None and workbook['scored'] is False
            and workbook['automaticGrading'] is False, 'WORKBOOK_FAKE_ATTAINMENT')
    require(all(s['learnerAnswer'] is None and s['learnerState'] == 'NOT_OBSERVED'
                for s in workbook['sections']), 'WORKBOOK_ANSWER_INVENTED')

    registry = set()
    package_rows, entities, relations = [], 0, 0
    for row in nav['programmes']:
        require(row['type'] == ('program' if row['programmeId'].startswith('prog:') else 'credential'),
                'PROGRAMME_RECLASSIFIED')
        for declaration in row['repositoryPackages']:
            p = read(root, declaration['path'])
            ids = [e['id'] for e in p['entities']]
            require(len(ids) == len(set(ids)) and not registry.intersection(ids), 'PACKAGE_ID_COLLISION')
            require(p['programme']['id'] == row['programmeId'], 'PACKAGE_OWNERSHIP_INFERENCE')
            require(prior.blob(local(root, declaration['path']).read_bytes()) == declaration['gitBlobSha'],
                    'PACKAGE_BLOB_DRIFT')
            prior.held(p)
            registry.update(ids)
            entities += len(ids)
            relations += len(p['relations'])
            package_rows.append({'programmeId': row['programmeId'], 'packageId': p['packageId'],
                                 'path': declaration['path']})
    covered = len({r['programmeId'] for r in package_rows})
    require(len(nav['programmes']) == 7 and len(package_rows) == 7 and covered == 6
            and entities == len(registry) == 250 and relations == 816, 'PACKAGE_TOTAL_DRIFT')
    for name, value in [('independentPackages', 7), ('packageEntities', 250),
                        ('packageInternalRelations', 816), ('packageObjectivePaths', 26),
                        ('completedProgrammes', 0)]:
        require(nav['counts'][name] == value, 'V7_COUNT_DRIFT:' + name)
    select = read(root, prior.SELECT)
    for companion in [select, os]:
        ids = [e['id'] for e in companion['entities']]
        require(len(ids) == len(set(ids)) and not registry.intersection(ids), 'COMPANION_ID_COLLISION')
        registry.update(ids)
    join = read(root, prior.JOIN)
    require(set(join['preservedEditorialIds']) & registry == {prior.REUSED_SCOPE_ID}, 'UNEXPECTED_REUSED_ID')
    registry.update(join['preservedEditorialIds'])
    require(len(registry) == 346, 'SCOPED_ID_COUNT')
    ta_paths = [p for p in old['packageObjectivePaths'] if p['programmeId'] == workbook['programmeId']]
    require(len(workbook['sections']) == 3
            and {p['objectiveId'] for p in ta_paths} == {s['objectiveId'] for s in workbook['sections']}
            and workbook['exerciseId'] in registry, 'WORKBOOK_TRACE_DRIFT')
    binding = {'path': WORKBOOK, 'readerPath': (Path(WORKBOOK).parent / 'workbook.ko.md').as_posix(),
               'programmeId': workbook['programmeId'], 'exerciseId': workbook['exerciseId'],
               'objectiveIds': [s['objectiveId'] for s in workbook['sections']],
               'questionIds': [s['questionId'] for s in workbook['sections']],
               'objectiveCountTreatment': 'REUSES_THREE_OF_26_NOT_NEW_OBJECTIVES',
               'newGraphEntityIds': 0, 'learnerState': 'NOT_OBSERVED', 'score': None,
               'automaticGrading': False}
    require(all(i in registry for i in binding['objectiveIds'] + binding['questionIds']), 'DANGLING_WORKBOOK_ID')
    refs = []
    for i, c in enumerate(context['connections']):
        require(c['state'] == 'PROPOSED' and c['canonicalRelationId'] is None
                and c['officialMapping'] is False, 'CONTEXT_APPROVAL_ESCALATION')
        refs.append({'sourcePath': CONTEXT, 'sourcePointer': '/connections/' + str(i),
                     **copy.deepcopy(c)})
    require(len(refs) == 4, 'OS_CONTEXT_COUNT')
    return {'format': 'securitylearning.seven-package-companion-integration', 'formatRevision': 1,
        'schemaStatus': 'PROPOSED_EDITORIAL_NAVIGATION_NOT_RUNTIME_DTO', 'sourceHeads': HEADS,
        'counts': {'programmes': 7, 'credentials': 6, 'programs': 1, 'independentPackages': 7,
            'programmesWithPackages': 6, 'completedProgrammes': 0, 'packageEntities': 250,
            'packageInternalRelations': 816, 'packageObjectivePaths': 26,
            'selectSupplementEntities': 37, 'selectInternalRelations': 111, 'selectObjectivePaths': 4,
            'osSupplementEntities': 38, 'osInternalRelations': 120, 'osObjectivePaths': 4,
            'joinReusedIds': 22, 'joinDeclaredReferences': 33, 'joinObjectiveReferencesOnly': 2,
            'sqlBoundaryCandidateReferences': 10, 'osContextCandidateReferences': 4,
            'workbookNewGraphEntityIds': 0, 'scopedUniqueEditorialIds': 346},
        'countingBoundary': '250+37+38+22-1=346 scoped unique editorial IDs, not whole repository assets. Package/companion/reference paths and comparison sets are separate. Workbook reuses existing IDs.',
        'packages': package_rows, 'packageObjectivePaths': copy.deepcopy(nav['objectivePaths']),
        'prior24PackageObjectivePaths': copy.deepcopy(old['packageObjectivePaths']),
        'selectObjectivePaths': copy.deepcopy(old['selectObjectivePaths']),
        'osObjectivePaths': prior.objective_paths(os),
        'sqlSequence': copy.deepcopy(old['sqlSequence']),
        'osReading': {'path': (Path(OS).parent / 'lesson.ko.md').as_posix(),
                      'programmeId': prior.PROGRAMME, 'bindingKind': 'EDITORIAL_AUDIENCE_ONLY',
                      'sequenceStatus': 'PARALLEL_COMPANION_NOT_SQL_PREREQUISITE'},
        'workbook': binding, 'sqlBoundaryCandidateRefs': copy.deepcopy(old['boundaryCandidateRefs']),
        'osContextCandidateRefs': refs, 'knownReuse': copy.deepcopy(old['knownReuse']),
        'preservedHolds': {**copy.deepcopy(old['preservedHolds']),
            'TD07OriginalCaseExecutionState': 'AUTHOR_EXPECTATION_NOT_EXECUTED',
            'TD07ActualFileContentSafety': 'NOT_RUN', 'TD07ActualUploadAuthorization': 'NOT_RUN',
            'actualKernelStates': 'NOT_RUN', 'learnerAchievement': 'NOT_OBSERVED'},
        'canonicalWrites': 0, 'learnerEvidenceWrites': 0, 'officialMappings': [], 'reviewer': None,
        'decision': None, 'semanticEquivalenceApproved': False, 'expertApproval': 'HOLD',
        'rightsStatus': 'UNKNOWN', 'publicationDecision': 'HOLD', 'publishable': False}


def render(d):
    return '\n'.join(['# 7패키지와 보충 자료 통합 읽기', '',
        '2026-10-26 Asia/Seoul · #129 보존 + #126/#127/#128 연결 · 공개 HOLD', '',
        '[기존 통합 안내](../six-package-sql-20261026/README.ko.md) · [현재 색인](index.json) · [누적 비교](lineage.json) · [이번 검증](validation.json)', '',
        '7개 과정 중6개 과정에7개 독립 패키지가 있다. SW는 TA07/TD07 두 패키지이며 program이다. '
        '정보처리기사의17개 후보 모듈과 전체 완성 과정0을 유지한다.', '',
        '| 자료 | 편집 집계 | 목표 처리 |', '| --- | --- | --- |',
        '| 7패키지 | 250엔티티 / 816내부 관계 | 기존24 + TD07 2 = 26경로 |',
        '| SELECT 보충 | 37엔티티 / 111관계 | 별도4경로 |',
        '| 프로세스 기초 보충 | 38엔티티 / 120관계 | 별도4경로 |',
        '| JOIN 재사용 | 22기존 ID / 33선언 참조 | 원래2목표 참조 |',
        '| TA07 보고서 워크북 | 새 그래프 ID 0 | 기존3목표/실습 재사용 |', '',
        'SQL 읽기 순서는 [테이블·키](../../drafts/info-process-industrial-engineer/tables-keys/lesson.ko.md) → '
        '[SELECT](../../drafts/info-process-industrial-engineer/tables-keys/select-reading/lesson.ko.md) → '
        '[JOIN](../../reused/handbook-v47/sql-join/reader.ko.md)이다. '
        '[프로세스 기초](../../drafts/info-process-industrial-engineer/process-basics/lesson.ko.md)는 병렬 보충 자료이며 SQL의 공식 선수/후속 관계가 아니다.', '',
        'SW는 [TA07](../../drafts/sw-weakness/object-authorization/lesson.ko.md)의 인증/객체 인가를 읽고 '
        '[빈 보고서/편집 예시](../../drafts/sw-weakness/object-authorization/report-workbook/workbook.ko.md)를 사용할 수 있다. '
        '[TD07](../../drafts/sw-weakness/upload-metadata/lesson.ko.md)은 메타데이터 계약을 다룬다. '
        '메타데이터 허용을 파일 내용 안전이나 업로드 인가로 바꾸지 않는다. TA07 read 인가를 업로드 인가에 전용하지 않는다.', '',
        '워크북의 답안/관찰/점수는 미기록·NOT_OBSERVED다. 완성 예시는 학습자 실행이나 성취가 아니다. '
        '프로세스 실습의 실제 자식 PID/종료 관찰과 자체 상태 모형을 구분하며, 실제 커널 상태나 스케줄러 관찰을 주장하지 않는다.', '',
        'SQL 경계10건과 OS 문맥4건은 별도 PROPOSED 참조 집합이다. 목표/개념 종류·단원/과정 문맥을 보존한다. '
        'S-EVIDENCE-SCOPE 재사용1건을 한 번만 세어 해당 범위의 고유 편집 ID는346개다. '
        '저장소 전체 자산 수나 승인 개념 수가 아니다. 새 통합의 신규 원고·문항·의미 후보·학습자 성취 기록은0이다.', '',
        '기존 V6/V7/PR129 색인·schema·lock·검증기·원형·과거 결과1179파일을 보존한다. '
        '이번 결합 검사와 과거775회귀 결과는 구분한다. 미실행 원격/제품 검사는 PASS로 표시하지 않는다.', '',
        'canonical/학습 evidence 쓰기0·officialMappings=[]·검토자/판정 null·의미/공식 범위/전문가/권리 확인/공개 HOLD·publishable=false.', ''])


def validate(root):
    root = Path(root).resolve()
    raw = local(root, DIRECTORY / 'inputs.json').read_bytes()
    require(prior.digest(raw) == INPUT_SHA256, 'INPUT_MANIFEST_CHANGED')
    pins = prior.strict(raw.decode())
    require(pins['heads'] == HEADS and len(pins['files']) == 1179, 'SOURCE_HEAD_COVERAGE')
    require(len({p['path'] for p in pins['files']}) == 1179, 'DUPLICATE_SOURCE_PIN')
    for p in pins['files']:
        b = local(root, p['path']).read_bytes()
        require(prior.blob(b) == p['gitBlobSha'] and prior.digest(b) == p['sha256'], 'PRESERVED_SOURCE_CHANGED:' + p['path'])
    expected, actual = model(root), read(root, DIRECTORY / 'index.json')
    schema = read(root, DIRECTORY / 'integration.schema.json')
    versions = dependencies()
    from jsonschema import Draft202012Validator
    from referencing import Registry
    reject_external_refs(schema)
    Draft202012Validator.check_schema(schema)
    require(not list(Draft202012Validator(schema, registry=Registry(retrieve=deny_retrieval)).iter_errors(actual)), 'SCHEMA_INVALID')
    require(actual == expected, 'INDEX_DRIFT')
    page = local(root, DIRECTORY / 'README.ko.md')
    require(page.read_text() == render(expected), 'READER_DRIFT')
    checker = Checker(root)
    for link in markdown_links(page.read_text()):
        checker.local(page.parent, link, page, 'seven-package-companion-link')
    require(not checker.errors, 'LOCAL_LINK_FAILURE:' + str(checker.errors))
    for p in pins['files']:
        require(prior.digest(local(root, p['path']).read_bytes()) == p['sha256'], 'SOURCE_CHANGED_DURING_VALIDATION')
    return {'status': 'PASS', 'scope': 'READ_ONLY_COMPANION_NAVIGATION_SCHEMA_ID_AND_COUNT_GUARDS',
        'sourceHeads': HEADS, 'preservedSourceFiles': 1179, 'counts': actual['counts'],
        'schemaDocuments': 1, 'dependencies': versions, 'localLinksChecked': len(markdown_links(page.read_text())),
        'newTeachingExecutions': 0, 'canonicalWrites': 0, 'learnerEvidenceWrites': 0,
        'remoteCI': 'NOT_RUN', 'productTests': 'NOT_RUN', 'semanticApproval': 'HOLD',
        'officialMappingApproval': 'HOLD', 'rightsStatus': 'UNKNOWN', 'publicationDecision': 'HOLD', 'publishable': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        result, code = validate(args.root), 0
    except Exception as exc:
        result, code = {'status': 'FAIL', 'error': str(exc), 'publishable': False}, 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(code)
