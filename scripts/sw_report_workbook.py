"""Read-only TA07 learner workbook; examples use pinned historical synthetic observations."""
from __future__ import annotations
import argparse
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import re

BASE='2006a63a2619ac45f83af6939f87a984d869c620'
SW=Path('content/drafts/sw-weakness/object-authorization')
DIR=SW/'report-workbook'
SOURCE=Path('content/bridges/handbook-v47/source-values.json')


def require(ok,message):
    if not ok:raise ValueError(message)


def strict(text):
    def pairs(items):
        d={}
        for k,v in items:
            require(k not in d,'DUPLICATE_JSON_KEY');d[k]=v
        return d
    return json.loads(text,object_pairs_hook=pairs)


def local(root,path):
    f=(root/path).resolve();require(f.is_relative_to(root.resolve()),'NONLOCAL_PATH');require(f.is_file(),'MISSING_FILE:'+str(path));return f


def read(root,path):return strict(local(root,path).read_text())
def sha(raw):return hashlib.sha256(raw).hexdigest()
def blob(raw):return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()


def build(root):
    root=root.resolve();p=read(root,SW/'learning-package.json');practice=read(root,SW/'practice.ko.json')
    cards=read(root,SW/'flashcards.ko.json')['cards'];receipt=read(root,SW/'execution.receipt.json')
    records=read(root,SOURCE)['records'];record_index=next(i for i,r in enumerate(records) if r['pointer']=='/sevenTrackAccessContent');ta=records[record_index]['value']['lessons'][6]
    require(p['programme']['id']=='prog:sw_weakness_diagnostician' and p['programme']['type']=='program','PROGRAMME_TYPE')
    require(receipt['originalTA07ExecutionState']==receipt['actualApplicationExploit']==receipt['concurrencyAndCache']=='NOT_RUN','HISTORICAL_SCOPE_DRIFT')
    nodes={e['id']:e for e in p['entities']};edges={(r['source'],r['predicate'],r['target']) for r in p['relations']}
    sections=[]
    # The question and criteria below are original values; prompts are not new question IDs.
    for i,o in enumerate(p['objectives']):
        q=practice['questions'][i]
        require(o['id']==ta['learningObjectives'][i]['id'] and q['id']==ta['questions'][i]['id'],'SOURCE_ID_REUSE_LOST')
        blockids=sorted(a for a,pred,b in edges if pred=='targetsObjective' and b==o['id'] and nodes[a]['kind']=='block')
        cardids=[c['id'] for c in cards if o['id'] in c['objectiveIds']]
        explanationids=sorted(b for a,pred,b in edges if a==q['id'] and pred=='hasExplanation')
        require(blockids and cardids and explanationids and (practice['exercise']['id'],'targetsObjective',o['id']) in edges,'OBJECTIVE_TRACE_GAP')
        sections.append({'objectiveId':o['id'],'objectiveCode':o['code'],'objectiveText':o['text'],
          'questionId':q['id'],'questionCode':q['code'],'questionPrompt':q['prompt'],
          'questionPointer':str(SW/'practice.ko.json')+'#/questions/'+str(i),
          'sourceObjectivePointer':str(SOURCE)+'#/records/'+str(record_index)+'/value/lessons/6/learningObjectives/'+str(i),
          'originalHandbookObjectivePointer':'/sevenTrackAccessContent/lessons/6/learningObjectives/'+str(i),
          'bodyBlockIds':blockids,'explanationIds':explanationids,'flashcardIds':cardids,
          'exerciseId':practice['exercise']['id'],'conceptIds':q['conceptIds'],
          'answerCriteria':q['answerCriteria'],'authorExampleAnswer':q['modelAnswer'],
          'authorExampleExplanation':q['explanation'],'exampleKind':'EDITORIAL_EXAMPLE_NOT_LEARNER_RESULT',
          'learnerAnswer':None,'learnerState':'NOT_OBSERVED','learnerCompletion':'NOT_OBSERVED','score':None})
    examples=[]
    cases=read(root,SW/'lab-cases.json')['cases']
    for i,row in enumerate(ta['caseTable']['rows']):
        obs=receipt['staticObservations'][i];case=cases[i]
        require(obs['case']==case['case']==row[0] and row[3]=='NOT_RUN','CASE_DRIFT')
        expected='ALLOW' if row[2]=='허용' else 'DENY'
        require(obs['expectedCode']==obs['observed']['response']['code']==expected,'EXPECTED_OBSERVED_DRIFT')
        examples.append({'caseId':row[0],'conditionKo':row[1],'sessionPrincipal':case['sessionUser'],'documentId':case['docId'],
          'originalExpectedKo':row[2],'originalExecutionState':row[3],
          'recordedSyntheticObservation':obs['observed'],
          'receiptPointer':str(SW/'execution.receipt.json')+'#/staticObservations/'+str(i),
          'fixturePointer':str(SW/'lab-cases.json')+'#/cases/'+str(i),
          'observationScope':'PINNED_HISTORICAL_SYNTHETIC_MODEL_NOT_ORIGINAL_OR_PRODUCT_EXECUTION',
          'learnerPrediction':None,'learnerObservation':None})
    sequences=[]
    for key,label in [('serialRevocation','검토자 배정 철회'),('dualRoleRevocation','검토자 배정 철회 후 소유권 유지')]:
        seq=receipt[key]
        sequences.append({'nameKo':label,'principal':seq['samePrincipal'],'documentId':seq['sameDocument'],
          'recordedBefore':seq['before'],'recordedAfter':seq['after'],
          'receiptPointer':str(SW/'execution.receipt.json')+'#/'+key,
          'scope':'SERIAL_REQUESTS_ONLY_NOT_CONCURRENCY_OR_CACHE_GUARANTEE',
          'learnerExplanation':None})
    return {'format':'securitylearning.sw-ta07-report-workbook','formatRevision':1,'preparedOn':'2026-10-26',
      'basePr':123,'baseHead':BASE,'programmeId':p['programme']['id'],'programmeType':'program',
      'exerciseId':practice['exercise']['id'],'sourceReadingId':ta['id'],
      'contentTreatment':'ADDITIONAL_REPORT_WRITING_AID_REUSING_EXISTING_EXERCISE_NOT_NEW_PACKAGE_OR_GRAPH',
      'sourceCodeExcerpt':ta['codeExcerpt'],'sourceWorksheetTasks':ta['worksheet']['tasks'],
      'sourceWorksheetCriteria':ta['worksheet']['criteria'],'sections':sections,'caseExamples':examples,
      'recordedSequenceExamples':sequences,
      'workedReport':{
        'exampleKind':'EDITORIAL_WORKED_REPORT_FROM_PINNED_SOURCES_NOT_LEARNER_OR_EXPERT_RESULT',
        'target':'TA07 고정 의사코드 발췌. 전체 제품 코드가 아니다.',
        'requirement':'신뢰된 현재 주체가 D7의 소유자 또는 현재 검토자일 때만 read를 허용한다.',
        'codeReviewFinding':'발췌에는 세션 사용자 존재 확인과 요청 문서 조회가 보이며, 현재 주체와 요청 문서의 소유·현재 배정을 연결한 판정은 보이지 않는다. 다른 계층의 통제 부재까지 단정하지 않는다.',
        'expectedImpact':'다른 계층에도 대상별 통제가 없다면 미배정 주체의 문서 조회로 이어질 수 있다는 검토 가설이다. 실제 유출이나 재현 성공을 관찰한 진술이 아니다.',
        'syntheticObservation':'고정 receipt의 별도 메모리 모델에서 G3는 DENY·bodyLoads=0이다. 인가를 의도적으로 생략한 대조군에서는 G3/G4가 본문을 받았으나 교육 모델의 결과이며 실제 서비스 재현이 아니다.',
        'revocationInterpretation':'reviewer7/D7의 직렬 두 요청은 ALLOW→DENY다. owner7/D7은 검토자 배정을 철회해도 소유권이 남아 ALLOW→ALLOW다. G4 거절에는 현재 소유권도 배정도 없다는 전제가 필요하다.',
        'unverified':'원본 코드 실행·실제 인증·HTTP·운영 DB·동시 철회·캐시·학습자 수행은 NOT_RUN 또는 NOT_OBSERVED다.',
        'nextCheck':'허가된 별도 시험에서 실제 인가 경로·현재 정책 원천·회수 반영 시점·우회 경로·오류 시 본문 미노출을 확인할 계획으로 남긴다. 이번 자료에서 이를 수행했다고 기록하지 않는다.'},
      'reportTemplate':{k:None for k in ['target','requirement','codeReviewFinding','expectedImpact','observedEvidence','unverified','nextCheck']},
      'recordedExecutionEnvironment':{'python':receipt['python'],'scope':receipt['scope'],'receiptBasePr':121},
      'counts':{'reusedObjectives':3,'reusedQuestions':3,'caseExamples':4,'recordedSequenceExamples':2,
                'newIndependentPackages':0,'newEditorialGraphEntities':0,'newQuestionIds':0,'newTeachingExecutions':0},
      'sourceReviewState':'NOT_REVIEWED','bindingReviewState':'PROPOSED','learnerState':'NOT_OBSERVED',
      'learnerCompletion':'NOT_OBSERVED','score':None,'scored':False,'automaticGrading':False,
      'canonicalWrites':0,'learnerEvidenceWrites':0,'officialMappings':[],'canonicalId':None,'reviewer':None,'decision':None,
      'expertApproval':'HOLD','rightsStatus':'UNKNOWN','rightsApproval':'HOLD','publicationDecision':'HOLD','publishable':False}


def render(data):
    lines=['# TA07 객체별 인가 — 보고서 작성 워크북','',
      '기존 TA07-EX1 실습에 붙이는 작성 보조 자료다. 아래 빈칸은 학습자가 직접 채운다. 예시 답안과 과거 합성 관찰은 학습자 답안·수행 기록이 아니다. 점수·자동 채점·합격 판정은 없다.','',
      '[기존 본문](../lesson.ko.md) · [기존 문제/실습](../practice.ko.json) · [해설](../answers.ko.md) · [카드](../flashcards.ko.json) · [실습 한계](../lab.ko.md) · [고정 합성 receipt](../execution.receipt.json) · [추적 데이터](worksheet.json)','',
      '## 먼저 읽을 원본 발췌','',
      '아래는 의사코드 원형이며 실행하지 않았다. 새 Python 모델이나 제품 코드와 같은 실행 대상으로 표시하지 않는다.','',
      '```text',data['sourceCodeExcerpt']['text'],'```','',
      '## 작성 전 원칙','',
      '- 원본 G1~G4의 실제 실행은 NOT_RUN이다. 고정 receipt의 별도 메모리 모델 관찰을 원본 실행 칸에 옮기지 않는다.',
      '- 세션 주체는 신뢰된 fixture라는 가정이다. 로그인과 D7 read 권한, 클라이언트 is_owner/user_id 주장은 구분한다.',
      '- G4는 현재 소유권과 배정이 모두 없는 경우다. 검토자 배정 철회와 모든 접근 근거의 회수는 다르다.',
      '- 이번 워크북은 모델을 재실행하지 않는다. 과거 관찰의 환경은 CPython '+data['recordedExecutionEnvironment']['python']+' / SYNTHETIC_MEMORY_ONLY다. 실제 서비스·동시 철회/캐시 NOT_RUN.','']
    lines+=['## 기존 TA07 워크시트 과제','']+['- '+task for task in data['sourceWorksheetTasks']]+['']
    for section in data['sections']:
        code=section['objectiveCode'].lower()
        lines+=['<a id="'+code+'"></a>','## '+section['objectiveCode']+' — '+section['objectiveText'],'',
          '재사용 목표 ID: `'+section['objectiveId']+'` · 문항: `'+section['questionCode']+'` / `'+section['questionId']+'`','',
          '**기존 질문:** '+section['questionPrompt'],'',
          '**내 답안(미작성):** ____________________','',
          '판독 기준:','']+['- '+x for x in section['answerCriteria']]
        lines+=['','<details>','<summary>작성 후 볼 편집 예시 답안</summary>','',
          section['authorExampleAnswer'],'',section['authorExampleExplanation'],'','</details>','']
    lines+=['<a id="case-worksheet"></a>','## 사례 비교표 — 먼저 내 예측을 작성하기','',
      '| 사례 | 주체/대상 | 내 기대값 | 내 관찰·근거·환경 |','| --- | --- | --- | --- |']
    for c in data['caseExamples']:lines+=['| '+c['caseId']+' | '+c['sessionPrincipal']+'/'+c['documentId']+' | 미작성 | 미관찰 |']
    lines+=['','### 대조용 편집 예시 — 원본과 별도 모델 관찰을 나누기','',
      '| 사례 | 원본 요구 기대 | 원본 실행 | 고정 별도 모델 관찰 | 본문 조회 수 |','| --- | --- | --- | --- | --- |']
    for c in data['caseExamples']:
        observed=c['recordedSyntheticObservation']
        lines+=['| '+c['caseId']+' | '+c['originalExpectedKo']+' | '+c['originalExecutionState']+' | '+observed['response']['code']+' | '+str(observed['trace']['bodyLoads'])+' |']
    lines+=['','관찰값은 기존 receipt의 staticObservations/0~3을 그대로 읽은 예시다. 예측과 관찰이 일치해도 실제 서비스 보안이나 학습자의 성취를 승인하지 않는다.','',
      '<a id="revocation"></a>','## 철회 전후 설명하기','',
      '| 조건 | 같은 주체/대상 | 고정 첫 요청 | 고정 다음 요청 | 해석 |','| --- | --- | --- | --- | --- |']
    for s in data['recordedSequenceExamples']:
        interpretation='배정 철회 후 새 요청에서 거절' if s['principal']=='reviewer7' else '배정은 철회됐으나 소유권이 남아 허용'
        lines+=['| '+s['nameKo']+' | '+s['principal']+'/'+s['documentId']+' | '+s['recordedBefore']['response']['code']+' | '+s['recordedAfter']['response']['code']+' | '+interpretation+' |']
    lines+=['','**내 설명(미작성):** ____________________','',
      '이 표는 직렬 요청 간 변경만 보여 준다. 인가 판정과 본문 읽기 사이 동시 철회, 캐시·복제본·진행 중 응답·내려받은 사본은 검증하지 않았다.','',
      '<a id="report-template"></a>','## 최종 보고서 빈 양식','',
      '| 항목 | 내 기록 |','| --- | --- |',
      '| 대상 코드·버전·범위 | 미작성 |','| 요구 조건·주체·대상·행위 | 미작성 |','| 코드에서 보이는 사실·검토 소견 | 미작성 |','| 예상 영향과 전제 | 미작성 |','| 실제 관찰·증거 위치·실행 환경 | 미관찰 |','| 미실행·미확인 범위 | 미작성 |','| 다음 확인 계획 | 미작성 |','',
      '<a id="worked-report"></a>','## 완성 예시 — 학습자/전문가 판정이 아닌 편집 예시','']
    labels={'target':'대상','requirement':'가상 요구','codeReviewFinding':'코드 소견','expectedImpact':'예상 영향','syntheticObservation':'별도 합성 관찰','revocationInterpretation':'철회 해석','unverified':'미확인 범위','nextCheck':'다음 계획'}
    for k,label in labels.items():lines+=['**'+label+':** '+data['workedReport'][k],'']
    lines+=['## 마지막 자기 점검','',
      '- “로그인했다”를 “모든 문서를 읽을 권한이 있다”로 바꾸지 않았는가?',
      '- G4의 소유권 없음 전제와 소유자/검토자 OR 조건을 적었는가?',
      '- “발췌에 보이지 않음”을 “전체 시스템 통제 없음”으로 단정하지 않았는가?',
      '- 합성 대조군의 허용을 실제 서비스 취약점 재현 성공으로 쓰지 않았는가?',
      '- 직렬 철회 관찰을 동시 철회/캐시 보장으로 확대하지 않았는가?',
      '- 미작성/미관찰 칸을 자동 완료·점수·전문가 승인으로 바꾸지 않았는가?','',
      '공식 기준/매핑·canonical ID·전문가·권리 확인·공개 HOLD, 권리 UNKNOWN·publishable=false. SW보안약점진단원은 내부 program 분류를 유지한다. 이 보조 자료는 새 과정 패키지·새 문항 ID·새 온톨로지 그래프 수에 합산하지 않는다.','']
    return '\n'.join(lines)


def validate(root):
    root=Path(root).resolve();manifest_raw=local(root,DIR/'source-pins.json').read_bytes()
    require(sha(manifest_raw)==MANIFEST_SHA256,'MANIFEST_CHANGED');manifest=strict(manifest_raw.decode());seen={}
    require(manifest['baseHead']==BASE,'BASE_DRIFT')
    for pin in manifest['files']:
        require(pin['path'] not in seen,'DUPLICATE_PIN');raw=local(root,pin['path']).read_bytes()
        require(sha(raw)==pin['sha256'] and blob(raw)==pin['gitBlobSha'],'PARENT_INPUT_CHANGED:'+pin['path']);seen[pin['path']]=pin['sha256']
    actual=read(root,DIR/'worksheet.json');expected=build(root)
    require(actual==expected,'WORKSHEET_DATA_DRIFT')
    def resolve(locator):
        path,ptr=locator.split('#',1);value=read(root,Path(path));require(ptr.startswith('/'),'JSON_POINTER_SYNTAX')
        for part in ptr[1:].split('/'):
            part=part.replace('~1','/').replace('~0','~')
            value=value[int(part)] if isinstance(value,list) else value[part]
        return value
    for section in actual['sections']:
        require(resolve(section['questionPointer'])['id']==section['questionId'],'QUESTION_POINTER_DRIFT')
        require(resolve(section['sourceObjectivePointer'])['id']==section['objectiveId'],'SOURCE_OBJECTIVE_POINTER_DRIFT')
    for case in actual['caseExamples']:
        observation=resolve(case['receiptPointer']);fixture=resolve(case['fixturePointer'])
        require(observation['case']==fixture['case']==case['caseId'] and observation['observed']==case['recordedSyntheticObservation'],'CASE_POINTER_DRIFT')
    for sequence in actual['recordedSequenceExamples']:
        original=resolve(sequence['receiptPointer'])
        require(original['before']==sequence['recordedBefore'] and original['after']==sequence['recordedAfter'],'SEQUENCE_POINTER_DRIFT')
    schema=read(root,DIR/'worksheet.schema.json');require(sha(local(root,DIR/'worksheet.schema.json').read_bytes())==SCHEMA_SHA256,'SCHEMA_CHANGED')
    def refs(v):
        if isinstance(v,dict):
            for k,x in v.items():
                if k in ('$ref','$dynamicRef'):require(isinstance(x,str) and x.startswith('#'),'EXTERNAL_SCHEMA_REFERENCE')
                refs(x)
        elif isinstance(v,list):
            for x in v:refs(x)
    deps={}
    for line in local(root,'content/validation/schema-engine-linux-cp312.lock').read_text().splitlines():
        if not line or line.startswith('#'):continue
        m=re.fullmatch(r'([\w-]+)==([^ ]+) --hash=sha256:([0-9a-f]{64})',line);require(m is not None,'LOCK_SYNTAX')
        name,want,_=m.groups();require(version(name)==want,'DEPENDENCY_VERSION');deps[name]=want
    require(len(deps)==6,'DEPENDENCY_COUNT')
    from jsonschema import Draft202012Validator
    from referencing import Registry
    def deny(uri):raise ValueError('EXTERNAL_SCHEMA_RETRIEVAL:'+str(uri))
    refs(schema);Draft202012Validator.check_schema(schema)
    require(not list(Draft202012Validator(schema,registry=Registry(retrieve=deny)).iter_errors(actual)),'SCHEMA_INVALID')
    require(local(root,DIR/'workbook.ko.md').read_text()==render(expected),'WORKBOOK_RENDER_DRIFT')
    links=0
    for path in [DIR/'workbook.ko.md',DIR/'README.ko.md']:
        for target in re.findall(r'(?<!!)\[[^\]]+\]\(([^)]+)\)',local(root,path).read_text()):
            if target.startswith(('http:','https:','#')):continue
            local(root,path.parent/target.split('#')[0]);links+=1
    for path,h in seen.items():require(sha(local(root,path).read_bytes())==h,'PARENT_CHANGED_DURING_READ')
    return {'status':'PASS','scope':'READ_ONLY_WORKBOOK_DATA_SCHEMA_AND_HISTORICAL_EVIDENCE_TRACING',
      'baseHead':BASE,'sourceFiles':len(seen),'schemaDocuments':1,'objectiveTraces':len(actual['sections']),
      'reusedQuestionIds':3,'caseExamples':4,'historicalSequenceExamples':2,'localLinks':links,
      'dependencies':deps,'newIndependentPackages':0,'newEditorialGraphEntities':0,'newQuestionIds':0,
      'newTeachingExecutions':0,'learnerState':'NOT_OBSERVED','learnerCompletion':'NOT_OBSERVED','score':None,
      'originalTA07ExecutionState':'NOT_RUN','actualApplicationExploit':'NOT_RUN','concurrencyAndCache':'NOT_RUN',
      'canonicalWrites':0,'learnerEvidenceWrites':0,'officialMappingApproval':'HOLD','expertApproval':'HOLD',
      'rightsApproval':'HOLD','rightsStatus':'UNKNOWN','publicationDecision':'HOLD','publishable':False}

MANIFEST_SHA256='5d999897ea078ef4b7ff8c698c406ffdeedb8885a1e49a2bc515932310c1bdad'
SCHEMA_SHA256='4aa772e4631f0dedbc3024384de5f14f82ddc0ca9dac254bd48238d9f0df9f9f'

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);args=parser.parse_args()
    try:print(json.dumps(validate(args.root),ensure_ascii=False,indent=2))
    except Exception as exc:
        print(json.dumps({'status':'FAIL','error':str(exc),'publishable':False},ensure_ascii=False));raise SystemExit(1)
