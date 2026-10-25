"""Proposed SELECT companion schema/graph QA; executes six memory SELECT cases."""
from pathlib import Path
from collections import Counter
import argparse,hashlib,importlib.util,json
from urllib.parse import urlsplit
from content_integrity import strict_json,pointer,anchors,markdown_links,Checker
from content_schema_validation import dependencies,reject_external_refs,deny_retrieval

BASE=Path('content/drafts/info-process-industrial-engineer/tables-keys/select-reading')


def require(ok,code):
    if not ok:raise ValueError(code)


def run(root):
    root=root.resolve();base=root/BASE;observed={}
    def read(path,json_value=False):
        path=path.resolve(strict=True);path.relative_to(root);raw=path.read_bytes();observed[str(path.relative_to(root))]=hashlib.sha256(raw).hexdigest()
        return strict_json(path) if json_value else raw.decode()
    def local(name):
        p=base/name;require(not p.is_symlink(),'SYMLINK_FORBIDDEN');p=p.resolve(strict=True);p.relative_to(base.resolve());return p
    versions=dependencies()
    from jsonschema import Draft202012Validator
    from referencing import Registry
    schema=read(base/'supplement.schema.json',True);reject_external_refs(schema);Draft202012Validator.check_schema(schema)
    package=read(base/'learning-supplement.json',True);practice=read(base/'practice.ko.json',True);queries=read(base/'queries.json',True)
    documents=[]
    for name,value,kind in [('learning-supplement.json',package,'supplement'),('practice.ko.json',practice,'practice'),('queries.json',queries,'queries')]:
        errors=list(Draft202012Validator({**schema,'$ref':'#/$defs/'+kind},registry=Registry(retrieve=deny_retrieval)).iter_errors(value))
        require(not errors,'SCHEMA_INVALID:'+name);documents.append({'file':name,'definition':kind,'status':'PASS'})
    parent_path=base.parent/'learning-package.json';parent=read(parent_path,True);binding=package['parentBinding']
    require(hashlib.sha256(parent_path.read_bytes()).hexdigest()==binding['parentPackageSha256'],'PARENT_PACKAGE_CHANGED')
    read(base.parent/'lab.sql');require(hashlib.sha256((base.parent/'lab.sql').read_bytes()).hexdigest()==binding['parentLabSha256'],'PARENT_FIXTURE_CHANGED')
    require(binding['parentPackageId']==parent['packageId'] and package['programme']==parent['programme'],'PARENT_AUDIENCE_DRIFT')
    nodes=package['entities'];by_id={n['id']:n for n in nodes};by_code={(n['kind'],n['code']):n for n in nodes}
    expected={'lesson':1,'objective':4,'block':4,'scenario-evidence':6,'question':6,'explanation':6,'flashcard':4,'practice':1,'concept':3,'reference':2}
    require(len(nodes)==len(by_id)==len(by_code)==37 and Counter(n['kind'] for n in nodes)==expected,'SUPPLEMENT_ENTITY_COUNT')
    status=read(root/'content/SEVEN_PROGRAMME_CONTENT_STATUS_20261025_V5.json',True);old_ids=[]
    for declaration in status['authoringPackages']:
        p=read(root/'content'/declaration['path'],True);old_ids.extend(n['id'] for n in p['entities'])
    require(len(old_ids)==len(set(old_ids))==196 and len(set(old_ids)|set(by_id))==233,'GLOBAL_EDITORIAL_ID_COLLISION')
    require(len(status['authoringPackages'])==5,'FROZEN_PACKAGE_COUNT_CHANGED')
    for entry in package['files']:
        p=local(entry['path']);read(p);require(hashlib.sha256(p.read_bytes()).hexdigest()==entry['sha256'],'SUPPLEMENT_FILE_HASH')
    for n in nodes:
        loc=n['locator'];p=local(loc['file']);text=read(p)
        if 'jsonPointer' in loc:require(pointer(strict_json(p),loc['jsonPointer'])['id']==n['id'],'ENTITY_POINTER_DRIFT')
        else:require(loc['fragment'] in anchors(text),'ENTITY_ANCHOR_DRIFT')
    triples=set();targets={'targetsObjective':'objective','usesConcept':'concept','usesEvidence':'scenario-evidence','hasExplanation':'explanation','citesPrimarySource':'reference'}
    for edge in package['relations']:
        s,p,t=edge['source'],edge['predicate'],edge['target'];require(s in by_id and t in by_id and s!=t and (s,p,t) not in triples,'BROKEN_OR_DUPLICATE_RELATION')
        if p=='contains':require(by_id[s]['kind']=='lesson' and by_id[t]['kind']!='lesson','CONTAINS_DIRECTION')
        else:
            require(p in targets and by_id[t]['kind']==targets[p],'RELATION_RANGE')
            domains={'targetsObjective':{'block','question','flashcard','practice'},'usesConcept':{'block','question','flashcard','practice'},'usesEvidence':{'block','question','practice'},'hasExplanation':{'question'},'citesPrimarySource':{'block'}}
            require(by_id[s]['kind'] in domains[p],'RELATION_DOMAIN')
        triples.add((s,p,t))
    require(len(triples)==111,'SUPPLEMENT_RELATION_COUNT')
    require(package['counts']=={'entities':37,'relations':111,'objectives':4,'blocks':4,'scenarioEvidence':6,'questions':6,'explanations':6,'cards':4,'exercises':1,'concepts':3,'references':2},'DECLARED_COUNT_DRIFT')
    lesson=read(base/'lesson.ko.md');answers=read(base/'answers.ko.md')
    for q in [*practice['questions'],practice['exercise']]:
        for field,predicate in [('objectiveIds','targetsObjective'),('conceptIds','usesConcept'),('scenarioEvidenceIds','usesEvidence')]:require({t for s,p,t in triples if s==q['id'] and p==predicate}==set(q[field]),'ASSESSMENT_GRAPH_DRIFT')
        if q in practice['questions']:
            require({t for s,p,t in triples if s==q['id'] and p=='hasExplanation'}=={by_code['explanation',q['code']]['id']},'EXPLANATION_DRIFT')
            require(q['modelAnswer'] in answers and q['explanation'] in answers and all(c in answers for c in q['answerCriteria']) and q['prompt'] in lesson,'ANSWER_OR_QUESTION_TEXT_DRIFT')
    for o in package['objectives']:
        for kind in ['block','question','flashcard','practice']:require(any(by_id[s]['kind']==kind and p=='targetsObjective' and t==o['id'] for s,p,t in triples),'OBJECTIVE_CHAIN_GAP')
    require(Counter(r['entityId'] for r in package['assetReviewRecords'])==Counter(by_id.keys()),'RIGHTS_COVERAGE')
    for q in queries['queries']:
        require(json.dumps(q['expectedRows'],ensure_ascii=False) in lesson and json.dumps(q['expectedColumns'],ensure_ascii=False) in lesson and q['sql'] in lesson,'QUERY_RENDER_DRIFT')
        row=next(line for line in answers.splitlines() if line.startswith('| '+q['code']+' |'));cells=[c.strip() for c in row.split('|')[1:-1]]
        require([int(cells[1]),int(cells[2])]==[len(q['expectedColumns']),len(q['expectedRows'])],'ANSWER_QUERY_COUNTS')
    read(base/'verify_queries.py');spec=importlib.util.spec_from_file_location('select_reading_lab',base/'verify_queries.py');lab=importlib.util.module_from_spec(spec);spec.loader.exec_module(lab)
    executed=lab.run(base);require(executed['status']=='PASS' and executed['queryCount']==6,'MEMORY_QUERY_FAILURE')
    checker=Checker(root);links=0
    for p in [base/'lesson.ko.md',base/'answers.ko.md',root/'content/INFO_PROCESS_INDUSTRIAL_READING_PATH_20261025.md',base/'README.ko.md']:
        for ref in markdown_links(read(p)):
            if not urlsplit(ref).scheme:checker.local(p.parent,ref,p,'select-reading-link');links+=1
    require(not checker.errors,'LOCAL_LINK_FAILURE:'+str(checker.errors))
    for path,digest in observed.items():require(hashlib.sha256((root/path).read_bytes()).hexdigest()==digest,'INPUT_CHANGED_DURING_RUN')
    return {'status':'PASS','scope':'PROPOSED_COMPANION_READING_NOT_NEW_PROGRAMME_PACKAGE_OR_OFFICIAL_COVERAGE','schemaDocuments':documents,'dependencies':versions,'entities':37,'relations':111,'rightsRecords':37,'objectives':4,'questions':6,'answerCriteria':18,'cards':4,'exercises':1,'concepts':3,'memorySelectQueries':6,'sqliteVersion':executed['sqliteVersion'],'sourceDataUnchanged':True,'preservedProgrammePackages':5,'parentPackageEntityIds':196,'combinedUniqueEditorialIds':233,'localLinksChecked':links,'inputSha256':observed,'changedInputs':[],'expertApproval':'HOLD','officialMappingApproval':'HOLD','rightsStatus':'UNKNOWN','publicationDecision':'HOLD','publishable':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);args=parser.parse_args()
    try:result=run(args.root);code=0
    except Exception as exc:result={'status':'FAIL','errorType':type(exc).__name__,'error':str(exc),'publishable':False};code=1
    print(json.dumps(result,ensure_ascii=False,indent=2));raise SystemExit(code)
