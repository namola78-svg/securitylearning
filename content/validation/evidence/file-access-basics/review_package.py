"""Read-only QA for this proposed authoring package, not runtime approval."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[4])
    args=parser.parse_args();root=args.root.resolve();base=root/'content/drafts/info-sec-industrial-engineer/file-access'
    sys.path.insert(0,str(root/'scripts'))
    from content_integrity import strict_json, pointer, anchors, markdown_links, Checker
    from content_schema_validation import dependencies, deny_retrieval, reject_external_refs
    versions=dependencies()
    from jsonschema import Draft202012Validator
    from referencing import Registry
    observed={}
    def read(path,json_value=False):
        path=path.resolve(strict=True);path.relative_to(root)
        raw=path.read_bytes();observed[str(path.relative_to(root))]=hashlib.sha256(raw).hexdigest()
        return strict_json(path) if json_value else raw.decode('utf-8')
    package=read(base/'learning-package.json',True);practice=read(base/'practice.ko.json',True)
    status=read(root/'content/SEVEN_PROGRAMME_CONTENT_STATUS_20261025_V4.json',True)
    schema=read(base/'package.schema.json',True);reject_external_refs(schema);Draft202012Validator.check_schema(schema)
    documents=[]
    for name,data,kind in [('learning-package.json',package,'package'),('practice.ko.json',practice,'practice'),('SEVEN_PROGRAMME_CONTENT_STATUS_20261025_V4.json',status,'programmeStatus')]:
        validator=Draft202012Validator({**schema,'$ref':'#/$defs/'+kind},registry=Registry(retrieve=deny_retrieval))
        errors=sorted(validator.iter_errors(data),key=lambda e: str(list(e.path)))
        if errors:raise ValueError(name+':'+','.join(str(list(e.path))+':'+str(e.validator) for e in errors))
        documents.append({'file':name,'kind':kind,'status':'PASS'})
    nodes=package['entities'];by_id={n['id']:n for n in nodes}
    assert len(nodes)==len(by_id)==38
    expected={'lesson':1,'objective':4,'block':4,'scenario-evidence':7,'question':6,'explanation':6,'flashcard':4,'practice':1,'concept':3,'reference':2}
    assert Counter(n['kind'] for n in nodes)==expected
    assert len({(n['kind'],n['code']) for n in nodes})==38
    by_code={(n['kind'],n['code']):n for n in nodes}
    def local(file):
        candidate=base/file
        if candidate.is_symlink():raise ValueError('symlink in package')
        path=candidate.resolve(strict=True);path.relative_to(base.resolve())
        if not path.is_file():raise ValueError('regular package file required')
        return path
    for declared in package['files']:
        p=local(declared['path']);read(p)
        assert hashlib.sha256(p.read_bytes()).hexdigest()==declared['sha256']
    for n in nodes:
        locator=n['locator'];p=local(locator['file'])
        data=read(p,p.suffix=='.json')
        if 'jsonPointer' in locator:
            assert p.suffix=='.json'
            assert pointer(data,locator['jsonPointer'])['id']==n['id']
        elif 'fragment' in locator:
            assert p.suffix=='.md' and locator['fragment'] in anchors(data)
        else:raise ValueError('unbound entity locator')
    triples={(e['source'],e['predicate'],e['target']) for e in package['relations']}
    assert len(triples)==len(package['relations'])==122
    assert package['counts']=={'entities':38,'relations':122,'objectives':4,'blocks':4,'scenarioEvidence':7,'questions':6,'explanations':6,'cards':4,'exercises':1,'concepts':3,'references':2}
    targets={'targetsObjective':'objective','usesConcept':'concept','usesEvidence':'scenario-evidence','hasExplanation':'explanation','citesPrimarySource':'reference','hasProgrammeContextSource':'reference'}
    for source,predicate,target in triples:
        assert source in by_id and target in by_id
        if predicate=='contains':assert by_id[source]['kind']=='lesson' and by_id[target]['kind']!='lesson'
        else:assert by_id[target]['kind']==targets[predicate]
        if predicate=='hasExplanation':assert by_id[source]['kind']=='question'
    ids={k:{n['id'] for n in nodes if n['kind']==k} for k in expected}
    answers=read(base/'answers.ko.md')
    for q in practice['questions']:
        assert q['id'] in ids['question'] and len(q['answerCriteria'])==3
        for field,predicate,kind in [('objectiveIds','targetsObjective','objective'),('conceptIds','usesConcept','concept'),('scenarioEvidenceIds','usesEvidence','scenario-evidence')]:
            assert set(q[field]) <= ids[kind]
            assert {t for s,p,t in triples if s==q['id'] and p==predicate}==set(q[field])
        explanation=by_code['explanation',q['code']]['id']
        assert {t for s,p,t in triples if s==q['id'] and p=='hasExplanation'}=={explanation}
        assert q['modelAnswer'] in answers and q['explanation'] in answers
        assert all(c in answers for c in q['answerCriteria'])
    ex=practice['exercise'];assert ex['id'] in ids['practice']
    assert set(ex['objectiveIds'])==ids['objective'] and set(ex['scenarioEvidenceIds'])==ids['scenario-evidence']
    for k,predicate in [('objectiveIds','targetsObjective'),('conceptIds','usesConcept'),('scenarioEvidenceIds','usesEvidence')]:
        assert {t for s,p,t in triples if s==ex['id'] and p==predicate}==set(ex[k])
    rights=package['assetReviewRecords'];assert len(rights)==38 and {r['entityId'] for r in rights}==set(by_id)
    for r in rights:
        assert r['status']=='UNKNOWN' and r['verificationDecision']=='HOLD' and r['rightsholder'] is None
        assert all(v is None for v in r['allowedActions'].values())
    for k in ['canonicalWrites','learnerEvidenceWrites','newRuntimeExecutions']:
        assert type(package[k]) is int and package[k]==0
    assert package['officialMappings']==[]
    registry=read(root/'SEVEN_CREDENTIAL_ONTOLOGY.md');web=read(root/'web/lib/data.ts')
    def blob(text):
        b=text.encode();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
    assert blob(registry)==status['registry']['blobSha']=='829c4bdbc0468e11c099e0c40c0a56a9bc96f70a'
    assert blob(web)==status['uiData']['blobSha']=='1e9c370540b77cba54aed70a39e64ee3c9908fa0'
    pids=set(re.findall(r'\| `(cred:[a-z_]+|prog:[a-z_]+)` \|',registry));assert len(pids)==7
    registry_names=dict(re.findall(r'\| `(cred:[a-z_]+|prog:[a-z_]+)` \| ([^|]+?) \|',registry))
    course_names=dict(re.findall(r'id: "([^"]+)", name: "([^"]+)"',web.split('export const concepts:',1)[0]))
    rows=status['programmes'];assert {r['programmeId'] for r in rows}==pids and len(rows)==7
    assert status['parentHead']=='4af1897193126bd2b785465d38e4eff36926cec6'
    assert sum(r['type']=='credential' for r in rows)==6 and sum(r['type']=='program' for r in rows)==1
    assert next(r for r in rows if r['programmeId']=='prog:sw_weakness_diagnostician')['type']=='program'
    modules=[read(p,True) for p in sorted((root/'content/drafts').rglob('module.json'))]
    module_counts=Counter(m['programme']['id'] for m in modules);assert len(modules)==17
    concept_part=web.split('export const concepts: Concept[] = [',1)[1].split('export const flashcards',1)[0]
    for row in rows:
        assert row['nameKo']==registry_names[row['programmeId']]==course_names[row['uiCourseId']]
        assert row['type']==('credential' if row['programmeId'].startswith('cred:') else 'program')
        assert row['candidateModulesInParent']==module_counts[row['programmeId']]
        assert row['syntheticUiConcepts']==len(re.findall('courseId: "'+re.escape(row['uiCourseId'])+'"',concept_part))
        assert row['authoringPackagesInCurrentTree']==(1 if row['programmeId'] in {'cred:isms_p_auditor','cred:cppg','cred:info_sec_engineer','cred:info_sec_industrial_engineer'} else 0)
        assert row['addedInThisDraft']==(1 if row['programmeId']=='cred:info_sec_industrial_engineer' else 0)
        assert row['complete'] is False
    assert package['programme']['id']=='cred:info_sec_industrial_engineer'
    contract=package['permissionContract']
    def selected(actor,item):
        mode=item['mode'];assert re.fullmatch(r'0[0-7]{3}',mode)
        bits=int(mode,8)
        if actor['fsuid']==item['owner']:return 'owner',(bits>>6)&7
        if item['group'] in {actor['fsgid'],*actor['supplementaryGroups']}:return 'group',(bits>>3)&7
        return 'other',bits&7
    fixture_results=[]
    lesson_text=read(base/'lesson.ko.md')
    def table_row(text,code):
        matches=[line for line in text.splitlines() if line.startswith('| '+code+' |')]
        assert len(matches)==1
        return [v.strip() for v in matches[0].split('|')[1:-1]]
    for fixture in contract['fixtures']:
        actor=fixture['actor'];kind,bits=selected(actor,fixture['file'])
        search=all(bool(selected(actor,d)[1]&1) for d in fixture['directories'])
        read_allowed=search and bool(bits&4);write_allowed=search and bool(bits&2)
        assert kind==fixture['expectedFileClass']
        assert read_allowed is fixture['expectedReadInModel']
        assert write_allowed is fixture['expectedWriteContentInModel']
        read_label='허용' if read_allowed else '거절';write_label='허용' if write_allowed else '거절'
        row=table_row(lesson_text,fixture['code'])
        assert row[2]=={'owner':'소유자','group':'그룹','other':'기타'}[kind]
        assert row[3:5]==[read_label,write_label]
        assert table_row(answers,fixture['code'])[3]==read_label+' / '+write_label
        fixture_results.append({'code':fixture['code'],'fileClass':kind,'pathSearchInModel':search,'readInModel':read_allowed,'writeContentInModel':write_allowed})
    assert len(fixture_results)==6 and len({r['code'] for r in fixture_results})==6
    assert contract['kernelAccessTestsRun'] is False and contract['operationalDecision']=='HOLD'
    for i,c in enumerate(['C-MODE','C-PATH','C-MODE','C-EVIDENCE'],1):
        block=by_code['block',f'B{i}']['id'];card=by_code['flashcard',f'FC{i}']['id']
        concept=by_code['concept',c]['id'];objective=by_code['objective',f'LO{i}']['id']
        assert (block,'usesConcept',concept) in triples and (block,'targetsObjective',objective) in triples
        assert (card,'usesConcept',concept) in triples and (card,'targetsObjective',objective) in triples
    all_ids=[];owners=[]
    for declaration in status['authoringPackages']:
        path=(root/'content'/declaration['path']).resolve(strict=True);path.relative_to(root/'content/drafts')
        owned=read(path,True);assert owned['programme']['id']==declaration['programmeId']
        owners.append(owned['programme']['id']);all_ids.extend(n['id'] for n in owned['entities'])
    assert set(owners)=={'cred:isms_p_auditor','cred:cppg','cred:info_sec_engineer','cred:info_sec_industrial_engineer'} and len(owners)==4
    assert len(all_ids)==len(set(all_ids))==152
    checker=Checker(root);link_count=0
    for file in [base/'lesson.ko.md',base/'answers.ko.md',root/'content/SEVEN_PROGRAMME_CONTENT_STATUS_20261025_V4.md',root/'content/FILE_ACCESS_BASICS_REVIEW_20261025.md']:
        for ref in markdown_links(read(file)):
            if not urlsplit(ref).scheme:
                checker.local(file.parent,ref,file,'authoring-package-link');link_count+=1
    assert not checker.errors,checker.errors
    for name,sha in observed.items():assert hashlib.sha256((root/name).read_bytes()).hexdigest()==sha
    return {'status':'PASS','scope':'PROPOSED_AUTHORING_PACKAGE_ONLY_NOT_OFFICIAL_MAPPING_OR_RUNTIME',
      'schemaEngine':'Draft202012Validator','dependencies':versions,'schemaDocuments':documents,
      'entities':38,'relations':122,'rightsRecords':38,'questions':6,'answerCriteria':18,'cards':4,'exercises':1,'objectives':4,'editorialConcepts':3,
      'authoringPackages':4,'crossPackageUniqueEntityIds':152,'programmeRows':7,'programmeTypes':{'credential':6,'program':1},'preservedCandidateModules':17,
      'permissionFixturesChecked':6,'permissionDecisionsChecked':12,'permissionFixtureResults':fixture_results,'localLinksChecked':link_count,'inputSha256':dict(sorted(observed.items())),'changedInputs':[],
      'semanticExpertReview':'HOLD','rightsStatus':'UNKNOWN','officialMappingApproval':'HOLD','newRuntimeExecutions':0,'publishable':False}

if __name__=='__main__':
    try:result=main();code=0
    except Exception as exc:result={'status':'FAIL','errorType':type(exc).__name__,'detail':str(exc),'publishable':False};code=1
    print(json.dumps(result,ensure_ascii=False,indent=2));raise SystemExit(code)
