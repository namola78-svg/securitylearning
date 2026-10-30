"""Validate a held CPU scheduling companion; no real OS scheduler observation."""
from pathlib import Path
from collections import Counter
import argparse,hashlib,importlib.util,json
from urllib.parse import urlsplit
from content_integrity import strict_json,pointer,anchors,markdown_links,Checker
from content_schema_validation import dependencies,reject_external_refs,deny_retrieval
BASE=Path('content/drafts/info-process-industrial-engineer/scheduling-basics')

def require(ok,message):
    if not ok:raise ValueError(message)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def blob(raw):return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def value_sha(v):return sha(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
def portable_pin_path(path, root):return path.relative_to(root).as_posix()
def read_local(root,path,json_value=False):
    p=root/path;require(not p.is_symlink(),'SYMLINK_FORBIDDEN');p=p.resolve(strict=True);p.relative_to(root);return strict_json(p) if json_value else p.read_text()

def run(root):
    root=root.resolve();base=root/BASE;schema=read_local(root,BASE/'supplement.schema.json',True);package=read_local(root,BASE/'learning-supplement.json',True);practice=read_local(root,BASE/'practice.ko.json',True);cases=read_local(root,BASE/'model-cases.json',True)
    from jsonschema import Draft202012Validator
    from referencing import Registry
    versions=dependencies();reject_external_refs(schema);Draft202012Validator.check_schema(schema)
    for name,value,kind in [('learning-supplement.json',package,'supplement'),('practice.ko.json',practice,'practice'),('model-cases.json',cases,'modelCases')]:
        errors=list(Draft202012Validator({**schema,'$ref':'#/$defs/'+kind},registry=Registry(retrieve=deny_retrieval)).iter_errors(value));require(not errors,'SCHEMA_INVALID:'+name)
    review=read_local(root,BASE/'source-review.json',True);observed={}
    require(review['baseHead']=='e5f66f17749bc5b220d89b4deb9d1fd0cfc9864e','SOURCE_BASE_CHANGED')
    expected_paths={portable_pin_path(p, root) for p in (root/'content/drafts/info-process-engineer').glob('*/module.json')}|{'content/drafts/info-process-engineer/c06/lesson.ko.md','content/drafts/info-process-engineer/c01/lesson.ko.md','content/drafts/info-process-industrial-engineer/process-basics/learning-supplement.json','content/drafts/info-process-industrial-engineer/process-basics/lesson.ko.md','content/reused/handbook-v47/sql-join/source-values.json'}
    pins=review['inputPins'];require(len(expected_paths)==len(pins)==22 and {p['path'] for p in pins}==expected_paths,'SOURCE_PIN_COVERAGE')
    for pin in pins:
        raw=(root/pin['path']).read_bytes();require(blob(raw)==pin['gitBlobSha'] and sha(raw)==pin['sha256'],'SOURCE_INPUT_CHANGED:'+pin['path']);observed[pin['path']]=sha(raw)
    require(len(review['moduleInventory'])==17 and {r['path'] for r in review['moduleInventory']}=={p for p in expected_paths if p.endswith('/module.json')},'INVENTORY_COUNT')
    for row in review['moduleInventory']:
        d=read_local(root,row['path'],True);require(row['moduleId']==d['moduleId'] and row['titleKo']==d['titleKo'],'INVENTORY_SOURCE_DRIFT')
    for rec in review['selectedValues']:
        require(rec['sourcePath'] in expected_paths,'UNPINNED_SELECTED_SOURCE');v=pointer(read_local(root,rec['sourcePath'],True),rec['sourcePointer']);require(v==rec['value'] and value_sha(v)==rec['valueSha256'] and v[rec['entityIdField']]==rec['entityId'],'CONTEXT_SOURCE_DRIFT')
    require(review['officialCriterionVersion'] is None and review['officialMappings']==[] and review['expertApproval']=='HOLD' and review['rightsStatus']=='UNKNOWN' and review['publicationDecision']=='HOLD' and review['publishable'] is False,'SOURCE_APPROVAL_ESCALATION')
    parent_path='content/drafts/info-process-industrial-engineer/process-basics/learning-supplement.json';parent=read_local(root,parent_path,True);binding=package['parentBinding'];require(sha((root/parent_path).read_bytes())==binding['parentPackageSha256'] and parent['packageId']==binding['parentPackageId'] and parent['programme']==package['programme'],'PARENT_BINDING_DRIFT')
    for entry in package['files']:
        rel=BASE/entry['path'];read_local(root,rel);raw=(root/rel).read_bytes();require(sha(raw)==entry['sha256'],'SUPPLEMENT_FILE_HASH:'+entry['path']);observed[str(rel)]=sha(raw)
    require(len(package['files'])==9 and {e['path'] for e in package['files']}=={'lesson.ko.md','answers.ko.md','practice.ko.json','model-cases.json','scheduler_model.py','verify_model.py','concept-connections.json','source-review.json','supplement.schema.json'},'FILE_PIN_COVERAGE')
    nodes=package['entities'];by_id={n['id']:n for n in nodes};by_code={(n['kind'],n['code']):n for n in nodes}
    expected={'lesson':1,'objective':4,'block':4,'scenario-evidence':6,'question':6,'explanation':6,'flashcard':4,'practice':1,'concept':4,'reference':2}
    require(len(nodes)==len(by_id)==len(by_code)==38 and Counter(n['kind'] for n in nodes)==expected,'ENTITY_COUNT_OR_COLLISION')
    status=read_local(root,'content/SEVEN_PROGRAMME_CONTENT_STATUS_20261025_V5.json',True);old_ids=[]
    require(len(status['authoringPackages'])==5,'PRESERVED_PACKAGE_COUNT_DRIFT')
    for row in status['authoringPackages']:old_ids.extend(n['id'] for n in read_local(root,Path('content')/row['path'],True)['entities'])
    old_select=read_local(root,'content/drafts/info-process-industrial-engineer/tables-keys/select-reading/learning-supplement.json',True);old_ids.extend(n['id'] for n in old_select['entities'])
    old_process=read_local(root,'content/drafts/info-process-industrial-engineer/process-basics/learning-supplement.json',True);old_ids.extend(n['id'] for n in old_process['entities'])
    require(len(old_ids)==len(set(old_ids))==271 and len(set(old_ids)|set(by_id))==309,'GLOBAL_EDITORIAL_ID_COLLISION')
    reused=read_local(root,'content/reused/handbook-v47/sql-join/reference-projection.json',True)['preservedEditorialIds'];require(not(set(reused)&set(by_id)),'REUSED_ID_COLLISION')
    for n in nodes:
        loc=n['locator'];text=read_local(root,BASE/loc['file'])
        if 'jsonPointer' in loc:require(pointer(strict_json(base/loc['file']),loc['jsonPointer'])['id']==n['id'],'ENTITY_POINTER_DRIFT')
        else:require(loc['fragment'] in anchors(text),'ENTITY_ANCHOR_DRIFT')
    for field,kind in [('objectives','objective'),('concepts','concept'),('references','reference'),('scenarioEvidence','scenario-evidence')]:require({v['id'] for v in package[field]}=={n['id'] for n in nodes if n['kind']==kind},'DECLARATION_ENTITY_DRIFT')
    triples=set();ranges={'targetsObjective':'objective','usesConcept':'concept','usesEvidence':'scenario-evidence','hasExplanation':'explanation','citesPrimarySource':'reference'};domains={'targetsObjective':{'block','question','flashcard','practice'},'usesConcept':{'block','question','flashcard','practice'},'usesEvidence':{'block','question','practice'},'hasExplanation':{'question'},'citesPrimarySource':{'block'}}
    for e in package['relations']:
        s,p,t=e['source'],e['predicate'],e['target'];require(s in by_id and t in by_id and s!=t and (s,p,t) not in triples,'BROKEN_OR_DUPLICATE_RELATION')
        if p=='contains':require(by_id[s]['kind']=='lesson' and by_id[t]['kind']!='lesson','CONTAINS_DIRECTION')
        else:require(p in ranges and by_id[t]['kind']==ranges[p] and by_id[s]['kind'] in domains[p],'RELATION_DOMAIN_OR_RANGE')
        triples.add((s,p,t))
    require(len(triples)==125 and package['counts']=={'entities':38,'relations':125,'objectives':4,'blocks':4,'scenarioEvidence':6,'questions':6,'explanations':6,'cards':4,'exercises':1,'concepts':4,'references':2},'RELATION_OR_DECLARED_COUNT_DRIFT')
    lesson=read_local(root,BASE/'lesson.ko.md');answers=read_local(root,BASE/'answers.ko.md')
    for q in [*practice['questions'],practice['exercise']]:
        for field,predicate in [('objectiveIds','targetsObjective'),('conceptIds','usesConcept'),('scenarioEvidenceIds','usesEvidence')]:require({t for s,p,t in triples if s==q['id'] and p==predicate}==set(q[field]),'ASSESSMENT_GRAPH_DRIFT')
        if q in practice['questions']:
            require({t for s,p,t in triples if s==q['id'] and p=='hasExplanation'}=={by_code['explanation',q['code']]['id']},'EXPLANATION_DRIFT')
            require(q['prompt'] in lesson and q['modelAnswer'] in answers and q['explanation'] in answers and all(c in answers for c in q['answerCriteria']),'ANSWER_TEXT_DRIFT')
    for o in package['objectives']:
        for kind in ['block','question','flashcard','practice']:require(any(by_id[s]['kind']==kind and p=='targetsObjective' and t==o['id'] for s,p,t in triples),'OBJECTIVE_CHAIN_GAP')
    require(Counter(x['entityId'] for x in package['assetReviewRecords'])==Counter(by_id.keys()),'RIGHTS_COVERAGE')
    connections=read_local(root,BASE/'concept-connections.json',True);require(len(connections['connections'])==len(review['selectedValues'])==4 and connections['officialMappings']==[] and connections['publishable'] is False,'CONTEXT_REVIEW_SCOPE')
    require(connections['officialCriterionVersion'] is None and connections['expertApproval']=='HOLD' and connections['rightsStatus']=='UNKNOWN' and connections['publicationDecision']=='HOLD','CONTEXT_APPROVAL_ESCALATION')
    expected_kinds=['DIFFERENT_DOMAIN_CONTEXT','DIFFERENT_DOMAIN_CONTEXT','DIFFERENT_MEASUREMENT_CONTEXT','SHARED_EVIDENCE_PRACTICE_CANDIDATE']
    for i,e in enumerate(connections['connections']):
        rec=review['selectedValues'][i];v=pointer(review,e['targetSnapshotPointer']);require(e['source'] in by_id and by_id[e['source']]['kind']=='concept' and e['target']==rec['entityId'] and v==rec['value'] and e['targetValueSha256']==value_sha(v) and v[e['targetEntityIdField']]==e['target'],'CONTEXT_TARGET_DRIFT');require(e['candidateKind']==expected_kinds[i] and e['state']=='PROPOSED' and e['canonicalRelationId'] is None and e['officialMapping'] is False,'CONTEXT_SEMANTIC_ESCALATION')
    for c in cases['cases']:
        require(json.dumps(c['expected']['timeline'],ensure_ascii=False) in lesson and json.dumps(c['expected']['means'],ensure_ascii=False) in lesson,'MODEL_EXPECTATION_RENDER_DRIFT')
        for m in c['expected']['metrics']:
            row='| '+m['job']+' | '+' | '.join(str(m[k]) for k in ['firstStart','completion','turnaround','waiting','response'])+' |';require(row in lesson,'METRIC_TABLE_RENDER_DRIFT')
    spec=importlib.util.spec_from_file_location('scheduling_basics_lab',base/'verify_model.py');lab=importlib.util.module_from_spec(spec);spec.loader.exec_module(lab);result=lab.run(base)
    require(result['status']=='PASS' and result['modelCases']==6 and result['authoredWorkloads']==3 and result['realChildProcessesLaunched']==0 and not result['kernelSchedulerObserved'] and not result['wallClockMeasured'],'MODEL_SCOPE_FAILURE')
    checker=Checker(root);links=0
    for p in [base/'lesson.ko.md',base/'answers.ko.md',base/'README.ko.md',root/'content/INFO_PROCESS_INDUSTRIAL_STUDY_PATH_20261026_V2.md']:
        for ref in markdown_links(p.read_text()):
            if not urlsplit(ref).scheme:checker.local(p.parent,ref,p,'scheduling-reading-link');links+=1
    require(not checker.errors,'LOCAL_LINK_FAILURE:'+str(checker.errors))
    for path,digest in observed.items():require(sha((root/path).read_bytes())==digest,'INPUT_CHANGED_DURING_REVIEW')
    return {'status':'PASS','scope':'PROPOSED_SCHEDULING_COMPANION_AND_INTEGER_MODEL_NOT_OFFICIAL_COVERAGE_OR_OS_MEASUREMENT','schemaDocuments':3,'dependencies':versions,'entities':38,'relations':125,'rightsRecords':38,'objectives':4,'questions':6,'answerCriteria':18,'cards':4,'exercises':1,'concepts':4,'references':2,'contextCandidates':4,'preservedProgrammePackages':5,'priorAuthoredEntities':271,'combinedAuthoredUniqueIds':309,'repositorySourcePins':22,'moduleInventory':17,'sourceDefinitionsCompared':4,'fixedHandbookRawReextractionInCi':'NOT_RUN','localLinksChecked':links,'authoredWorkloads':3,'modelCases':6,'realChildProcessesLaunched':0,'kernelSchedulerObserved':False,'wallClockMeasured':False,'pythonVersion':result['pythonVersion'],'inputSha256':observed,'canonicalWrites':0,'learnerEvidenceWrites':0,'expertApproval':'HOLD','officialMappingApproval':'HOLD','rightsStatus':'UNKNOWN','publicationDecision':'HOLD','publishable':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);args=parser.parse_args()
    try:result=run(args.root);code=0
    except Exception as exc:result={'status':'FAIL','errorType':type(exc).__name__,'error':str(exc),'publishable':False};code=1
    print(json.dumps(result,ensure_ascii=False,indent=2));raise SystemExit(code)
