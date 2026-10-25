"""Read-only union of TA07 workbook and TD07 package; no cross-scope approval."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re

DIR=Path('content/integrations/sw-learning-path-20261026')
TA=Path('content/drafts/sw-weakness/object-authorization')
TD=Path('content/drafts/sw-weakness/upload-metadata')
WB=TA/'report-workbook'
COMMON='2006a63a2619ac45f83af6939f87a984d869c620'
TA_HEAD='f96de98b0b0a9d58f7ad41807ad890386089a5b6'
TD_HEAD='49647b4bc4be84bfb191983bd942d5b3ba967ce7'


def require(ok,msg):
    if not ok:raise ValueError(msg)


def strict(text):
    def pairs(items):
        d={}
        for k,v in items:
            require(k not in d,'DUPLICATE_JSON_KEY');d[k]=v
        return d
    def reject(value):raise ValueError('NONFINITE_JSON:'+value)
    return json.loads(text,object_pairs_hook=pairs,parse_constant=reject)


def canonical(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def local(root,path):
    f=(root/path).resolve();require(f.is_relative_to(root.resolve()),'NONLOCAL_PATH');require(f.is_file(),'MISSING_FILE:'+str(path));return f

def read(root,path):return strict(local(root,path).read_text())
def sha(raw):return hashlib.sha256(raw).hexdigest()
def blob(raw):return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()


def build(root):
    root=root.resolve();ta=read(root,TA/'learning-package.json');td=read(root,TD/'learning-package.json')
    workbook=read(root,WB/'worksheet.json');nav=read(root,'content/bridges/handbook-v47/package-extension-v7.json')
    ar=read(root,TA/'execution.receipt.json');mr=read(root,TD/'execution.receipt.json')
    require(ta['programme']['id']==td['programme']['id']=='prog:sw_weakness_diagnostician','PROGRAMME_ID')
    require(ta['programme']['type']==td['programme']['type']=='program','PROGRAMME_TYPE')
    sw=next(r for r in nav['programmes'] if r['programmeId']=='prog:sw_weakness_diagnostician')
    require({p['packageId'] for p in sw['repositoryPackages']}=={ta['packageId'],td['packageId']},'SW_PACKAGE_INDEX')
    require(len(nav['objectivePaths'])==26,'PRESERVED_OBJECTIVE_PATH_COUNT')
    all_packages=[read(root,item['path']) for row in nav['programmes'] for item in row['repositoryPackages']]
    all_ids=[e['id'] for package in all_packages for e in package['entities']]
    require(len(all_packages)==7 and len(all_ids)==len(set(all_ids))==250 and
            sum(len(package['relations']) for package in all_packages)==816,'GLOBAL_PACKAGE_COUNTS')
    require(sum(bool(row['repositoryPackages']) for row in nav['programmes'])==6,'PACKAGE_PROGRAMME_COUNT')

    ids=[e['id'] for p in [ta,td] for e in p['entities']]
    require(len(ids)==len(set(ids))==54,'SW_ENTITY_ID_COLLISION')
    require(workbook['exerciseId']==read(root,TA/'practice.ko.json')['exercise']['id'] and workbook['learnerState']=='NOT_OBSERVED','WORKBOOK_BINDING')
    concepts=[]
    for package,folder in [(ta,TA),(td,TD)]:
        for c in package['concepts']:
            concepts.append({'editorialId':c['id'],'labelKo':c['titleKo'],'definitionKo':c['definitionKo'],
              'packageId':package['packageId'],'sourceFile':str(folder/'learning-package.json'),
              'sourcePointer':'/concepts/'+str(package['concepts'].index(c)),
              'treatment':'PRESERVED_DEFINITION_NOT_NEW_EQUIVALENCE_OR_PREREQUISITE',
              'reviewer':None,'decision':None,'canonicalId':None,'semanticEquivalenceApproved':False})
    require(len({c['editorialId'] for c in concepts})==6,'CONCEPT_IDS')
    cases=[]
    for i,obs in enumerate(ar['staticObservations'][:4]):
        cases.append({'code':obs['case'],'kind':'OBJECT_READ_AUTHORIZATION_MODEL',
          'recordedObserved':obs['observed'],'sourceFile':str(TA/'execution.receipt.json'),'sourcePointer':'/staticObservations/'+str(i),
          'originalExecutionState':'NOT_RUN','uploadAuthorization':'NOT_EVALUATED','fileContentSafety':'NOT_EVALUATED',
          'unsupportedInference':'D7 read 판정을 업로드 허가나 파일 내용 안전성으로 전용하지 않는다.'})
    for i,obs in enumerate(mr['observations'][:4]):
        require(obs['observed']['fileContentSafety']==obs['observed']['uploadAuthorization']=='NOT_EVALUATED','METADATA_SCOPE_ESCALATION')
        cases.append({'code':obs['code'],'kind':'UPLOAD_METADATA_CONTRACT_MODEL','input':obs['input'],
          'recordedObserved':obs['observed'],'sourceFile':str(TD/'execution.receipt.json'),'sourcePointer':'/observations/'+str(i),
          'originalExecutionState':mr['originalCaseExecutionState'],'uploadAuthorization':'NOT_EVALUATED','fileContentSafety':'NOT_EVALUATED',
          'unsupportedInference':'메타데이터 ALLOW/REJECT를 파일 내용 안전·악성·업로드 인가 판정으로 전용하지 않는다.'})
    require([c['code'] for c in cases]==['G1','G2','G3','G4','P1','P2','P3','P4'],'CASE_COVERAGE')
    require(ar['actualApplicationExploit']==ar['concurrencyAndCache']=='NOT_RUN' and
            mr['actualUpload']==mr['actualFileContentSafety']==mr['actualUploadAuthorization']=='NOT_RUN','ACTUAL_EXECUTION_ESCALATION')
    return {'format':'securitylearning.sw-learning-path-integration','formatRevision':1,'preparedOn':'2026-10-26',
      'sourceHeads':{'ta07WorkbookPr126':TA_HEAD,'td07PackagePr128':TD_HEAD,'commonPr123':COMMON},
      'programmeId':'prog:sw_weakness_diagnostician','programmeType':'program',
      'steps':[{'order':1,'titleKo':'현재 주체와 D7 read 권한 구분','path':str(TA/'lesson.ko.md'),'packageId':ta['packageId']},
               {'order':2,'titleKo':'원본·합성 관찰·미실행을 나눈 보고서 작성','path':str(WB/'workbook.ko.md'),'exerciseId':workbook['exerciseId']},
               {'order':3,'titleKo':'업로드 메타데이터의 정확한 자료형·경계 구분','path':str(TD/'lesson.ko.md'),'packageId':td['packageId']},
               {'order':4,'titleKo':'두 단원의 판정 범위를 아래 비교표로 점검','path':str(DIR/'STUDY_PATH.ko.md')}],
      'readingOrderKind':'EDITORIAL_SUGGESTION_NOT_OFFICIAL_PREREQUISITE',
      'conceptDefinitions':concepts,'caseComparisons':cases,
      'revocationExamples':{'serial':ar['serialRevocation'],'ownerGrantSurvives':ar['dualRoleRevocation'],
         'scope':'PRESERVED_SERIAL_MODEL_OBSERVATIONS_NOT_UPLOAD_AUTHORIZATION_OR_CONCURRENCY_PROOF'},
      'counts':{'programmes':7,'independentPackages':7,'programmesWithPackages':6,'completedProgrammes':0,
         'allPackageEntities':250,'allPackageInternalRelations':816,'allPackageObjectivePaths':26,
         'swPackages':2,'swEntities':54,'swInternalRelations':209,'swObjectives':5,
         'workbookAddedPackages':0,'newGraphEntitiesInThisIntegration':0,'newSemanticCandidates':0},
      'learnerState':'NOT_OBSERVED','score':None,'newTeachingExecutionsByThisValidator':0,
      'actualApplicationExploit':'NOT_RUN','actualUpload':'NOT_RUN','actualFileContentSafety':'NOT_RUN',
      'actualUploadAuthorization':'NOT_RUN','concurrencyAndCache':'NOT_RUN',
      'canonicalWrites':0,'learnerEvidenceWrites':0,'officialMappings':[],
      'expertApproval':'HOLD','rightsApproval':'HOLD','rightsStatus':'UNKNOWN','publicationDecision':'HOLD','publishable':False}


def render(data):
    lines=['# SW보안약점진단원 학습 경로 — TA07·워크북·TD07','',
      '두 독립 패키지와 기존 보고서 워크북을 함께 읽는 편집 안내다. 순서는 공식 선수 관계·수료 기준이 아니다. 내부 program 분류와 기존 ID·원고·검증 근거를 보존한다.','',
      '## 읽고 작성할 순서','']
    import os
    for s in data['steps']:
        relative=os.path.relpath(s['path'],str(DIR)).replace('\\','/')
        lines.append(str(s['order'])+'. ['+s['titleKo']+']('+relative+')')
    lines+=['','[TA07 문제·실습](../../drafts/sw-weakness/object-authorization/practice.ko.json) · [TA07 카드](../../drafts/sw-weakness/object-authorization/flashcards.ko.json) · [TD07 문제·실습](../../drafts/sw-weakness/upload-metadata/practice.ko.json) · [TD07 카드](../../drafts/sw-weakness/upload-metadata/flashcards.ko.json) · [기존7패키지 탐색 V7](../../bridges/handbook-v47/PACKAGES_V7.ko.md)','',
      '## 서로 다른 판정을 한 결과로 합치지 않기','',
      '| 구분 | TA07 객체별 인가 | TD07 메타데이터 계약 |','| --- | --- | --- |',
      '| 질문 | 현재 주체가 D7에 read를 할 수 있는가? | .pdf 문자열과 size 값이 명시한 계약을 만족하는가? |',
      '| 근거 | 신뢰된 세션·현재 소유권 또는 검토자 배정이라는 합성 가정 | 확장자 문자열 .pdf·bool 제외 정확한 int·1~1048576 포함 |',
      '| 허용의 뜻 | 가상 모델의 해당 대상 read 허용 | 메타데이터 계약 통과 |',
      '| 별도 미평가 | 업로드 인가·실제 파일 내용 안전성 | 업로드 인가·실제 파일 내용 안전성 |',
      '| 실제 환경 | 실제 인증/HTTP/DB·동시 철회·캐시 NOT_RUN | 실제 업로드/저장/다운로드·파일 내용/악성·업로드 인가 NOT_RUN |','',
      'G1의 문서 읽기 허용은 업로드 행위 허가가 아니다. G4의 읽기 거절은 파일이 악성이라는 판정이 아니다. P1의 메타데이터 통과도 파일 안전성·업로드 주체 권한을 확인하지 않는다. P2의 크기 거절은 악성 판정이 아니다. P4의 true를1로 바꾸어 읽으면 원래 계약의 자료형을 잃는다.','',
      '## 기존 기록에서 읽은 비교 사례','',
      '이 표는 부모 receipt를 읽은 과거 합성 관찰이다. 이 안내의 검증기는 교육 모델을 실행하지 않는다. 원본 TA07·TD07 사례는 미실행 상태를 유지한다.','',
      '| 사례 | 기존 합성 관찰 | 원본 상태 | 허용하지 않는 확대 해석 |','| --- | --- | --- | --- |']
    for c in data['caseComparisons']:
        if c['kind']=='OBJECT_READ_AUTHORIZATION_MODEL':
            result=c['recordedObserved']['response']['code']+' / bodyLoads='+str(c['recordedObserved']['trace']['bodyLoads'])
        else:
            size=json.dumps(c['input']['size'],ensure_ascii=False)
            result='size='+size+' / '+c['recordedObserved']['metadataDecision']+' / '+c['recordedObserved']['reason']
        lines.append('| '+c['code']+' | '+result+' | '+c['originalExecutionState']+' | '+c['unsupportedInference']+' |')
    lines+=['','## 철회와 소유권 중첩','',
      '같은 reviewer7/D7의 직렬 모델 기록은 ALLOW→DENY다. owner7/D7은 검토자 배정을 철회해도 소유권이 남아 ALLOW→ALLOW다. G4 거절은 현재 소유권도 배정도 없다는 전제에서 읽는다. 이 기록은 동시 철회·캐시 일관성이나 업로드 인가를 보장하지 않는다.','',
      '## 원형 개념과 ID','',
      '아래는 기존 정의의 재사용 안내다. 두 단원의 개념을 sameAs·정식 계층·선수·새 의미 후보로 연결하지 않는다.','',
      '| 기존 편집 개념 | 정의 |','| --- | --- |']
    for c in data['conceptDefinitions']:lines.append('| '+c['labelKo']+' (`'+c['editorialId']+'`) | '+c['definitionKo']+' |')
    lines+=['','## 보고서에 남길 구분','',
      '대상과 행위 → 현재 주체/권한 조건 → 입력 계약의 조건 → 코드에서 보이는 사실 → 해당 합성 모델의 관찰 → 실제 파일/서비스/인가의 미실행 범위 순서로 적는다. TA07 워크북의 빈 답안과 관찰 칸은 학습자가 작성하기 전까지 미기록 상태다. 예시 답안을 학습자 수행·점수로 저장하지 않는다.','',
      '이 통합으로 새 패키지·문항·온톨로지 엔티티가 늘지 않는다. 기존7패키지/250편집 엔티티/816내부 관계/26목표 경로 중 SW는2패키지/54엔티티/209관계/5목표다. 패키지 보유 과정6·전체 완성 과정0·정보처리기사 후보17모듈 집계를 유지한다.','',
      '[통합 범위·재현](README.ko.md) · [기계 판독 경로](index.json) · [고정 부모/보존](lineage.json) · [이번 검증](validation.json)','',
      '공식 매핑·canonical ID·전문가·권리 확인·공개 HOLD, 권리 UNKNOWN·검토자/판정=null·publishable=false.','']
    return '\n'.join(lines)


def validate(root):
    root=Path(root).resolve();raw=local(root,DIR/'inputs.json').read_bytes()
    require(sha(raw)==INPUTS_SHA256,'INPUTS_CHANGED');pins=strict(raw.decode());observed={}
    for pin in pins['files']:
        require(pin['path'] not in observed,'DUPLICATE_INPUT_PIN');b=local(root,pin['path']).read_bytes()
        require(sha(b)==pin['sha256'] and blob(b)==pin['gitBlobSha'],'PARENT_INPUT_CHANGED:'+pin['path']);observed[pin['path']]=pin['sha256']
    lineage=read(root,DIR/'lineage.json')
    require(lineage==pins['lineage'],'LINEAGE_DRIFT')
    actual=read(root,DIR/'index.json');expected=build(root)
    require(canonical(actual)==canonical(expected),'INDEX_DRIFT_OR_JSON_TYPE_CHANGE')
    require(local(root,DIR/'STUDY_PATH.ko.md').read_text()==render(expected),'PATH_RENDER_DRIFT')
    # Existing validators are imported only through their read-only entry points.
    from sw_report_workbook import validate as workbook_review
    from six_package_navigation import validate as navigation_review
    from sw_upload_metadata_review import validate_package as metadata_structure
    wb=workbook_review(root);nav=navigation_review(root);td=metadata_structure(root)
    require(wb['status']==nav['status']=='PASS' and td['counts']['entities']==24,'PRESERVED_PROFILE_FAILED')
    links=0
    for p in [DIR/'README.ko.md',DIR/'STUDY_PATH.ko.md']:
        for target in re.findall(r'(?<!!)\[[^\]]+\]\(([^)]+)\)',local(root,p).read_text()):
            if target.startswith(('http:','https:','#')):continue
            local(root,p.parent/target.split('#')[0]);links+=1
    for p,h in observed.items():require(sha(local(root,p).read_bytes())==h,'INPUT_CHANGED_DURING_READ')
    return {'status':'PASS','scope':'READ_ONLY_SW_WORKBOOK_AND_METADATA_PACKAGE_INTEGRATION',
      'parentInputFiles':len(observed),'sourceHeads':actual['sourceHeads'],'counts':actual['counts'],
      'schemaDocuments':{'workbook':1,'preservedNavigation':15,'metadataPackagePracticeCards':3,'total':19},
      'comparisonCases':8,'conceptDefinitionsPreserved':6,'localLinks':links,
      'newTeachingExecutionsByThisValidator':0,'learnerState':'NOT_OBSERVED','score':None,
      'actualApplicationExploit':'NOT_RUN','actualUpload':'NOT_RUN','actualFileContentSafety':'NOT_RUN',
      'actualUploadAuthorization':'NOT_RUN','concurrencyAndCache':'NOT_RUN',
      'canonicalWrites':0,'learnerEvidenceWrites':0,'officialMappingApproval':'HOLD','expertApproval':'HOLD',
      'rightsApproval':'HOLD','rightsStatus':'UNKNOWN','publicationDecision':'HOLD','publishable':False}

INPUTS_SHA256='5b2ca23ebdfeff1bb5584b378569f6e63dab45cfd84eaa0b2283222e7101c88e'

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);args=p.parse_args()
    try:print(json.dumps(validate(args.root),ensure_ascii=False,indent=2))
    except Exception as exc:
        print(json.dumps({'status':'FAIL','error':str(exc),'publishable':False},ensure_ascii=False));raise SystemExit(1)
