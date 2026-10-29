"""Read-only editorial navigation over pinned PR131 and PR134; no canonical projection."""
from pathlib import Path
import argparse
import copy
import json

import seven_package_companion_integration as previous
from content_integrity import pointer, Checker, markdown_links
from content_schema_validation import dependencies, reject_external_refs, deny_retrieval

prior = previous.prior
require, read, local = prior.require, prior.read, prior.local
DIRECTORY = Path('content/integrations/scheduling-navigation-20261027')
SCHEDULE = 'content/drafts/info-process-industrial-engineer/scheduling-basics/learning-supplement.json'
PROCESS = str(previous.OS)
CONTEXT = Path(SCHEDULE).with_name('concept-connections.json').as_posix()
REVIEW = Path(SCHEDULE).with_name('source-review.json').as_posix()
HEADS = {'pr131': '63ecedbfc3f2c35533f157feeb0a8e173929052f',
         'pr134': 'f5d920a288fbc645a71acda7daa27aed4d4387cc',
         'pr127': 'e5f66f17749bc5b220d89b4deb9d1fd0cfc9864e'}
INPUT_SHA256 = 'f3c26a706fd68a8f50346d4ff2e5d7df35cbafcff89d31bddca1011f332bfa13'
BOUNDARIES = [
    ('concept', 'VIRTUAL_JOB_NOT_OBSERVED_PID', '가상 작업 이름·알려진 CPU 요구량은 실제 자식 PID·실측 사용량이 아니다.'),
    ('objective', 'FIFO_NOT_CPU_POLICY_IDENTITY', 'C06의 FIFO 설명 목표는 자료구조의 삽입·제거 순서다. FCFS의 실행 선택·완료와 RR의 퀀텀/재삽입 규칙이나 실제 커널 정책을 승인하지 않는다.'),
    ('objective', 'DIFFERENT_MEASUREMENT_BOUNDARY', 'C01 LO4는 가상 자료의 평균·최근접 순위 p95·오류율 계산이다. API/DB/화면의 측정 조건을 구분하는 목표이며 실제 측정 완료 증거가 아니다. 첫 CPU 실행-도착의 가상 응답시간과 합치지 않는다.'),
    ('concept', 'SHARED_PRACTICE_NOT_EQUIVALENCE', '확인한 계산과 미관찰 주장을 구분하는 공통 편집 관점 후보다. 정의·적용 범위의 동일성이나 canonical 승인을 뜻하지 않는다.')]


def graph(package):
    prior.held(package)
    require(package['expertApproval'] == 'HOLD' and package['reviewer'] is None
            and package['canonicalWrites'] == package['learnerEvidenceWrites'] == 0, 'PACKAGE_APPROVAL_ESCALATION')
    nodes = {e['id']: e for e in package['entities']}
    require(len(nodes) == len(package['entities']), 'DUPLICATE_ENTITY_ID')
    for e in nodes.values():
        require(e['canonicalId'] is None and e['reviewState'] == 'PROPOSED'
                and e['rightsStatus'] == 'UNKNOWN' and e['publicationDecision'] == 'HOLD'
                and e['publishable'] is False, 'ENTITY_APPROVAL_ESCALATION')
    domains = {'targetsObjective': {'block', 'question', 'flashcard', 'practice'},
               'usesConcept': {'block', 'question', 'flashcard', 'practice'},
               'usesEvidence': {'block', 'question', 'practice'},
               'hasExplanation': {'question'}, 'citesPrimarySource': {'block'}}
    ranges = {'targetsObjective': 'objective', 'usesConcept': 'concept',
              'usesEvidence': 'scenario-evidence', 'hasExplanation': 'explanation',
              'citesPrimarySource': 'reference'}
    triples = set()
    for e in package['relations']:
        s, p, t = e['source'], e['predicate'], e['target']
        require(s in nodes and t in nodes and s != t, 'DANGLING_RELATION')
        require((s,p,t) not in triples, 'DUPLICATE_RELATION')
        require(e['state'] == 'PROPOSED' and e['canonicalRelationId'] is None
                and e['officialMapping'] is False, 'RELATION_APPROVAL_ESCALATION')
        if p == 'contains':
            require(nodes[s]['kind'] == 'lesson' and nodes[t]['kind'] != 'lesson', 'RELATION_DIRECTION')
        else:
            require(p in domains and nodes[s]['kind'] in domains[p]
                    and nodes[t]['kind'] == ranges[p], 'RELATION_DIRECTION')
        triples.add((s,p,t))
    require(package['counts']['entities'] == len(nodes)
            and package['counts']['relations'] == len(triples), 'GRAPH_COUNT_DRIFT')
    return nodes, triples


def model(root):
    root = Path(root).resolve()
    old = copy.deepcopy(previous.model(root))
    # Normalize only known portable path fields from the preserved model.
    for i in (0, 1):
        old['sqlSequence'][i]['path'] = old['sqlSequence'][i]['path'].replace(chr(92), '/')
    old['osReading']['path'] = old['osReading']['path'].replace(chr(92), '/')
    old['workbook']['readerPath'] = old['workbook']['readerPath'].replace(chr(92), '/')
    require(read(root, previous.DIRECTORY/'index.json') == old, 'PR131_INDEX_DRIFT')
    package, parent, context, review = [read(root,p) for p in [SCHEDULE, PROCESS, CONTEXT, REVIEW]]
    for d in [package, parent, context, review]: prior.held(d)
    nodes, triples = graph(package)
    graph(parent)
    require(package['programme'] == parent['programme'] and package['programme']['id'] == prior.PROGRAMME
            and package['programme']['bindingKind'] == 'EDITORIAL_AUDIENCE_ONLY'
            and package['programme']['officialCriterionVersion'] is None, 'PROGRAMME_OR_OFFICIAL_INFERENCE')
    binding = package['parentBinding']
    require(binding['parentCommit'] == HEADS['pr127'] and binding['parentPackageId'] == parent['packageId']
            and binding['parentPackagePath'] == PROCESS
            and binding['parentPackageSha256'] == prior.digest(local(root, PROCESS).read_bytes())
            and binding['kind'] == 'COMPANION_TOPIC_NOT_OFFICIAL_PREREQUISITE', 'PARENT_BINDING_DRIFT')
    registry = set()
    for row in old['packages']:
        ids = {e['id'] for e in read(root,row['path'])['entities']}
        require(not registry & ids, 'PACKAGE_ID_COLLISION'); registry.update(ids)
    for path in [prior.SELECT, PROCESS]:
        ids = {e['id'] for e in read(root,path)['entities']}
        require(not registry & ids, 'COMPANION_ID_COLLISION'); registry.update(ids)
    reused = set(read(root, prior.JOIN)['preservedEditorialIds'])
    require(registry & reused == {prior.REUSED_SCOPE_ID}, 'UNEXPECTED_REUSE')
    registry.update(reused)
    require(len(registry) == 346 and not registry & nodes.keys(), 'SCHEDULING_ID_COLLISION')
    registry.update(nodes)
    require(len(registry) == 384 and len(nodes) == 38 and len(triples) == 125, 'SCOPED_COUNT_DRIFT')
    objective_paths = prior.objective_paths(package)
    concept_paths = []
    for concept in package['concepts']:
        sources = sorted({s for s,p,t in triples if p == 'usesConcept' and t == concept['id']})
        evidence = []
        for s in sources:
            objectives = sorted(t for a,p,t in triples if a == s and p == 'targetsObjective')
            explanations = sorted(t for a,p,t in triples if a == s and p == 'hasExplanation')
            require(objectives and (nodes[s]['kind'] != 'question' or explanations), 'CONCEPT_LEARNING_PATH_GAP')
            evidence.append({'entityId': s, 'kind': nodes[s]['kind'],
                             'locator': copy.deepcopy(nodes[s]['locator']),
                             'objectiveIds': objectives, 'explanationIds': explanations})
        require(evidence and any(e['kind'] == 'question' for e in evidence), 'CONCEPT_QUESTION_GAP')
        concept_paths.append({'conceptId': concept['id'], 'code': concept['code'],
                              'labelKo': concept['titleKo'], 'evidence': evidence})
    candidates = []
    require(len(context['connections']) == len(review['selectedValues']) == 4, 'CONTEXT_COUNT')
    for i,(edge, target) in enumerate(zip(context['connections'],review['selectedValues'],strict=True)):
        kind, decision, rationale = BOUNDARIES[i]
        require(edge['source'] in nodes and nodes[edge['source']]['kind'] == 'concept'
                and edge['target'] == target['entityId'], 'CONTEXT_ENDPOINT')
        original = pointer(read(root,target['sourcePath']),target['sourcePointer'])
        require(original == target['value'] == pointer(review,edge['targetSnapshotPointer'])
                and original[edge['targetEntityIdField']] == edge['target']
                and prior.digest(json.dumps(original,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
                == target['valueSha256'] == edge['targetValueSha256'], 'CONTEXT_SOURCE_DRIFT')
        require(edge['predicate'] == 'relatedEditorialContext' and edge['state'] == 'PROPOSED'
                and edge['canonicalRelationId'] is None and edge['officialMapping'] is False, 'CONTEXT_ESCALATION')
        require(kind == ('objective' if edge['target'].startswith('editorial:objective:') else 'concept'), 'CONTEXT_KIND_DRIFT')
        candidates.append({'sourcePath': CONTEXT, 'sourcePointer': '/connections/'+str(i),
            'original': copy.deepcopy(edge), 'sourceKind': 'concept', 'targetKind': kind,
            'targetSourcePath': target['sourcePath'], 'targetSourcePointer': target['sourcePointer'],
            'targetIdField': target['entityIdField'], 'targetValueSha256': target['valueSha256'],
            'targetOriginal': copy.deepcopy(original), 'boundaryDecision': decision,
            'reviewRationaleKo': rationale, 'semanticEquivalenceApproved': False,
            'canonicalPredicate': None, 'reviewer': None, 'decision': None})
    return {'format': 'securitylearning.scheduling-navigation-integration', 'formatRevision': 1,
        'schemaStatus': 'PROPOSED_EDITORIAL_NAVIGATION_NOT_RUNTIME_DTO', 'sourceHeads': HEADS,
        'programmeId': prior.PROGRAMME, 'priorNavigationPath': (previous.DIRECTORY/'index.json').as_posix(),
        'counts': {**old['counts'], 'schedulingSupplementEntities':38, 'schedulingInternalRelations':125,
                   'schedulingObjectivePaths':4, 'schedulingContextCandidateReferences':4,
                   'scopedUniqueEditorialIds':384, 'newIndependentPackages':0, 'newCanonicalRelations':0},
        'countingBoundary': '346 preserved scoped editorial IDs + 38 scheduling IDs = 384. Seven independent packages and their 250 entities/816 relations/26 paths unchanged. Supplement paths and context references counted separately.',
        'preservedNavigation': copy.deepcopy(old),
        'osReadingSequence': {'kind':'EDITORIAL_READING_ORDER_NOT_PREREQUISITE_RELATION',
            'paths':[Path(PROCESS).with_name('lesson.ko.md').as_posix(),Path(SCHEDULE).with_name('lesson.ko.md').as_posix()],
            'parentBinding':copy.deepcopy(binding)},
        'schedulingPath':SCHEDULE, 'schedulingObjectivePaths':objective_paths,
        'schedulingConceptPaths':concept_paths,
        'navigationDirection':'Query incoming usesConcept for discovery, then existing outgoing targetsObjective/hasExplanation. No inverse assertions persisted.',
        'contextCandidateRefs':candidates, 'newSemanticCandidates':0,
        'canonicalWrites':0, 'learnerEvidenceWrites':0, 'officialMappings':[],
        'reviewer':None, 'decision':None, 'semanticEquivalenceApproved':False,
        'expertApproval':'HOLD', 'officialMappingApproval':'HOLD', 'canonicalApproval':'HOLD',
        'rightsStatus':'UNKNOWN', 'publicationDecision':'HOLD', 'publishable':False}


def render(d):
    lines=['# 정보처리산업기사 온톨로지 탐색 후보 — CPU 스케줄링 연결','',
        '2026-10-27 Asia/Seoul · 편집 탐색 제안 · 전문가/의미 동일성/공식 범위/canonical/권리/운영 공개 HOLD','',
        '[통합 색인](index.json) · [의존성·범위](lineage.json) · [검증 기록](validation.json) · [의미 경계 검토](semantic-review.ko.md)','',
        '[기존 7패키지 안내](../seven-package-companions-20261026/README.ko.md)의 후속 읽기 진입점이다. '
        '기존 안내와 원고는 그대로 보존한다. 새 단원은 여덟 번째 독립 패키지가 아니다.','',
        '| 범위 | 편집 집계 | 목표 경로 |','| --- | --- | --- |',
        '| 기존 독립 패키지 7개 | 250엔티티 / 816관계 | 26개 보존 |',
        '| SELECT 보충 | 37엔티티 / 111관계 | 별도 4개 |',
        '| 프로세스 기초 보충 | 38엔티티 / 120관계 | 별도 4개 |',
        '| CPU 스케줄링 보충 | 38엔티티 / 125관계 | 별도 4개 |',
        '| JOIN / 워크북 | 기존 22ID / 새 그래프 ID 0 | 기존 참조 재사용 |','',
        '7과정(credential 6/program 1), 패키지 보유 과정 6, 전체 완성 0을 유지한다. '
        '범위 내 고유 편집 ID는 346+38=384개다. 문맥 후보 4건은 125내부 관계와 별도이며 재집계·새 관계 생성이 없다.','',
        '권장 읽기: [프로세스 기초](../../drafts/info-process-industrial-engineer/process-basics/lesson.ko.md) → '
        '[CPU 스케줄링](../../drafts/info-process-industrial-engineer/scheduling-basics/lesson.ko.md) → '
        '[정답·해설](../../drafts/info-process-industrial-engineer/scheduling-basics/answers.ko.md). '
        '편집 순서이며 prerequisiteOf·broader·sameAs 선언이 아니다. SQL 경로와 병렬이다.','',
        '| 스케줄링 개념 | 문항에서 참조하는 학습목표 | 본문 진입 |','| --- | --- | --- |']
    for row in d['schedulingConceptPaths']:
        codes=sorted({p['objectiveCode'] for p in d['schedulingObjectivePaths']
            if any(p['objectiveId'] in e['objectiveIds'] for e in row['evidence'] if e['kind']=='question')})
        block=next(e for e in row['evidence'] if e['kind']=='block')
        lines.append('| '+row['code']+' '+row['labelKo']+' | '+', '.join(codes)+' | [본문](../../drafts/info-process-industrial-engineer/scheduling-basics/'+block['locator']['file']+'#'+block['locator']['fragment']+') |')
    lines += ['', '색인에는 각 개념의 원래 ID와 문항·본문·카드·실습 locator, 목표 ID, 문항의 해설 ID가 있다. '
        '탐색의 역방향 조회는 저장된 관계의 방향을 바꾸지 않는다. 경로 존재를 목표 달성·학습자 성취로 판정하지 않는다.','',
        '프로세스의 실제 자식 PID·종료 관찰과 시간값 없는 상태 모형은 가상 작업·CPU 요구량·시간표와 다르다. '
        '스케줄링 모형은 단일 CPU·입출력 없음·전환 비용0·가상 정수 시간이며 실제 커널/CPU/지연 측정이 아니다. '
        'RR의 구간 끝 도착/재삽입 규칙은 자체 교육 계약이다.','',
        '기존 문맥 후보의 방향은 스케줄링 개념 → 원래 목표/개념이다. C06 FIFO 목표와 CPU 정책, '
        'C01 가상 자료의 평균·p95·오류율 목표와 가상 첫 CPU 응답시간을 동일시하지 않는다. '
        'relatedEditorialContext는 보존한 편집 참조이며 canonical related로 변환하지 않는다.','',
        '기존 schema·검증기·원형·실행 receipt·과거 결과를 수정하지 않는다. 원형 1230파일의 Git blob SHA·SHA-256을 고정한다. '
        '새 탐색 검증은 읽기 전용이며 교육 모형을 실행하지 않는다. 실제 재실행 범위와 미실행은 validation.json에 기록한다.','',
        'canonical/학습 evidence 쓰기 0, officialMappings=[], 검토자/판정 null, publishable=false. '
        'RDF/SHACL의 운영 shapes는 고정 입력에 없으며 JSON 검사를 SHACL PASS로 부르지 않는다.','']
    return '\n'.join(lines)


def validate(root):
    root=Path(root).resolve()
    raw=local(root,DIRECTORY/'inputs.json').read_bytes()
    # Git may materialize this pinned text manifest with CRLF on Windows.
    # Preserve the original LF authority while accepting that representation.
    require(prior.digest(raw)==INPUT_SHA256 or
            prior.digest(raw.replace(b'\r\n',b'\n'))==INPUT_SHA256,'INPUT_MANIFEST_CHANGED')
    pins=prior.strict(raw.decode())
    require(pins['sourceHeads']==HEADS and len(pins['files'])==1230
            and len({p['path'] for p in pins['files']})==1230,'PIN_COVERAGE')
    for p in pins['files']:
        raw=local(root,p['path']).read_bytes()
        canonical=raw if prior.blob(raw)==p['gitBlobSha'] and prior.digest(raw)==p['sha256'] else raw.replace(b'\r\n',b'\n')
        require(prior.blob(canonical)==p['gitBlobSha'] and prior.digest(canonical)==p['sha256'],'SOURCE_CHANGED:'+p['path'])
        require(('100755' if local(root,p['path']).stat().st_mode & 0o111 else '100644')==p['mode'],'SOURCE_MODE_CHANGED')
    expected,actual=model(root),read(root,DIRECTORY/'index.json')
    schema=read(root,DIRECTORY/'integration.schema.json')
    from jsonschema import Draft202012Validator
    from referencing import Registry
    versions=dependencies(); reject_external_refs(schema); Draft202012Validator.check_schema(schema)
    require(not list(Draft202012Validator(schema,registry=Registry(retrieve=deny_retrieval)).iter_errors(actual)),'SCHEMA_INVALID')
    require(actual==expected,'INDEX_DRIFT')
    page=local(root,DIRECTORY/'README.ko.md')
    require(page.read_text()==render(expected),'READER_DRIFT')
    checker=Checker(root)
    links=0
    for page in [page,local(root,DIRECTORY/'semantic-review.ko.md')]:
        for link in markdown_links(page.read_text()):
            checker.local(page.parent,link,page,'scheduling-navigation');links+=1
    require(not checker.errors,'LOCAL_LINK_FAILURE:'+str(checker.errors))
    return {'status':'PASS','scope':'READ_ONLY_PINNED_EDITORIAL_NAVIGATION_NOT_CANONICAL_OR_RUNTIME',
        'sourceHeads':HEADS,'preservedInputBlobs':1230,'counts':actual['counts'],'schemaDocuments':1,
        'dependencies':versions,'localLinksChecked':links,
        'newSemanticCandidates':0,'newTeachingExecutions':0,'canonicalWrites':0,'learnerEvidenceWrites':0,
        'RDF':'NOT_RUN','SHACL':'NOT_RUN_NO_EXECUTABLE_UPSTREAM_SHAPES_IN_FIXED_INPUT',
        'remoteCI':'NOT_RUN','expertApproval':'HOLD','officialMappingApproval':'HOLD',
        'canonicalApproval':'HOLD','rightsStatus':'UNKNOWN','publicationDecision':'HOLD','publishable':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    args=parser.parse_args()
    try: result,code=validate(args.root),0
    except Exception as exc: result,code={'status':'FAIL','error':str(exc),'publishable':False},1
    print(json.dumps(result,ensure_ascii=False,indent=2));raise SystemExit(code)
