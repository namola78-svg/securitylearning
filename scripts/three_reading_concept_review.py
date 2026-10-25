"""Read-only source fidelity and held candidate validation; no semantic approval."""
from pathlib import Path
import argparse,hashlib,json
from content_integrity import strict_json,pointer,Checker,markdown_links
from content_schema_validation import dependencies,reject_external_refs,deny_retrieval
BASE=Path('content/reviews/industrial-three-reading-concepts-20261025')
PK='content/drafts/info-process-industrial-engineer/tables-keys/learning-package.json'
SL='content/drafts/info-process-industrial-engineer/tables-keys/select-reading/learning-supplement.json'
JN='content/reused/handbook-v47/sql-join/source-values.json'
INPUTS={PK,SL,JN,'content/drafts/info-process-industrial-engineer/tables-keys/lesson.ko.md','content/drafts/info-process-industrial-engineer/tables-keys/select-reading/lesson.ko.md','content/reused/handbook-v47/sql-join/reader.ko.md','content/reused/handbook-v47/sql-join/reference-projection.json','content/reused/handbook-v47/sql-join/display-cases.json','content/INFO_PROCESS_INDUSTRIAL_READING_PATH_20261025_V2.md'}
CATEGORIES={'R01':'SHARED_CORE_CANDIDATE','R02':'SHARED_CORE_CANDIDATE','R03':'NARROWER_APPLICATION_CANDIDATE','R04':'DIFFERENT_COURSE_CONTEXT',**{f'R{i:02}':'DISTINCTION_REQUIRED' for i in range(5,10)},'R10':'CROSS_CUTTING_EVIDENCE_CANDIDATE'}

def require(ok,message):
    if not ok:raise ValueError(message)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def blob(raw):return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def value_sha(value):return sha(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
def local(root,name):
    p=root/name;require(not p.is_symlink(),'SYMLINK_FORBIDDEN');p=p.resolve(strict=True);p.relative_to(root);return p

def sources(root):
    result=[]
    for path,kind,positions in [(PK,'concept',[f'/concepts/{i}' for i in range(4)]),(SL,'concept',[f'/concepts/{i}' for i in range(3)]),(JN,'concept',[f'/records/{i}/value' for i,r in enumerate(strict_json(local(root,JN))['records']) if r['value']['id'].startswith('editorial:concept:')]),(PK,'objective',['/objectives/4'])]:
        p=local(root,path);doc=strict_json(p)
        for ptr in positions:
            value=pointer(doc,ptr)
            result.append({'id':value['id'],'kind':kind,'sourcePath':path,'sourcePointer':ptr,'sourceGitBlobSha':blob(p.read_bytes()),'valueSha256':value_sha(value),'original':value,'programmeId':doc['programme']['id'] if path!=JN else None,'contextStatus':'PRESERVED_SOURCE_CONTEXT_NOT_OFFICIAL_ASSIGNMENT'})
    return result

def label(record):
    v=record['original'];return v.get('titleKo',v.get('prefLabel',{}).get('value',v.get('code')))
def definition(record):
    v=record['original'];return v.get('definitionKo',v.get('definition',v.get('text')))
def render(data):
    records={r['id']:r for r in data['sourceRecords']};url='https://github.com/namola78-svg/securitylearning/blob/'+data['baseHead']+'/'
    lines=['# 테이블·키 → SELECT → JOIN 개념 연결 검토','',
      '2026-10-25 Asia/Seoul · 원형 정의를 나란히 읽는 편집 검토 · 전문가/권리 승인/공식 매핑/공개 HOLD','',
      '공통 핵심 후보2건, 사례 적용 후보1건, 과정 맥락 구분1건, 반드시 구분할 항목5건, 검증 범위 지원 후보1건을 별도로 읽는다. 후보10건은 승인 관계나 새 학습 문항이 아니다. 의미 판정은 수행하지 않았다.','',
      '기존5패키지/196엔티티/607관계, SELECT 보충37엔티티/111관계, JOIN 재사용22ID/33선언참조와 기존29+4검토 건수는 그대로다. 이10건을 그 수에 소급 합산하지 않는다.','',
      '## 한눈에 보는 경계','', '| 항목 | 왼쪽 원형 | 오른쪽 원형 | 검토 분류 |','| --- | --- | --- |']
    for c in data['candidates']:lines+=['| '+c['code']+' | '+label(records[c['source']])+' | '+label(records[c['target']])+' | '+c['candidateKind']+' |']
    for c in data['candidates']:
        lines+=['','## '+c['code']+'. '+c['titleKo'],'', '후보 ID: `'+c['id']+'` · `'+c['candidateKind']+'` · PROPOSED','']
        for field,title in [('source','왼쪽'),('target','오른쪽')]:
            r=records[c[field]];v=r['original'];context='`'+r['programmeId']+'` / EDITORIAL_AUDIENCE_ONLY' if r['programmeId'] else '고정 교재 원래 단원 문맥; 새 과정 소속을 추론하지 않음'
            lines += ['### '+title+': '+label(r),'', '- 원래 ID: `'+r['id']+'` · 종류 `'+r['kind']+'`','- 원래 정의/목표: '+definition(r),'- 문맥: '+context,'- 원형: [고정 원문]('+url+r['sourcePath']+') · `'+r['sourcePointer']+'`','- 선택값 SHA-256: `'+r['valueSha256']+'`','']
            if v.get('sourceUnitIds'):lines+=['원래 단원 ID: '+', '.join('`'+x+'`' for x in v['sourceUnitIds']),'']
        lines+=['### 제안 근거와 유지할 경계','',c['rationaleKo'],'',c['boundaryKo'],'', '함께 읽을 본문: '+', '.join('[근거'+str(i+1)+']('+url+e['path']+('#'+e['fragment'] if e['fragment'] else '')+')' for i,e in enumerate(c['readingEvidence'])),'']
        if 'preservedReferenceEvidence' in c:
            e=c['preservedReferenceEvidence'];lines+=['기존 참조 원형: [SJQ04 원문]('+url+e['path']+') · `'+e['pointer']+'` → `'+e['value']+'`','',
              '이 참조의 범위 검토는 HOLD다. 원래 질문 ID `'+e['questionId']+'`, 답안·해설·개념 참조를 수정하지 않았다.','']
        lines+=['검토자 null · 판정 null · semanticEquivalenceApproved=false · canonicalRelationId=null.','']
    lines+=['## 남겨 둔 상태','',
      'JOIN 원고와6문항의 sourceUnitId 차이6건은 원형 보존/HOLD다. 원본 fixture 바이트는 없고 표시 SQL SHA는 선언값과0/6일치한다. 표시 자료 재구성6질의의 PASS를 원본 파일 동일성이나 현재 학습자 관찰로 바꾸지 않는다.','',
      '정보처리산업기사 공식 기준의 적용 판·세부 항목은 미확정이다. 정보처리기사 공식 출제범위·배점·난도·선수 관계를 가져오지 않는다. 공통 후보는 편집 질문이며 개념 병합·canonical 계층·공식 동등성 승인이 아니다.','',
      '[검토 범위와 재현](README.ko.md) · [기계 판독 자료](concept-review.json) · [입력 핀](inputs.json) · [구조 검사 결과](validation.json)','',
      '관계 PROPOSED · 전문가/공식 매핑/권리 승인/공개 HOLD · rightsStatus=UNKNOWN · publishable=false · canonical/학습 evidence 쓰기0.','']
    return '\n'.join(lines)

def validate(root):
    root=root.resolve();base=root/BASE;manifest=strict_json(local(root,BASE/'inputs.json'));data=strict_json(local(root,BASE/'concept-review.json'));profile=strict_json(local(root,BASE/'review.schema.json'))
    from jsonschema import Draft202012Validator
    from referencing import Registry
    versions=dependencies();reject_external_refs(profile);Draft202012Validator.check_schema(profile)
    for name,value,kind in [('inputs.json',manifest,'inputs'),('concept-review.json',data,'review')]:
        errors=list(Draft202012Validator({**profile,'$ref':'#/$defs/'+kind},registry=Registry(retrieve=deny_retrieval)).iter_errors(value));require(not errors,'REVIEW_SCHEMA_INVALID:'+name)
    pins=manifest['files'];require(len(pins)==len(INPUTS) and {p['path'] for p in pins}==INPUTS,'INPUT_PIN_COVERAGE')
    observed={}
    for pin in pins:
        raw=local(root,pin['path']).read_bytes();require(blob(raw)==pin['gitBlobSha'] and sha(raw)==pin['sha256'],'SOURCE_INPUT_CHANGED:'+pin['path']);observed[pin['path']]=sha(raw)
    require(data['sourceRecords']==sources(root),'SOURCE_RECORD_DRIFT')
    ids=[r['id'] for r in data['sourceRecords']];require(len(ids)==len(set(ids))==14,'SOURCE_ID_COLLISION');nodes={r['id']:r for r in data['sourceRecords']}
    require(data['programme']==strict_json(local(root,PK))['programme'],'PROGRAMME_CONTEXT_DRIFT')
    candidates=data['candidates'];codes=[c['code'] for c in candidates];require(len(codes)==len(set(codes))==10 and set(codes)==set(CATEGORIES),'CANDIDATE_COVERAGE')
    require(len({c['id'] for c in candidates})==10 and not ({c['id'] for c in candidates}&set(ids)),'CANDIDATE_ID_COLLISION')
    concepts={r['original']['code']:r['id'] for r in data['sourceRecords']}
    expected_pairs=[('C-TABLE','U-relational-data-model'),('C-REF','U-relational-data-model'),('C-COMPOSITE','C-KEY'),('C-TABLE','C10'),('C-ORDER','C-KEY'),('C-COLUMNS','S-SQL-DUPLICATES'),('C-REF','S-NULL-COMPARISON'),('C-PREDICATE','S-NULL-COMPARISON'),('C-TABLE','S-DB-ROWCOUNT'),('LO5','S-EVIDENCE-SCOPE')]
    checker=Checker(root);links=0
    for c in candidates:
        require(c['source'] in nodes and c['target'] in nodes,'DANGLING_COMPARISON_ENDPOINT')
        require(c['candidateKind']==CATEGORIES[c['code']],'CURATED_DISTINCTION_ESCALATION')
        expected=expected_pairs[int(c['code'][1:])-1];require((c['source'],c['target'])==(concepts[expected[0]],concepts[expected[1]]),'COMPARISON_PAIR_DRIFT')
        require(nodes[c['target']]['kind']=='concept' and nodes[c['source']]['kind']==('objective' if c['code']=='R10' else 'concept'),'COMPARISON_KIND_DOMAIN')
        for e in c['readingEvidence']:
            require(e['path'] in INPUTS,'UNPINNED_READING_EVIDENCE');checker.local(root,e['path']+('#'+e['fragment'] if e['fragment'] else ''),base/'concept-review.json','reading-evidence');links+=1
        if c['code']=='R09':
            e=c['preservedReferenceEvidence'];source=strict_json(local(root,e['path']));require(e['path']==JN and e['pointer']=='/records/0/value/questions/3/conceptIds/0' and pointer(source,e['pointer'])==e['value']==c['target'],'PRESERVED_COUNT_REFERENCE_DRIFT');require(e['questionId']==pointer(source,'/records/0/value/questions/3/id'),'PRESERVED_QUESTION_ID_DRIFT')
        else:require('preservedReferenceEvidence' not in c,'UNEXPECTED_COUNT_REFERENCE')
    join=strict_json(local(root,'content/reused/handbook-v47/sql-join/reference-projection.json'));cases=strict_json(local(root,'content/reused/handbook-v47/sql-join/display-cases.json'))
    require(len(join['sourceUnitDifferences'])==6 and all(x['decision']=='HOLD_PRESERVE_ORIGINAL_NO_OWNERSHIP_INFERENCE' for x in join['sourceUnitDifferences']),'JOIN_SOURCE_HOLD_DRIFT')
    require(len(cases['queries'])==6 and all(not q['originalQueryByteIdentityVerified'] and not q['displaySqlMatchesDeclaredQuerySha256'] for q in cases['queries']),'JOIN_QUERY_IDENTITY_DRIFT')
    require(local(root,BASE/'handoff.ko.md').read_text()==render(data),'HANDOFF_RENDER_DRIFT')
    for p in [base/'handoff.ko.md',base/'README.ko.md',root/'content/INFO_PROCESS_INDUSTRIAL_READING_PATH_20261025_V3.md']:
        from urllib.parse import urlsplit
        for ref in markdown_links(p.read_text()):
            if not urlsplit(ref).scheme:checker.local(p.parent,ref,p,'review-link');links+=1
    require(not checker.errors,'LOCAL_LINK_FAILURE:'+str(checker.errors))
    for path,digest in observed.items():require(sha(local(root,path).read_bytes())==digest,'SOURCE_CHANGED_DURING_REVIEW')
    return {'status':'PASS','scope':'SOURCE_FIDELITY_STRUCTURE_AND_CURATED_BOUNDARY_GUARDS_NOT_SEMANTIC_APPROVAL','sourceRecords':14,'sourceConcepts':13,'sourceObjectives':1,'reviewCandidates':10,'sharedCoreCandidates':2,'narrowerApplicationCandidates':1,'differentContextCandidates':1,'distinctionRequired':5,'crossCuttingEvidenceCandidates':1,'schemaDocuments':2,'dependencies':versions,'localLinksChecked':links,'sourceInputSha256':observed,'sourceUnitDifferencesOnHold':6,'newSqlCases':0,'newAuthoredQuestions':0,'canonicalWrites':0,'learnerEvidenceWrites':0,'semanticApproval':'HOLD','officialMappingApproval':'HOLD','expertApproval':'HOLD','rightsStatus':'UNKNOWN','publicationDecision':'HOLD','publishable':False}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);args=parser.parse_args()
    try:result=validate(args.root);code=0
    except Exception as exc:result={'status':'FAIL','errorType':type(exc).__name__,'error':str(exc),'publishable':False};code=1
    print(json.dumps(result,ensure_ascii=False,indent=2));raise SystemExit(code)
