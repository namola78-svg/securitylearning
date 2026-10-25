"""Read-only bridge extension for the fifth fixed authoring package.

Does not execute examples, change old four-package review profiles, assign
canonical IDs, or approve semantic equivalence or official exam coverage.
"""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from four_package_ontology_review import held, local, pointer, require, strict_json, run as four_review
from handbook_programme_bridge import validate as bridge_review

DIRECTORY=Path('content/reviews/five-package-extension-20261025')
NAV=Path('content/bridges/handbook-v47/package-extension-v5.json')
PAGE=Path('content/bridges/handbook-v47/PACKAGES_V5.ko.md')
NEW=Path('content/drafts/info-process-industrial-engineer/tables-keys')
PID='cred:info_process_industrial_engineer'
STATUS=Path('content/SEVEN_PROGRAMME_CONTENT_STATUS_20261025_V5.json')
KINDS={'lesson':1,'objective':5,'block':5,'scenario-evidence':4,'question':8,
       'explanation':8,'flashcard':6,'practice':1,'concept':4,'reference':2}
# The fifth package explicitly allows explanatory blocks to cite its synthetic evidence.
# This does not change the four-package profile or any canonical predicate contract.
DOMAINS={
 'contains':({'lesson'},set(KINDS)-{'lesson'}),
 'targetsObjective':({'block','question','flashcard','practice'},{'objective'}),
 'usesConcept':({'block','question','flashcard','practice'},{'concept'}),
 'usesEvidence':({'block','question','practice'},{'scenario-evidence'}),
 'hasExplanation':({'question'},{'explanation'}),
 'citesPrimarySource':({'block'},{'reference'})}


def read(root,path):return strict_json(local(root,str(path)).read_text(encoding='utf-8'))
def value_sha(value):return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def blob(raw):return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()


def inspect_new(root):
    package=read(root,NEW/'learning-package.json');held(package)
    require(package['programme']['id']==PID and package['programme']['type']=='credential'
       and package['programme']['bindingKind']=='EDITORIAL_AUDIENCE_ONLY'
       and package['programme']['officialCriterionVersion'] is None,'NEW_PROGRAMME_SCOPE')
    require(package['officialMappings']==[] and package['reviewer'] is None and package['expertApproval']=='HOLD','NEW_APPROVAL_ESCALATION')
    require(all(type(package[k]) is int and package[k]==0 for k in ['canonicalWrites','learnerEvidenceWrites','newRuntimeExecutions']),'NEW_WRITE_OR_RUNTIME_CLAIM')
    nodes=package['entities'];ids={n['id']:n for n in nodes}
    require(len(ids)==len(nodes)==44 and Counter(n['kind'] for n in nodes)==KINDS,'NEW_ENTITY_COUNTS_OR_DUPLICATE')
    for n in nodes:
        held(n);require(n['canonicalId'] is None and n['reviewState']=='PROPOSED','NEW_ENTITY_ESCALATION')
        require(n['id'].startswith('editorial:'+n['kind']+':'),'NEW_ENTITY_NAMESPACE')
        path=local(root,str(NEW/n['locator']['file']));path.resolve().relative_to((root/NEW).resolve())
        if 'jsonPointer' in n['locator']:
            require(pointer(read(root,NEW/n['locator']['file']),n['locator']['jsonPointer'])['id']==n['id'],'NEW_LOCATOR_DRIFT')
        else:
            import re
            require(re.findall(r'<a\s+id="([^"]+)"',path.read_text()).count(n['locator']['fragment'])==1,'NEW_ANCHOR_DRIFT')
    triples=set()
    for edge in package['relations']:
        s,p,t=edge['source'],edge['predicate'],edge['target']
        require(s in ids and t in ids and s!=t and (s,p,t) not in triples,'NEW_DANGLING_SELF_OR_DUPLICATE_EDGE')
        require(p in DOMAINS and ids[s]['kind'] in DOMAINS[p][0] and ids[t]['kind'] in DOMAINS[p][1],'NEW_RELATION_DIRECTION_OR_TYPE')
        require(edge['state']=='PROPOSED' and edge['canonicalRelationId'] is None and edge['officialMapping'] is False,'NEW_RELATION_ESCALATION')
        triples.add((s,p,t))
    require(len(triples)==142,'NEW_RELATION_COUNT')
    require(package['counts']=={'entities':44,'relations':142,'objectives':5,'blocks':5,'scenarioEvidence':4,'questions':8,'explanations':8,'cards':6,'exercises':1,'concepts':4,'references':2},'NEW_DECLARED_COUNT_DRIFT')
    lesson=next(n['id'] for n in nodes if n['kind']=='lesson')
    require({t for s,p,t in triples if s==lesson and p=='contains'}==set(ids)-{lesson},'NEW_LESSON_COVERAGE')
    rights=package['assetReviewRecords'];require(Counter(r['entityId'] for r in rights)==Counter(ids.keys()),'NEW_RIGHTS_COVERAGE')
    for r in rights:
        require(r['status']=='UNKNOWN' and r['verificationDecision']=='HOLD' and r['rightsholder'] is None
          and r['reviewer'] is None and r['decision'] is None and r['licenseOrPermissionBasis'] is None
          and all(x is None for x in r['allowedActions'].values()) and r['publishable'] is False
          and r['publicationDecision']=='HOLD','NEW_RIGHTS_ESCALATION')
    for f in package['files']:
        p=local(root,str(NEW/f['path']));p.resolve().relative_to((root/NEW).resolve())
        require(hashlib.sha256(p.read_bytes()).hexdigest()==f['sha256'],'NEW_FILE_HASH')
    practice=read(root,NEW/'practice.ko.json');held(practice)
    require(practice['programmeId']==PID and len(practice['questions'])==8,'NEW_PRACTICE_OWNER')
    require(practice['scoring']=={'scored':False,'passThreshold':None,'automaticGrading':False,'learnerEvidenceWrites':0},'NEW_SCORING_ESCALATION')
    answers=local(root,str(NEW/'answers.ko.md')).read_text();paths=[]
    for q in [*practice['questions'],practice['exercise']]:
        require(q['id'] in ids and q['scored'] is False and q['automaticGrading'] is False,'NEW_ASSESSMENT_OWNER')
        for field,pred in [('objectiveIds','targetsObjective'),('conceptIds','usesConcept'),('scenarioEvidenceIds','usesEvidence')]:
            require(q[field] and len(set(q[field]))==len(q[field]) and {t for s,p,t in triples if s==q['id'] and p==pred}==set(q[field]),'NEW_ASSESSMENT_GRAPH_DRIFT')
        if ids[q['id']]['kind']=='question':
            ex=next(n['id'] for n in nodes if n['kind']=='explanation' and n['code']==q['code'])
            require({t for s,p,t in triples if s==q['id'] and p=='hasExplanation'}=={ex},'NEW_EXPLANATION_PAIR')
            require(q['modelAnswer'] in answers and q['explanation'] in answers and all(c in answers for c in q['answerCriteria']),'NEW_ANSWER_DRIFT')
    for obj in package['objectives']:
        owners={kind:[n['id'] for n in nodes if n['kind']==kind and (n['id'],'targetsObjective',obj['id']) in triples] for kind in ['block','question','flashcard','practice']}
        require(all(owners.values()),'NEW_OBJECTIVE_PATH_GAP');paths.append({'objectiveId':obj['id'],**owners})
    return {'packageId':package['packageId'],'programmeId':PID,'entityIds':[n['id'] for n in nodes],
      'predicateCounts':dict(sorted(Counter(p for s,p,t in triples).items())),
      'conceptDefinitions':package['concepts'],'objectivePaths':paths,'contextReferences':package['references']}


def navigation(root):
    bridge=read(root,'content/bridges/handbook-v47/bridge.json');status=read(root,STATUS);held(status)
    packages={d['programmeId']:d['path'] for d in status['authoringPackages']}
    require(len(packages)==5 and status['totals']['allProgrammeAuthoringPackages']==5,'V5_PACKAGE_COUNT')
    rows=[]
    for old in bridge['programmes']:
        row={k:old[k] for k in ['programmeId','nameKo','type','uiCourseId','readingIds','candidateModulePaths']}
        row.update(readingPage='content/bridges/handbook-v47/courses/'+old['uiCourseId']+'.ko.md',
          officialCriterionVersion=None,complete=False,overallSyllabusProgressPercent=None,repositoryPackages=[])
        if old['programmeId'] in packages:
            path='content/'+packages[old['programmeId']];pkg=read(root,path)
            require(pkg['programme']['id']==row['programmeId'] and pkg['programme']['type']==row['type'],'NAV_PACKAGE_AUDIENCE')
            row['repositoryPackages']=[{'path':path,'packageId':pkg['packageId'],'blobSha':blob(local(root,path).read_bytes())}]
        rows.append(row)
    require(len(rows)==7 and Counter(r['type'] for r in rows)=={'credential':6,'program':1},'NAV_PROGRAMME_TYPES')
    return {'format':'securitylearning.seven-programme-package-extension','formatRevision':5,
      'basis':{'bridgePr':114,'bridgeHead':'19a140b211de943bdfab4ef1480d1c32d433a50b','reviewPr':116,'reviewHead':'afa02a548ebee6d64a773979d2fe3d50bec6061b','packagePr':117,'packageHead':'0d28a9d4dfdc30f32fccedfe0ef538c962eb6556'},
      'scope':'EDITORIAL_NAVIGATION_ONLY_NOT_OFFICIAL_COVERAGE','programmes':rows,
      'counts':{'programmes':7,'credentials':6,'programs':1,'reusedReadings':14,'packages':5,'legacyCandidateModules':17,'completedProgrammes':0},
      'canonicalWrites':0,'learnerEvidenceWrites':0,'officialMappings':[],'expertApproval':'HOLD','rightsStatus':'UNKNOWN','publicationDecision':'HOLD','publishable':False}


def page(nav):
    lines=['# 7개 과정 읽기 안내 V5 — 다섯 번째 과정 패키지 연결','',
      '기존 교재47판의 과정별 원고14개와 별도 집필 패키지5개를 함께 찾는 탐색 색인이다. 원고·문항을 새로 집필하거나 중복 집계한 결과가 아니다. 전체 완성 과정0, 공식 목차·완성률 미확정이다.','',
      '| 과정 | 유형 | 교재 적용 원고 | 별도 패키지 | 기존 후보 모듈 |','| --- | --- | --- | --- | --- |']
    for r in nav['programmes']:
        reading='[2편](courses/'+r['uiCourseId']+'.ko.md)'
        link='0'
        if r['repositoryPackages']:
            d=r['repositoryPackages'][0];path=Path(d['path']).parent
            link='[1개](../../'+str(path.relative_to('content'))+'/lesson.ko.md)'
        lines.append('| '+r['nameKo']+' | '+r['type']+' | '+reading+' | '+link+' | '+str(len(r['candidateModulePaths']))+' |')
    lines+=['','정보처리산업기사의 새 장비·회차 테이블/키 패키지는 기존 SQL 입문·TD06을 읽은 뒤 작성한 별도 사례다. 정보처리기사의 공식 기준 판·세부 항목·배점을 가져오지 않는다. 공통 개념 연결은 후보이며 동일성·선수 관계·공식 출제 승인으로 바꾸지 않는다.','',
      '고정된 [기존 탐색](README.md)과 [네 패키지 온톨로지 검토](../../reviews/four-package-ontology-20261025/README.ko.md)는 원형을 보존했다. [다섯 패키지 연결 검토](../../reviews/five-package-extension-20261025/README.ko.md) · [현황 V5](../../SEVEN_PROGRAMME_CONTENT_STATUS_20261025_V5.md).','',
      '관계 PROPOSED·권리 UNKNOWN·전문가/공식 매핑/권리 확인/공개 HOLD·publishable=false. 이 색인은 runtime DTO·UI 진척률·학습자 성취 근거가 아니다.','']
    return '\n'.join(lines)


def extension(root):
    new=inspect_new(root)
    previous=read(root,'content/reviews/four-package-ontology-20261025/semantic-review.json')
    graph=read(root,'content/reviews/four-package-ontology-20261025/graph-audit.json')
    oldids=[e['id'] for p in graph['packages'] for e in p['entities']]
    require(len(set(oldids+new['entityIds']))==196,'FIVE_PACKAGE_DUPLICATE_ID')
    source=read(root,NEW/'source-context.snapshot.json');connections=read(root,NEW/'concept-connections.json');held(connections)
    require(connections['expertApproval']=='HOLD' and connections['officialMappings']==[] and connections['officialCriterionVersion'] is None,'CONTEXT_APPROVAL_ESCALATION')
    pool={c['original']['id']:c for c in previous['existingConcepts'] if c['kind']=='HANDBOOK_EDITORIAL'}
    candidates=[]
    for i,edge in enumerate(connections['connections']):
        require(edge['source'] in {c['id'] for c in new['conceptDefinitions']} and edge['target'] in pool,'CONTEXT_ENDPOINT')
        target=pointer(source,edge['targetSnapshotPointer'])
        require(target['id']==edge['target'] and value_sha(target)==edge['targetValueSha256'] and target==pool[edge['target']]['original'],'CONTEXT_SOURCE_DISAGREEMENT')
        require(edge['predicate']=='relatedEditorialContext' and edge['state']=='PROPOSED' and edge['canonicalRelationId'] is None and edge['officialMapping'] is False,'CONTEXT_RELATION_ESCALATION')
        require(edge['candidateKind'] in {'SHARED_CORE_CANDIDATE','NARROWER_APPLICATION_CANDIDATE','DIFFERENT_COURSE_CONTEXT'},'CONTEXT_KIND')
        candidates.append({'originalPointer':'/connections/'+str(i),'original':edge,
          'existingDefinitionKey':pool[edge['target']]['key'],'existingDefinitionPointer':pool[edge['target']]['sourcePointer'],
          'reviewer':None,'decision':None,'semanticEquivalenceApproved':False,'officialMappingApproved':False,'state':'PROPOSED','publishable':False})
    require(len(candidates)==4 and len({e['original']['source'] for e in candidates})==4,'CONTEXT_COVERAGE')
    return {'format':'securitylearning.five-package-extension-audit','formatRevision':1,
      'preservedFourPackageCounts':{'entities':152,'relations':465,'semanticCandidates':29},
      'newPackage':new,'newContextCandidates':candidates,'preservedDistinctions':connections['distinctions'],
      'totals':{'packages':5,'entities':196,'internalRelations':607,'packageConcepts':16,'preservedSemanticCandidates':29,'newContextCandidates':4,'semanticIdentityApprovals':0},
      'officialMappings':[],'canonicalWrites':0,'learnerEvidenceWrites':0,'reviewer':None,'decision':None,'expertApproval':'HOLD','rightsStatus':'UNKNOWN','publicationDecision':'HOLD','publishable':False}


def run(root):
    root=root.resolve();pins=read(root,DIRECTORY/'inputs.json');observed={}
    for rec in pins['files']:
        require(rec['path'] not in observed,'DUPLICATE_EXTENSION_PIN')
        raw=local(root,rec['path']).read_bytes();h=hashlib.sha256(raw).hexdigest()
        require(h==rec['sha256'] and blob(raw)==rec['gitBlobSha'],'EXTENSION_INPUT_CHANGED:'+rec['path']);observed[rec['path']]=h
    require(pins['reviewBaseHead']=='afa02a548ebee6d64a773979d2fe3d50bec6061b' and pins['packageSourceHead']=='0d28a9d4dfdc30f32fccedfe0ef538c962eb6556','EXTENSION_SOURCE_HEAD')
    require(len(pins['importedPackageFiles'])==28 and len(set(pins['importedPackageFiles']))==28 and set(pins['importedPackageFiles'])<=set(observed),'EXTENSION_IMPORT_COVERAGE')
    old=four_review(root);require(old['status']=='PASS','PRESERVED_FOUR_REVIEW_FAILED')
    bridge=bridge_review(root);require(bridge['status']=='PASS','PRESERVED_BRIDGE_FAILED')
    require(read(root,NAV)==navigation(root),'NAVIGATION_DRIFT')
    require(local(root,str(PAGE)).read_text()==page(navigation(root)),'RENDERED_NAVIGATION_DRIFT')
    require(read(root,DIRECTORY/'extension-audit.json')==extension(root),'EXTENSION_AUDIT_DRIFT')
    for name,h in observed.items():require(hashlib.sha256(local(root,name).read_bytes()).hexdigest()==h,'EXTENSION_INPUT_CHANGED_DURING_RUN')
    return {'status':'PASS','scope':'FIVE_PACKAGE_EDITORIAL_NAVIGATION_AND_CONTEXT_EXTENSION_ONLY','packages':5,'entities':196,'internalRelations':607,
      'packageConcepts':16,'newObjectivePaths':5,'preservedSemanticCandidates':29,'newContextCandidates':4,'sourceFiles':len(observed),
      'importedFilesPreserved':28,'programmeRows':7,'reusedReadings':14,'semanticIdentityApprovals':0,'newTeachingExecutions':0,
      'officialMappingApprovals':0,'canonicalWrites':0,'learnerEvidenceWrites':0,'expertApproval':'HOLD','rightsStatus':'UNKNOWN','publicationDecision':'HOLD','publishable':False}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);args=parser.parse_args()
    try:result=run(args.root);code=0
    except (ValueError,KeyError,TypeError,IndexError,OSError,StopIteration) as exc:result={'status':'FAIL','error':str(exc),'publishable':False};code=1
    print(json.dumps(result,ensure_ascii=False,indent=2));return code


if __name__=='__main__':raise SystemExit(main())
