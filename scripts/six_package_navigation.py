"""Read-only six-package navigation and TA07 reuse review. No teaching execution."""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
from importlib.metadata import version

BASE='0362674832d2189e08aecb40d8e2d415d77b1c20'
DIR=Path('content/reviews/six-package-navigation-20261025')
NAV=Path('content/bridges/handbook-v47/package-extension-v6.json')
PAGE=Path('content/bridges/handbook-v47/PACKAGES_V6.ko.md')
SW=Path('content/drafts/sw-weakness/object-authorization')
STATUS=Path('content/SEVEN_PROGRAMME_CONTENT_STATUS_20261025_V6.json')


def require(value,message):
    if not value:raise ValueError(message)


def strict(text):
    def pairs(items):
        d={}
        for k,v in items:
            require(k not in d,'DUPLICATE_JSON_KEY');d[k]=v
        return d
    return json.loads(text,object_pairs_hook=pairs)


def local(root,path):
    f=(root/path).resolve();require(f.is_relative_to(root.resolve()),'NONLOCAL_PATH')
    require(f.is_file(),'MISSING_FILE:'+str(path));return f


def read(root,path):return strict(local(root,path).read_text())
def sha(raw):return hashlib.sha256(raw).hexdigest()
def blob(raw):return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def value_sha(v):return sha(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())


def held(d):
    require(d['publishable'] is False and d['publicationDecision']=='HOLD' and d['rightsStatus']=='UNKNOWN','APPROVAL_ESCALATION')


def model(root):
    root=root.resolve();status=read(root,STATUS);bridge=read(root,'content/bridges/handbook-v47/bridge.json')
    held(status);held(bridge)
    require(status['formatRevision']==6 and status['totals']['completedProgrammes']==0,'STATUS_SCOPE')
    require(len(status['authoringPackages'])==6,'SIX_PACKAGES_REQUIRED')
    package_rows={a['programmeId']:a for a in status['authoringPackages']}
    require(len(package_rows)==6,'DUPLICATE_PACKAGE_PROGRAMME')
    allids=set();rows=[];paths=[];entity_count=relation_count=concept_count=0;packages={}
    for original in bridge['programmes']:
        row={k:copy.deepcopy(original[k]) for k in ['programmeId','nameKo','type','uiCourseId','readingIds','candidateModulePaths']}
        row.update(readingPage='content/bridges/handbook-v47/courses/'+row['uiCourseId']+'.ko.md',
                   officialCriterionVersion=None,complete=False,overallSyllabusProgressPercent=None,repositoryPackages=[])
        if row['programmeId'] in package_rows:
            ppath='content/'+package_rows[row['programmeId']]['path'];p=read(root,ppath);held(p)
            require(p['programme']['id']==row['programmeId'] and p['programme']['type']==row['type'],'AUDIENCE_TYPE_DRIFT')
            require(p['officialMappings']==[] and p['programme']['officialCriterionVersion'] is None and p['expertApproval']=='HOLD' and p['reviewer'] is None,'PACKAGE_ESCALATION')
            nodes={e['id']:e for e in p['entities']};require(len(nodes)==len(p['entities']),'DUPLICATE_ENTITY')
            require(not set(nodes)&allids,'CROSS_PACKAGE_ID_COLLISION');allids|=set(nodes)
            edges={(e['source'],e['predicate'],e['target']) for e in p['relations']}
            require(len(edges)==len(p['relations']),'DUPLICATE_EDGE')
            for e in p['entities']:
                held(e);require(e['canonicalId'] is None and e['reviewState']=='PROPOSED','ENTITY_ESCALATION')
            for e in p['relations']:
                require(e['source'] in nodes and e['target'] in nodes,'DANGLING_EDGE')
                require(e['state']=='PROPOSED' and e['canonicalRelationId'] is None and e['officialMapping'] is False,'RELATION_ESCALATION')
            for o in p['objectives']:
                bykind={k:sorted(a for a,pred,b in edges if pred=='targetsObjective' and b==o['id'] and nodes[a]['kind']==k) for k in ['block','question','flashcard','practice']}
                require(all(bykind.values()),'OBJECTIVE_PATH_GAP')
                explanations=sorted({b for a,pred,b in edges if pred=='hasExplanation' and a in bykind['question'] and nodes[b]['kind']=='explanation'})
                require(explanations,'OBJECTIVE_EXPLANATION_GAP')
                paths.append({'programmeId':row['programmeId'],'packageId':p['packageId'],'objectiveId':o['id'],'objectiveCode':o['code'],**bykind,'explanationViaQuestion':explanations})
            entity_count+=len(nodes);relation_count+=len(edges);concept_count+=len(p['concepts'])
            row['repositoryPackages']=[{'path':ppath,'packageId':p['packageId'],'gitBlobSha':blob(local(root,ppath).read_bytes())}]
            packages[row['programmeId']]=p
        rows.append(row)
    require(len(rows)==7 and sum(r['type']=='credential' for r in rows)==6 and sum(r['type']=='program' for r in rows)==1,'PROGRAMME_TYPES')
    records=read(root,'content/bridges/handbook-v47/source-values.json')['records'];lookup={r['pointer']:r['value'] for r in records}
    ta=lookup['/sevenTrackAccessContent']['lessons'][6];sw=packages['prog:sw_weakness_diagnostician']
    require(next(e['id'] for e in sw['entities'] if e['kind']=='lesson')==ta['id'],'TA07_ID_REUSE_LOST')
    require(sw['objectives']==[{k:o[k] for k in ['id','code','text']} for o in ta['learningObjectives']],'OBJECTIVE_REUSE_DRIFT')
    concepts=[]
    for concept in sw['concepts']:
        old=next(r for r in records if r['value'].get('id')==concept['id'])
        v=old['value'];require(v['definition']==concept['definitionKo'] and v['prefLabel']['value']==concept['titleKo'],'CONCEPT_DEFINITION_DRIFT')
        support=sorted({e['source'] for e in sw['relations'] if e['predicate']=='usesConcept' and e['target']==concept['id']})
        nodes={e['id']:e for e in sw['entities']}
        concepts.append({'editorialId':concept['id'],'code':concept['code'],'labelKo':concept['titleKo'],
          'definitionKo':concept['definitionKo'],'sourcePointer':old['pointer'],'sourceValueSha256':old['valueSha256'],
          'sourceScopeNote':v['scopeNote'],'sourceReviewState':v['reviewState'],'packageBindingReviewState':'PROPOSED',
          'support':[{'id':x,'kind':nodes[x]['kind'],'code':nodes[x]['code']} for x in support],
          'treatment':'EXACT_EDITORIAL_ID_AND_DEFINITION_REUSE_NOT_NEW_SEMANTIC_CANDIDATE',
          'reviewer':None,'decision':None,'semanticEquivalenceApproved':False,'canonicalId':None,
          'officialMappingApproved':False,'rightsStatus':'UNKNOWN','publicationDecision':'HOLD','publishable':False})
    original_ids=[ta['id']]+ta['objectiveIds']+[q['id'] for q in ta['questions']]+ta['conceptIds']
    require(len(original_ids)==10 and set(original_ids)<=allids,'REUSED_IDS_INCOMPLETE')
    scope=read(root,SW/'source-scope.json')
    require(scope['reusedEditorialIds']==original_ids and scope['sourceCaseTable']==ta['caseTable'],'TA07_PROVENANCE_DRIFT')
    receipt=read(root,SW/'execution.receipt.json')
    require(receipt['originalTA07ExecutionState']==receipt['actualApplicationExploit']==receipt['concurrencyAndCache']=='NOT_RUN','EXECUTION_SCOPE_ESCALATION')
    require(entity_count==len(allids)==226 and relation_count==726 and concept_count==19 and len(paths)==24,'COUNTS_DRIFT')
    return {'format':'securitylearning.seven-programme-package-extension','formatRevision':6,'basePr':121,'baseHead':BASE,
      'scope':'EDITORIAL_NAVIGATION_AND_REUSE_ONLY','programmes':rows,
      'counts':{'programmes':7,'credentials':6,'programs':1,'reusedHandbookReadings':14,'independentPackages':6,
                'legacyCandidateModules':17,'completedProgrammes':0,'packageEntities':226,'packageInternalRelations':726,
                'packageConceptEntries':19,'packageObjectivePaths':24,'ta07ReusedEditorialIds':10,'swNewEditorialEntityIds':20,
                'newReadingsInThisFollowup':0,'newQuestionsInThisFollowup':0,'newSemanticCandidatesInThisFollowup':0},
      'readingReuseBindings':[{'programmeId':'prog:sw_weakness_diagnostician','readingId':ta['id'],'packageId':sw['packageId'],
             'packageLessonId':ta['id'],'reusedEditorialIds':original_ids,'sourcePointer':'/sevenTrackAccessContent/lessons/6',
             'sourceValueSha256':value_sha(ta),'treatment':'REPACKAGED_REUSE_NOT_ADDITIONAL_UNIQUE_READING'}],
      'objectivePaths':paths,'swConceptReuse':concepts,
      'preservedReviewDocuments':{'fourPackageSemanticCandidates':29,'fifthPackageContextCandidates':4,
        'meaning':'Different fixed review sets, not 33 approved relations; SW exact-ID reuse is not three extra equivalence candidates.'},
      'originalTA07ExecutionState':'NOT_RUN','actualApplicationExploit':'NOT_RUN','newTeachingExecutions':0,
      'canonicalWrites':0,'learnerEvidenceWrites':0,'officialMappings':[],'expertApproval':'HOLD','rightsApproval':'HOLD',
      'rightsStatus':'UNKNOWN','publicationDecision':'HOLD','publishable':False}


def render_page(nav):
    lines=['# 7개 과정 읽기 안내 V6 — 여섯 패키지와 TA07 재사용','',
      '교재 v47의14개 과정 적용 원고와6개 독립 편집 패키지를 찾는 색인이다. 두 수를 더해20개 고유 원고로 표시하지 않는다. SW TA07은 교재와 패키지에서 같은 원고·목표·문항·개념 ID를 재사용한다. 이 후속의 신규 원고/문항 집필은0이다.','',
      '| 과정 | 유형 | 기존 교재 원고 | 독립 패키지 | 기존 후보 모듈 |','| --- | --- | --- | --- | --- |']
    for r in nav['programmes']:
        pkg='0'
        if r['repositoryPackages']:
            path=Path(r['repositoryPackages'][0]['path']).parent.relative_to('content')
            pkg='[1개](../../'+str(path)+'/lesson.ko.md)'
        lines.append('| '+r['nameKo']+' | '+r['type']+' | [2편](courses/'+r['uiCourseId']+'.ko.md) | '+pkg+' | '+str(len(r['candidateModulePaths']))+' |')
    lines+=['','전체 완성 과정0. 정보처리기사 기존17후보 모듈은 독립 패키지 수와 별도다. 내부6 credential/1 program 분류와 ID를 보존한다. UI 진척률이나 공식 출제범위 충족률로 바꾸지 않는다.','',
      '## SW TA07 읽는 순서','',
      '1. [기존 TA07/TD07](courses/sw-weakness.ko.md)에서 원본 기대값·NOT_RUN·기존 ID를 읽는다.',
      '2. [독립 TA07 본문](../../drafts/sw-weakness/object-authorization/lesson.ko.md)에서 인증/객체 인가·철회 전후·소유권 중첩의 보충 설명을 읽는다.',
      '3. [문항/실습](../../drafts/sw-weakness/object-authorization/practice.ko.json)과 [해설](../../drafts/sw-weakness/object-authorization/answers.ko.md), [카드](../../drafts/sw-weakness/object-authorization/flashcards.ko.json)를 연결한다.',
      '4. [기존 합성 관찰](../../drafts/sw-weakness/object-authorization/execution.receipt.json)과 [실습 한계](../../drafts/sw-weakness/object-authorization/lab.ko.md)를 확인한다. 이 후속 색인은 교육 코드를 재실행하지 않는다.',
      '5. [세 개념 재사용 검토 안내](../../reviews/six-package-navigation-20261025/HANDOFF_V6.ko.md)에서 정의·지원 자료·판/상태 차이를 읽는다. 순서는 편집 안내이며 공식 선수 관계가 아니다.','',
      'G1/G2 허용·G3/G4 거절. G4는 현재 소유권과 배정이 모두 없다는 전제다. 소유권이 남으면 검토자 배정 철회 후에도 가상 OR 규칙상 허용된다. 원본 NOT_RUN·코드 소견·메모리 합성 관찰·실제 취약점 재현은 서로 다른 근거다. 실제 서비스·동시 철회/캐시는 NOT_RUN이다.','',
      'TD07은 메타데이터 계약과 실제 파일 안전성의 구분을 다루는 후속 원고다. 이 색인에서 두 번째 SW 패키지·실행 완료·TA07과의 의미 동등성으로 추가하지 않는다.','',
      '[현황 V6](../../SEVEN_PROGRAMME_CONTENT_STATUS_20261025_V6.md) · [기존 V5 탐색](PACKAGES_V5.ko.md) · [기존29건 검토표](../../reviews/four-package-ontology-20261025/handoff.ko.md) · [기존4건 맥락 검토표](../../reviews/five-package-extension-20261025/HANDOFF_V5.ko.md) · [후속 검증](../../reviews/six-package-navigation-20261025/README.ko.md)','',
      '관계 PROPOSED·canonical ID/관계 ID=null·officialMappings=[]·전문가/권리 확인/공식 매핑/공개 HOLD·권리 UNKNOWN·publishable=false.','']
    return '\n'.join(lines)


def render_handoff(nav):
    lines=['# V6 SW TA07 개념 재사용 검토 안내','',
      '고정 PR #121의 기존 세 개념을 찾는 안내다. 새 의미 후보3건이나 sameAs 관계를 만들지 않는다. 기존29건과4건 검토표도 승인 관계로 합산하지 않는다.','',
      '[V6 읽기 색인](../../bridges/handbook-v47/PACKAGES_V6.ko.md) · [기존 SW 후보 검토표](../../drafts/sw-weakness/object-authorization/ontology-candidates.ko.md) · [원형/ID](../../drafts/sw-weakness/object-authorization/source-scope.json)','']
    for c in nav['swConceptReuse']:
        lines+=['## '+c['labelKo']+' — '+c['code'],'',
          '- 기존 편집 ID: `'+c['editorialId']+'`',
          '- 정의(양쪽 값 동일): '+c['definitionKo'],
          '- 원형 포인터: `content/bridges/handbook-v47/source-values.json` → `'+c['sourcePointer']+'`',
          '- 값 SHA-256: `'+c['sourceValueSha256']+'`',
          '- 원형 판: 교재 v47 선택 snapshot. 개별 개념의 승인 판 없음. 패키지 draft-1은 편집 구성 판이다.',
          '- 원형 상태: NOT_REVIEWED / 패키지 연결: PROPOSED. 상태 승격이나 전문가 승인 아님.',
          '- 원형 범위 주석: '+c['sourceScopeNote'],
          '- 지원 자료: '+', '.join(x['kind']+'/'+x['code'] for x in c['support']),
          '- 검토자/판정: null. semanticEquivalenceApproved=false·officialMappingApproved=false.','']
    lines+=['## 사람이 확인할 경계','',
      '- 인증 fixture와 현재 주체·객체·행위·소유/배정 인가를 구분한다.',
      '- G4는 소유권 없음 전제를 유지한다. 직렬 요청 철회 반영과 동시 철회·캐시 보장을 구분한다.',
      '- 원본 NOT_RUN·과거 C14/CAP 근거·새 모델 관찰·실제 취약점 재현을 전용하지 않는다.',
      '- TD07의 입력 계약을 TA07의 인가나 실제 파일 안전성 판정과 동등하게 취급하지 않는다.',
      '- 정의/ID 일치는 편집 원형 재사용 확인이며 공식 용어·과정 기준·의미 적합성·권리의 승인이 아니다.','',
      '공식 매핑·canonical ID·전문가·권리 확인·공개 HOLD·권리 UNKNOWN·publishable=false. 이 문서는 사람의 판정을 대신 기록하지 않는다.','']
    return '\n'.join(lines)


def validate(root):
    root=Path(root).resolve();raw=local(root,DIR/'inputs.json').read_bytes()
    require(sha(raw)==MANIFEST_SHA256,'MANIFEST_CHANGED');manifest=strict(raw.decode());observed={}
    require(manifest['baseHead']==BASE,'BASE_CHANGED')
    for pin in manifest['files']:
        require(pin['path'] not in observed,'DUPLICATE_PIN')
        data=local(root,pin['path']).read_bytes()
        require(sha(data)==pin['sha256'] and blob(data)==pin['gitBlobSha'],'PARENT_INPUT_CHANGED:'+pin['path'])
        observed[pin['path']]=pin['sha256']
    expected=model(root);actual=read(root,NAV)
    require(actual==expected,'NAVIGATION_DRIFT')
    require(local(root,PAGE).read_text()==render_page(expected),'PAGE_RENDER_DRIFT')
    require(local(root,DIR/'HANDOFF_V6.ko.md').read_text()==render_handoff(expected),'HANDOFF_RENDER_DRIFT')
    deps={}
    for line in local(root,'content/validation/schema-engine-linux-cp312.lock').read_text().splitlines():
        if not line or line.startswith('#'):continue
        match=re.fullmatch(r'([\w-]+)==([^ ]+) --hash=sha256:([0-9a-f]{64})',line);require(match is not None,'LOCK_SYNTAX')
        name,want,_=match.groups();require(version(name)==want,'DEPENDENCY_VERSION');deps[name]=want
    require(len(deps)==6,'DEPENDENCY_COUNT')
    from jsonschema import Draft202012Validator
    from referencing import Registry
    def deny(uri):raise ValueError('EXTERNAL_SCHEMA_RETRIEVAL:'+str(uri))
    def refs(v):
        if isinstance(v,dict):
            for k,x in v.items():
                if k in ('$ref','$dynamicRef'):require(isinstance(x,str) and x.startswith('#'),'EXTERNAL_SCHEMA_REF')
                refs(x)
        elif isinstance(v,list):
            for x in v:refs(x)
    docs=[]
    for r in actual['programmes']:
        for a in r['repositoryPackages']:
            d=Path(a['path']).parent;s=read(root,d/'package.schema.json');refs(s);Draft202012Validator.check_schema(s)
            for filename,kind in [('learning-package.json','package'),('practice.ko.json','practice')]:
                validator=Draft202012Validator({**s,'$ref':'#/$defs/'+kind},registry=Registry(retrieve=deny));require(not list(validator.iter_errors(read(root,d/filename))),'PRESERVED_SCHEMA_INVALID')
                docs.append(str(d/filename))
    for p,k,s in [(STATUS,'programmeStatus',SW/'package.schema.json'),(SW/'flashcards.ko.json','flashcards',SW/'package.schema.json'),
                   (Path('content/SEVEN_PROGRAMME_CONTENT_STATUS_20261025_V5.json'),'programmeStatus',Path('content/drafts/info-process-industrial-engineer/tables-keys/package.schema.json'))]:
        sch=read(root,s);refs(sch);validator=Draft202012Validator({**sch,'$ref':'#/$defs/'+k},registry=Registry(retrieve=deny));require(not list(validator.iter_errors(read(root,p))),'PRESERVED_SCHEMA_INVALID');docs.append(str(p))
    require(len(docs)==15,'SCHEMA_DOC_COUNT')
    links=0
    for p in [PAGE,DIR/'HANDOFF_V6.ko.md',DIR/'README.ko.md']:
        for target in re.findall(r'(?<!!)\[[^\]]+\]\(([^)]+)\)',local(root,p).read_text()):
            if target.startswith(('https:','http:','#')):continue
            local(root,p.parent/target.split('#')[0]);links+=1
    for p,h in observed.items():require(sha(local(root,p).read_bytes())==h,'INPUT_CHANGED_DURING_READ')
    return {'status':'PASS','scope':'READ_ONLY_NAVIGATION_REUSE_AND_PRESERVED_SCHEMAS','baseHead':BASE,
      'counts':actual['counts'],'preservedSchemaDocuments':docs,'preservedSchemaDocumentCount':len(docs),
      'pinnedParentFiles':len(observed),'localLinksChecked':links,'dependencies':deps,
      'newTeachingExecutions':0,'previousReceiptTreatment':'PRESERVED_NOT_REEXECUTED_BY_THIS_VALIDATOR',
      'actualApplicationExploit':'NOT_RUN','concurrencyAndCache':'NOT_RUN','canonicalWrites':0,'learnerEvidenceWrites':0,
      'officialMappings':[],'expertApproval':'HOLD','rightsApproval':'HOLD','rightsStatus':'UNKNOWN',
      'publicationDecision':'HOLD','publishable':False}

MANIFEST_SHA256='16772649e122b9a561465a243939eff0aa0cbb7057585fb73bd9162042536f43'

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);args=p.parse_args()
    try:print(json.dumps(validate(args.root),ensure_ascii=False,indent=2))
    except Exception as exc:
        print(json.dumps({'status':'FAIL','error':str(exc),'publishable':False},ensure_ascii=False));raise SystemExit(1)
