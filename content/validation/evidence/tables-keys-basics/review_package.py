"""Read-only editorial QA for V5 tables/keys. Never changes approvals or runtime."""
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit


def main(root):
    root=Path(root).resolve();base=root/'content/drafts/info-process-industrial-engineer/tables-keys'
    sys.path.insert(0,str(root/'scripts'))
    from content_integrity import strict_json,pointer,anchors,markdown_links,Checker
    from content_schema_validation import dependencies,deny_retrieval,reject_external_refs
    versions=dependencies()
    from jsonschema import Draft202012Validator
    from referencing import Registry
    observed={}
    def read(path,json_value=False):
        path=path.resolve(strict=True);path.relative_to(root)
        raw=path.read_bytes();observed[str(path.relative_to(root))]=hashlib.sha256(raw).hexdigest()
        return strict_json(path) if json_value else raw.decode('utf-8')
    def local(name):
        candidate=base/name
        assert not candidate.is_symlink()
        path=candidate.resolve(strict=True);path.relative_to(base.resolve());assert path.is_file()
        return path
    package=read(base/'learning-package.json',True);practice=read(base/'practice.ko.json',True)
    status=read(root/'content/SEVEN_PROGRAMME_CONTENT_STATUS_20261025_V5.json',True)
    schema=read(base/'package.schema.json',True);reject_external_refs(schema);Draft202012Validator.check_schema(schema)
    documents=[]
    for name,data,kind in [('learning-package.json',package,'package'),('practice.ko.json',practice,'practice'),('SEVEN_PROGRAMME_CONTENT_STATUS_20261025_V5.json',status,'programmeStatus')]:
        errors=list(Draft202012Validator({**schema,'$ref':'#/$defs/'+kind},registry=Registry(retrieve=deny_retrieval)).iter_errors(data))
        assert not errors,[(name,list(e.path),e.validator) for e in errors]
        documents.append({'file':name,'kind':kind,'status':'PASS'})
    nodes=package['entities'];by_id={n['id']:n for n in nodes};by_code={(n['kind'],n['code']):n for n in nodes}
    expected={'lesson':1,'objective':5,'block':5,'scenario-evidence':4,'question':8,'explanation':8,'flashcard':6,'practice':1,'concept':4,'reference':2}
    assert Counter(n['kind'] for n in nodes)==expected
    assert len(nodes)==len(by_id)==len(by_code)==44
    assert package['counts']=={'entities':44,'relations':142,'objectives':5,'blocks':5,'scenarioEvidence':4,'questions':8,'explanations':8,'cards':6,'exercises':1,'concepts':4,'references':2}
    for entry in package['files']:
        p=local(entry['path']);read(p);assert hashlib.sha256(p.read_bytes()).hexdigest()==entry['sha256']
    for n in nodes:
        loc=n['locator'];p=local(loc['file']);data=read(p,p.suffix=='.json')
        if 'jsonPointer' in loc:assert p.suffix=='.json' and pointer(data,loc['jsonPointer'])['id']==n['id']
        else:assert p.suffix=='.md' and loc['fragment'] in anchors(data)
    triples={(r['source'],r['predicate'],r['target']) for r in package['relations']}
    assert len(triples)==len(package['relations'])==142
    ids={kind:{n['id'] for n in nodes if n['kind']==kind} for kind in expected}
    targets={'targetsObjective':'objective','usesConcept':'concept','usesEvidence':'scenario-evidence','hasExplanation':'explanation','citesPrimarySource':'reference','hasProgrammeContextSource':'reference'}
    for s,p,t in triples:
        assert s in by_id and t in by_id
        if p=='contains':assert by_id[s]['kind']=='lesson' and by_id[t]['kind']!='lesson'
        else:assert by_id[t]['kind']==targets[p]
        if p=='hasExplanation':assert by_id[s]['kind']=='question'
    assert {t for s,p,t in triples if p=='contains'}==set(by_id)-ids['lesson']
    answers=read(base/'answers.ko.md');lesson=read(base/'lesson.ko.md')
    def bindings(obj):
        for field,pred,kind in [('objectiveIds','targetsObjective','objective'),('conceptIds','usesConcept','concept'),('scenarioEvidenceIds','usesEvidence','scenario-evidence')]:
            assert set(obj[field])<=ids[kind]
            assert {t for s,p,t in triples if s==obj['id'] and p==pred}==set(obj[field])
    assert len(practice['questions'])==8
    for q in practice['questions']:
        assert q['id'] in ids['question'] and len(q['answerCriteria'])==3
        bindings(q)
        assert {t for s,p,t in triples if s==q['id'] and p=='hasExplanation'}=={by_code['explanation',q['code']]['id']}
        assert q['modelAnswer'] in answers and q['explanation'] in answers
        assert all(c in answers for c in q['answerCriteria']) and q['prompt'] in lesson
    bindings(practice['exercise'])
    assert set(practice['exercise']['objectiveIds'])==ids['objective']
    for kind in ['block','flashcard']:
        for n in [n for n in nodes if n['kind']==kind]:
            assert any(s==n['id'] and p=='targetsObjective' for s,p,t in triples)
            assert any(s==n['id'] and p=='usesConcept' for s,p,t in triples)
    for oid in ids['objective']:
        assert any(s in ids['question'] and p=='targetsObjective' and t==oid for s,p,t in triples)
    rights=package['assetReviewRecords'];assert len(rights)==44 and {r['entityId'] for r in rights}==set(by_id)
    for r in rights:
        assert r['status']=='UNKNOWN' and r['verificationDecision']=='HOLD'
        assert r['rightsholder'] is None and r['reviewer'] is None and r['decision'] is None
        assert all(v is None for v in r['allowedActions'].values())
    assert package['officialMappings']==[] and package['programme']['officialCriterionVersion'] is None
    assert all(type(package[k]) is int and package[k]==0 for k in ['canonicalWrites','learnerEvidenceWrites','newRuntimeExecutions'])

    snapshot=read(base/'source-context.snapshot.json',True);audit=read(base/'source-review.json',True)
    assert snapshot['libraryFileId']=='libfile_338e64b2139c8191918a1ccc58525ba9' and snapshot['versionId']=='47'
    assert len(snapshot['selectedValues'])==28
    for item in snapshot['selectedValues']:
        h=hashlib.sha256(json.dumps(item['value'],ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        assert h==item['valueSha256']
    assert len(audit['reviewedModules'])==17
    for module in audit['reviewedModules']:
        assert module['programmeId']=='cred:info_process_engineer' and len(module['reviewedFiles'])==4
        for record in module['reviewedFiles']:
            p=(root/record['path']).resolve(strict=True);p.relative_to(root/'content/drafts/info-process-engineer')
            assert hashlib.sha256(read(p).encode()).hexdigest()==record['sha256']
    connections=read(base/'concept-connections.json',True)
    assert connections['officialMappings']==[] and connections['officialCriterionVersion'] is None
    assert connections['publishable'] is False and connections['expertApproval']=='HOLD' and connections['publicationDecision']=='HOLD' and connections['rightsStatus']=='UNKNOWN'
    assert len(connections['connections'])==4
    for edge in connections['connections']:
        assert edge['source'] in ids['concept'] and edge['predicate']=='relatedEditorialContext'
        assert edge['state']=='PROPOSED' and edge['canonicalRelationId'] is None and edge['officialMapping'] is False
        assert edge['candidateKind'] in {'SHARED_CORE_CANDIDATE','NARROWER_APPLICATION_CANDIDATE','DIFFERENT_COURSE_CONTEXT'}
        target=pointer(snapshot,edge['targetSnapshotPointer']);assert target['id']==edge['target']
        assert hashlib.sha256(json.dumps(target,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()==edge['targetValueSha256']
    assert len({e['source'] for e in connections['connections']})==4

    registry=read(root/'SEVEN_CREDENTIAL_ONTOLOGY.md');web=read(root/'web/lib/data.ts')
    def blob(text):
        raw=text.encode();return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    assert blob(registry)==status['registry']['blobSha']=='829c4bdbc0468e11c099e0c40c0a56a9bc96f70a'
    assert blob(web)==status['uiData']['blobSha']=='1e9c370540b77cba54aed70a39e64ee3c9908fa0'
    pids=set(re.findall(r'\| `(cred:[a-z_]+|prog:[a-z_]+)` \|',registry));assert len(pids)==7
    names=dict(re.findall(r'\| `(cred:[a-z_]+|prog:[a-z_]+)` \| ([^|]+?) \|',registry))
    ui_names=dict(re.findall(r'id: "([^"]+)", name: "([^"]+)"',web.split('export const concepts:',1)[0]))
    rows=status['programmes'];assert {r['programmeId'] for r in rows}==pids
    assert status['parentHead']=='6f63abd7a9d3eb783f3e75e023a3b7549752b785'
    assert Counter(r['type'] for r in rows)=={'credential':6,'program':1}
    modules=[read(p,True) for p in sorted((root/'content/drafts').rglob('module.json'))];assert len(modules)==17
    module_counts=Counter(m['programme']['id'] for m in modules)
    all_ids=[];owners=[]
    for declaration in status['authoringPackages']:
        path=(root/'content'/declaration['path']).resolve(strict=True);path.relative_to(root/'content/drafts')
        owned=read(path,True);assert owned['programme']['id']==declaration['programmeId']
        owners.append(owned['programme']['id']);all_ids.extend(n['id'] for n in owned['entities'])
    expected_owners={'cred:isms_p_auditor','cred:cppg','cred:info_sec_engineer','cred:info_sec_industrial_engineer','cred:info_process_industrial_engineer'}
    assert set(owners)==expected_owners and len(owners)==5 and len(all_ids)==len(set(all_ids))==196
    for row in rows:
        assert row['nameKo']==names[row['programmeId']]==ui_names[row['uiCourseId']]
        assert row['type']==('credential' if row['programmeId'].startswith('cred:') else 'program')
        assert row['candidateModulesInParent']==module_counts[row['programmeId']]
        assert row['authoringPackagesInCurrentTree']==int(row['programmeId'] in expected_owners)
        assert row['addedInThisDraft']==int(row['programmeId']=='cred:info_process_industrial_engineer')
        assert row['complete'] is False
    # Read the executable itself before running the explicitly in-memory lab.
    read(base/'verify_lab.py');read(base/'lab.sql');read(base/'lab-cases.json')
    spec=importlib.util.spec_from_file_location('tables_keys_lab',base/'verify_lab.py');lab=importlib.util.module_from_spec(spec);spec.loader.exec_module(lab)
    lab_result=lab.run(base);assert lab_result['status']=='PASS' and lab_result['accepted']==2 and lab_result['rejected']==6
    def table_row(text,code):
        matches=[line for line in text.splitlines() if line.startswith('| '+code+' |')];assert len(matches)==1
        return [v.strip() for v in matches[0].split('|')[1:-1]]
    for result in lab_result['cases']:
        label='허용' if result['observedAccepted'] else '거절'
        assert table_row(lesson,result['code'])[3]==label
        answer=table_row(answers,result['code']);assert answer[1]==label
        assert [int(x) for x in answer[3:5]]==[len(result['after']['device']),len(result['after']['inspection'])]
    checker=Checker(root);link_count=0
    for file in [base/'lesson.ko.md',base/'answers.ko.md',root/'content/SEVEN_PROGRAMME_CONTENT_STATUS_20261025_V5.md',root/'content/TABLES_KEYS_BASICS_REVIEW_20261025.md']:
        for ref in markdown_links(read(file)):
            if not urlsplit(ref).scheme:checker.local(file.parent,ref,file,'tables-keys-package-link');link_count+=1
    assert not checker.errors,checker.errors
    for name,h in observed.items():assert hashlib.sha256((root/name).read_bytes()).hexdigest()==h
    return {'status':'PASS','scope':'PROPOSED_EDITORIAL_PACKAGE_NOT_OFFICIAL_MAPPING_OR_APP_RUNTIME','dependencies':versions,
      'schemaDocuments':documents,'entities':44,'relations':142,'rightsRecords':44,'questions':8,'answerCriteria':24,'cards':6,'exercises':1,'objectives':5,
      'contextRelationCandidates':4,'selectedSourceValues':28,'legacyModulesRead':17,'legacySourceFilesRead':68,
      'programmeRows':7,'programmeTypes':{'credential':6,'program':1},'authoringPackages':5,'crossPackageUniqueEntityIds':196,
      'labCases':8,'labAccepted':2,'labRejected':6,'sqliteVersion':lab_result['sqliteVersion'],'localLinksChecked':link_count,
      'inputSha256':dict(sorted(observed.items())),'changedInputs':[],'semanticExpertReview':'HOLD','officialMappingApproval':'HOLD','rightsStatus':'UNKNOWN','publishable':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[4]);args=parser.parse_args()
    try:result=main(args.root);code=0
    except Exception as exc:result={'status':'FAIL','errorType':type(exc).__name__,'detail':str(exc),'publishable':False};code=1
    print(json.dumps(result,ensure_ascii=False,indent=2));raise SystemExit(code)
