"""Faithful, held projection of a fixed handbook JOIN reading. No canonical writes."""
from pathlib import Path
from html.parser import HTMLParser
import argparse,hashlib,json
from urllib.parse import urlsplit
from content_integrity import strict_json,pointer,markdown_links,Checker
from content_schema_validation import dependencies,reject_external_refs,deny_retrieval

DIRECTORY=Path('content/reused/handbook-v47/sql-join')


def require(ok,code):
    if not ok:raise ValueError(code)
def value_sha(value):return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()


class Node:
    def __init__(self,tag='',attrs=None):self.tag=tag;self.attrs=dict(attrs or []);self.children=[]
    def text(self):return ''.join(c.text() if isinstance(c,Node) else c for c in self.children)
    def all(self,tag=None):
        result=[]
        for c in self.children:
            if isinstance(c,Node):
                if tag is None or c.tag==tag:result.append(c)
                result+=c.all(tag)
        return result


class Fragment(HTMLParser):
    def __init__(self,text):
        super().__init__(convert_charrefs=True);self.root=Node();self.stack=[self.root];self.feed(text);self.close()
    def handle_starttag(self,tag,attrs):
        n=Node(tag,attrs);self.stack[-1].children.append(n)
        if tag not in {'br','hr','meta','link','img','input','wbr'}:self.stack.append(n)
    def handle_endtag(self,tag):
        for i in range(len(self.stack)-1,0,-1):
            if self.stack[i].tag==tag:self.stack=self.stack[:i];break
    def handle_data(self,text):self.stack[-1].children.append(text)


def table(node,parse_json=False):
    headers=[c.text().strip() for c in node.all('th')];rows=[]
    for tr in node.all('tr'):
        cells=tr.all('td')
        if cells:
            values=[]
            for cell in cells:
                text=cell.text().strip()
                if parse_json:
                    try:text=json.loads(text)
                    except ValueError:pass
                values.append(text)
            rows.append(values)
    return {'columns':headers,'rows':rows}


def display_cases(snapshot,fragment):
    reading=snapshot['records'][0]['value'];dom=Fragment(fragment).root;out=[]
    for q in reading['queryCases']:
        nodes=[n for n in dom.all('details') if n.attrs.get('id')==q['htmlAnchor']];require(len(nodes)==1,'DISPLAY_QUERY_ANCHOR')
        n=nodes[0];codes=n.all('code');tables=n.all('table');require(len(codes)==len(tables)==1,'DISPLAY_QUERY_STRUCTURE')
        sql=codes[0].text();result=table(tables[0],True);digest=hashlib.sha256(sql.encode()).hexdigest()
        out.append({'id':q['id'],'code':q['code'],'title':q['title'],'displaySql':sql,'displaySqlSha256':digest,
          'declaredOriginalQuerySha256':q['querySha256'],'originalQueryByteIdentityVerified':False,
          'displaySqlMatchesDeclaredQuerySha256':digest==q['querySha256'],'expectedColumns':result['columns'],'expectedRows':result['rows']})
    return {'format':'securitylearning.reused-join-display-cases','version':1,'queries':out,'rightsStatus':'UNKNOWN','publicationDecision':'HOLD','publishable':False}


def reconstructed_inputs(fragment):
    tables=Fragment(fragment).root.all('table');require(len(tables)>=2,'MISSING_SOURCE_TABLES')
    courses=table(tables[0])['rows'];enrollments=table(tables[1],True)['rows']
    require(len(courses)==3 and all(len(r)==2 for r in courses) and len(enrollments)==4 and all(len(r)==4 for r in enrollments),'SOURCE_TABLE_COUNTS')
    return {'format':'securitylearning.reconstructed-join-inputs','version':1,'scope':'RECONSTRUCTED_FROM_DISPLAYED_TABLES_NOT_ORIGINAL_FIXTURE_BYTES',
      'tables':{'courses':courses,'enrollments':enrollments},'originalFixtureBytesAvailable':False,'originalFixtureByteIdentityVerified':False,
      'rightsStatus':'UNKNOWN','publicationDecision':'HOLD','publishable':False}


def projection(snapshot):
    reading=snapshot['records'][0]['value'];records={r['value']['id']:r['value'] for r in snapshot['records']};ids=[reading['id'],reading['worksheet']['id']]+[q['id'] for q in reading['queryCases']]+[q['id'] for q in reading['questions']]+reading['objectiveIds']+[reading['primaryConceptId']]+reading['supportingConceptIds']
    require(len(ids)==len(set(ids))==22,'REUSED_ID_SET')
    query_ids={q['code']:q['id'] for q in reading['queryCases']};edges=[]
    for i,q in enumerate(reading['questions']):
        for field,label in [('objectiveIds','DECLARED_OBJECTIVE_REFERENCE'),('conceptIds','DECLARED_CONCEPT_REFERENCE'),('queryReferences','DECLARED_QUERY_REFERENCE')]:
            for j,target in enumerate(q[field]):
                endpoint=query_ids[target] if field=='queryReferences' else target
                require(endpoint in set(ids),'DANGLING_REUSED_REFERENCE')
                edges.append({'source':q['id'],'predicate':label,'target':endpoint,'sourcePointer':'/sqlJoinLab/questions/'+str(i)+'/'+field+'/'+str(j),'projectionState':'PROPOSED','canonicalRelationId':None,'semanticApproval':False})
    differences=[{'questionId':q['id'],'questionCode':q['code'],'readingSourceUnitId':reading['sourceUnitId'],'questionSourceUnitId':q['sourceUnitId'],'decision':'HOLD_PRESERVE_ORIGINAL_NO_OWNERSHIP_INFERENCE'} for q in reading['questions'] if q['sourceUnitId']!=reading['sourceUnitId']]
    return {'format':'securitylearning.reused-join-reference-projection','sourceReadingId':reading['id'],'preservedEditorialIds':ids,'projectedReferences':edges,'sourceUnitDifferences':differences,
      'counting':{'reusedReadings':1,'reusedQuestions':6,'reusedQueryCases':6,'reusedObjectives':2,'reusedConcepts':6,'nestedWorksheetNotObserved':1,'newAuthoredQuestions':0,'newCanonicalEntities':0},
      'audienceProposal':{'programmeId':'cred:info_process_industrial_engineer','kind':'EDITORIAL_COMPANION_READING_NOT_OFFICIAL_COVERAGE','state':'PROPOSED'},
      'sourceStatesPreserved':True,'officialMappings':[],'canonicalWrites':0,'learnerEvidenceWrites':0,'reviewer':None,'decision':None,'expertApproval':'HOLD','rightsStatus':'UNKNOWN','publicationDecision':'HOLD','publishable':False}


def render(snapshot,cases):
    reading=snapshot['records'][0]['value'];records={r['value']['id']:r['value'] for r in snapshot['records']}
    lines=['# '+reading['title'],'','고정 교재47판의 기존 원고 재사용 · 신규 집필0 · 전문가/권리 확인/공식 매핑/공개 HOLD','',
      '아래 본문·문항·답안은 원형의 문장을 유지했다. 원문의 “이번 실행” 등 시점 표현은 당시 기록이며, 현재 재구성 실행 결과는 별도 execution.receipt.json에 기록한다. 이 자료는 정보처리산업기사의 편집 보충 읽기 제안이며 공식 출제/단원 소속 승인이 아니다.','',
      '원문에서 읽기 sourceUnitId와6문항 sourceUnitId가 다르다. 그 차이를 그대로 보존하고 소속·개념 동일성을 추론하지 않았다. [검토와 한계](README.ko.md)를 먼저 확인한다.','',
      '## 원문에 연결된 기존 목표','']
    for oid in reading['objectiveIds']:lines+=['- `'+oid+'`: '+records[oid]['text']]
    lines+=['','## 기존 본문4절','']
    for i,s in enumerate(reading['sections'],1):lines+=['### '+str(i)+'. '+s['title'],'',*sum(([p,''] for p in s['paragraphs']),[])]
    lines+=['## 표시된 SQL과 결과6개','',
      '원본 fixture 파일의 바이트는 확보하지 못했다. 아래 SQL/반환 표는 고정 HTML에 표시된 값을 추출한 것이다. 표시 SQL SHA와 원문 선언 query SHA의 바이트 동일성을 승인하지 않는다.','']
    for q in cases['queries']:
        lines+=['### '+q['code']+'. '+q['title'],'','원래 ID: `'+q['id']+'`','', '```sql',q['displaySql'],'```','',
          '표시 열: `'+json.dumps(q['expectedColumns'],ensure_ascii=False)+'`','',
          '표시 결과: `'+json.dumps(q['expectedRows'],ensure_ascii=False)+'`','']
    lines+=['## 기존 문항6개와 답안·해설','']
    for q in reading['questions']:
        lines+=['### '+q['code'],'','원래 ID: `'+q['id']+'`','',q['prompt'],'','정답 예시: '+q['answer'],'',q['explanation'],'','답안 기준:','']
        lines += ['- '+c for c in q['answerCriteria']]+['']
        lines+=['원문 query 참조: '+', '.join(q['queryReferences']),'', '원문 단원 참조: `'+q['sourceUnitId']+'`','']
    w=reading['worksheet'];lines+=['## '+w['title'],'','원래 ID: `'+w['id']+'`','']+['- '+t for t in w['tasks']]+['','확인 기준:','']+['- '+c for c in w['criteria']]
    lines+=['','내포 과제의 learnerState는 `'+w['learnerState']+'`다. 별도 신규 실습이나 학습자 완료로 집계하지 않는다.','',
      '## 원문 기술 참고','']
    for ref in reading['officialDocumentationReferences']:lines+=['- ['+ref['title']+']('+ref['url']+'): '+', '.join(ref['sections'])+' · 원문 확인일 '+ref['checkedOn']+' · '+ref['reviewScope']]
    lines+=['','기술 참고는 원문 시점 기록이다. 이번 투영 작업에서 외부 원천·권리·공식 출제범위를 새로 검증하지 않았다. 원래 NOT_REVIEWED/UNKNOWN/HOLD와 canonicalId=null을 보존한다.','']
    return '\n'.join(lines)


def run(root):
    root=root.resolve();base=root/DIRECTORY;observed={}
    def read(name,json_value=False):
        p=base/name;require(not p.is_symlink(),'SYMLINK_FORBIDDEN');p=p.resolve(strict=True);p.relative_to(base.resolve());raw=p.read_bytes();observed[name]=hashlib.sha256(raw).hexdigest();return strict_json(p) if json_value else raw.decode()
    manifest=read('manifest.json',True)
    require(manifest['baseHead']=='ea63e9f1adf39dced93f9b7aa5364652b6c21fa6' and manifest['source']['versionId']=='47','SOURCE_OR_BASE_DRIFT')
    require(manifest['publishable'] is False and manifest['officialMappings']==[] and manifest['expertApproval']=='HOLD' and manifest['rightsStatus']=='UNKNOWN','REUSE_APPROVAL_ESCALATION')
    pins=[p['path'] for p in manifest['files']]
    require(len(pins)==len(set(pins))==7 and set(pins)=={'source-values.json','source.fragment.html','display-cases.json','reconstructed-inputs.json','reconstructed-schema.sql','verify_reconstructed.py','projection.schema.json'},'PIN_COVERAGE')
    for pin in manifest['files']:require(hashlib.sha256(read(pin['path']).encode()).hexdigest()==pin['sha256'],'REUSE_INPUT_CHANGED:'+pin['path'])
    snapshot=read('source-values.json',True);fragment=read('source.fragment.html');cases=read('display-cases.json',True);inputs=read('reconstructed-inputs.json',True)
    require(len(snapshot['records'])==9,'SOURCE_SELECTION_COUNT')
    for rec in snapshot['records']:require(value_sha(rec['value'])==rec['valueSha256'],'SOURCE_VALUE_HASH')
    require(snapshot['source']==manifest['source'],'SOURCE_METADATA_DRIFT')
    require(cases==display_cases(snapshot,fragment),'DERIVED_CASES_DRIFT');require(inputs==reconstructed_inputs(fragment),'RECONSTRUCTED_INPUT_DRIFT')
    require(read('reference-projection.json',True)==projection(snapshot),'REFERENCE_PROJECTION_DRIFT')
    require(read('reader.ko.md')==render(snapshot,cases),'RENDERED_READER_DRIFT')
    versions=dependencies()
    from jsonschema import Draft202012Validator
    from referencing import Registry
    schema=read('projection.schema.json',True);reject_external_refs(schema);Draft202012Validator.check_schema(schema)
    for name,data,kind in [('manifest.json',manifest,'manifest'),('display-cases.json',cases,'cases'),('reconstructed-inputs.json',inputs,'inputs')]:
        errors=list(Draft202012Validator({**schema,'$ref':'#/$defs/'+kind},registry=Registry(retrieve=deny_retrieval)).iter_errors(data));require(not errors,'PROJECTION_SCHEMA_INVALID:'+name)
    import importlib.util
    spec=importlib.util.spec_from_file_location('reconstructed_join',base/'verify_reconstructed.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);result=module.run(base)
    require(result['status']=='PASS' and result['queries']==6,'CURRENT_RECONSTRUCTED_EXECUTION_FAILED')
    checker=Checker(root);links=0
    for file in [base/'reader.ko.md',base/'README.ko.md',root/'content/INFO_PROCESS_INDUSTRIAL_READING_PATH_20261025_V2.md']:
        for ref in markdown_links(file.read_text()):
            if not urlsplit(ref).scheme:checker.local(file.parent,ref,file,'join-reuse-link');links+=1
    require(not checker.errors,'LOCAL_LINK_FAILURE:'+str(checker.errors))
    for name,digest in observed.items():require(hashlib.sha256((base/name).read_bytes()).hexdigest()==digest,'INPUT_CHANGED_DURING_RUN')
    return {'status':'PASS','scope':'FIXED_SOURCE_FIDELITY_AND_DISPLAY_RECONSTRUCTION_NOT_ORIGINAL_FIXTURE_IDENTITY_OR_APPROVAL','sourceRecords':9,'preservedIds':22,'reusedQuestions':6,'newAuthoredQuestions':0,'projectedReferences':len(projection(snapshot)['projectedReferences']),'sourceUnitDifferencesOnHold':len(projection(snapshot)['sourceUnitDifferences']),
      'displayQueriesExecuted':6,'originalFixtureBytesAvailable':False,'originalQueryByteIdentityVerified':False,'schemaDocuments':3,'dependencies':versions,'localLinksChecked':links,'inputSha256':observed,
      'canonicalWrites':0,'learnerEvidenceWrites':0,'expertApproval':'HOLD','officialMappingApproval':'HOLD','rightsStatus':'UNKNOWN','publicationDecision':'HOLD','publishable':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);args=parser.parse_args()
    try:result=run(args.root);code=0
    except Exception as exc:result={'status':'FAIL','errorType':type(exc).__name__,'error':str(exc),'publishable':False};code=1
    print(json.dumps(result,ensure_ascii=False,indent=2));raise SystemExit(code)
