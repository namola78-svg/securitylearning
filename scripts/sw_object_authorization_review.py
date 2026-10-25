"""Read-only QA for the first SW program package. No approval or runtime writes."""
from __future__ import annotations
import argparse
import collections
import copy
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import re
import subprocess
import sys

PACKAGE = Path('content/drafts/sw-weakness/object-authorization')
BASE = '6d436e3ad66e4688994bd555a11539530c5c7296'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def strict_json(text):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, 'DUPLICATE_JSON_KEY:' + key)
            result[key] = value
        return result
    return json.loads(text, object_pairs_hook=pairs)


def load(path):
    return strict_json(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def value_sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(',', ':')).encode()).hexdigest()


def local(root, path):
    resolved = (root / path).resolve()
    require(resolved.is_relative_to(root.resolve()), 'NONLOCAL_PATH')
    require(resolved.is_file(), 'MISSING_FILE:' + str(path))
    return resolved


def pointer(value, path):
    require(path == '' or path.startswith('/'), 'POINTER_SYNTAX')
    for part in path.split('/')[1:]:
        part = part.replace('~1', '/').replace('~0', '~')
        value = value[int(part)] if isinstance(value, list) else value[part]
    return value


def local_schema(value):
    if isinstance(value, dict):
        for key, child in value.items():
            if key in ('$ref', '$dynamicRef'):
                require(isinstance(child, str) and child.startswith('#'), 'EXTERNAL_SCHEMA_REF')
            local_schema(child)
    elif isinstance(value, list):
        for child in value:
            local_schema(child)


def review(root):
    root = Path(root).resolve()
    base = root / PACKAGE
    scope_path = base / 'source-scope.json'
    require(sha(scope_path) == SOURCE_SCOPE_SHA256, 'SOURCE_SCOPE_CHANGED')
    scope = load(scope_path)
    require(scope['baseHead'] == BASE, 'BASE_DRIFT')
    observed = {}
    for pin in scope['compatibilityInputPins'] + scope['sourceFilePins']:
        f = local(root, pin['path'])
        b = f.read_bytes()
        require(hashlib.sha256(b).hexdigest() == pin['sha256'], 'SOURCE_SHA256_CHANGED:' + pin['path'])
        require(hashlib.sha1(b'blob ' + str(len(b)).encode() + b'\0' + b).hexdigest() == pin['blobSha'], 'SOURCE_BLOB_CHANGED')
        observed[pin['path']] = pin['sha256']
    p = load(base / 'learning-package.json')
    practice = load(base / 'practice.ko.json')
    cards = load(base / 'flashcards.ko.json')
    for pin in p['files']:
        f = local(base, pin['path'])
        require(sha(f) == pin['sha256'], 'PACKAGE_FILE_CHANGED:' + pin['path'])
        observed[str(PACKAGE / pin['path'])] = pin['sha256']
    # Verify installed versions against the preserved hash-locked dependency list.
    deps = {}
    for line in (root / 'content/validation/schema-engine-linux-cp312.lock').read_text().splitlines():
        if not line or line.startswith('#'):
            continue
        m = re.fullmatch(r'([\w-]+)==([^ ]+) --hash=sha256:([0-9a-f]{64})', line)
        require(m is not None, 'DEPENDENCY_LOCK_SYNTAX')
        name, expected, _ = m.groups()
        require(version(name) == expected, 'DEPENDENCY_VERSION:' + name)
        deps[name] = expected
    require(len(deps) == 6, 'DEPENDENCY_COUNT')
    from jsonschema import Draft202012Validator
    from referencing import Registry

    def deny(uri):
        raise ValueError('EXTERNAL_SCHEMA_RETRIEVAL:' + str(uri))

    registry = Registry(retrieve=deny)
    require(sha(base / 'package.schema.json') == PACKAGE_SCHEMA_SHA256, 'PACKAGE_SCHEMA_CHANGED')
    schema = load(base / 'package.schema.json')
    local_schema(schema)
    Draft202012Validator.check_schema(schema)
    documents = []

    def validate(data, sch, kind, path):
        local_schema(sch)
        Draft202012Validator.check_schema(sch)
        errors = list(Draft202012Validator({**sch, '$ref': '#/$defs/' + kind}, registry=registry).iter_errors(data))
        require(not errors, 'SCHEMA_INVALID:' + path + ':' + ';'.join(e.message for e in errors))
        documents.append({'path': path, 'definition': kind, 'status': 'PASS'})

    for data, kind, file in [(p, 'package', 'learning-package.json'), (practice, 'practice', 'practice.ko.json'),
                              (cards, 'flashcards', 'flashcards.ko.json')]:
        validate(data, schema, kind, str(PACKAGE / file))
    v6path = 'content/SEVEN_PROGRAMME_CONTENT_STATUS_20261025_V6.json'
    v6 = load(root / v6path)
    validate(v6, schema, 'programmeStatus', v6path)
    require(p['programme']['id'] == 'prog:sw_weakness_diagnostician' and p['programme']['type'] == 'program', 'PROGRAMME_TYPE')
    # Canonical original values, not the newly packaged wrappers, define reuse.
    records = load(root / 'content/bridges/handbook-v47/source-values.json')['records']
    recs = {r['pointer']: r for r in records}
    ta = recs['/sevenTrackAccessContent']['value']['lessons'][6]
    for pin in scope['selectedValuePins']:
        value = None
        for prefix, r in recs.items():
            if pin['pointer'] == prefix or pin['pointer'].startswith(prefix + '/'):
                suffix = pin['pointer'][len(prefix):]
                value = pointer(r['value'], suffix)
                break
        require(value is not None and value_sha(value) == pin['valueSha256'], 'SELECTED_SOURCE_CHANGED')
        require(value['id'] == pin['id'] and value['reviewState'] == pin['sourceReviewState'] == 'NOT_REVIEWED', 'SOURCE_REVIEW_ESCALATED')
    require(scope['sourceCaseTable'] == ta['caseTable'] and scope['sourceCodeExcerpt'] == ta['codeExcerpt'], 'SOURCE_EXECUTION_CHANGED')
    require([r[2:] for r in ta['caseTable']['rows']] == [['허용','NOT_RUN'],['허용','NOT_RUN'],['거절','NOT_RUN'],['거절','NOT_RUN']], 'G_EXPECTATION')
    require(p['objectives'] == [{k: o[k] for k in ('id','code','text')} for o in ta['learningObjectives']], 'OBJECTIVE_REUSE')
    concept_values = {r['value'].get('id'): r['value'] for r in records}
    require(p['concepts'] == [{'id':cid,'code':concept_values[cid]['code'],
                             'titleKo':concept_values[cid]['prefLabel']['value'],
                             'definitionKo':concept_values[cid]['definition']} for cid in ta['conceptIds']], 'CONCEPT_REUSE')
    for source, q in zip(ta['questions'], practice['questions'][:3]):
        for old, new in [('id','id'),('code','code'),('prompt','prompt'),('answer','modelAnswer'),
                         ('explanation','explanation'),('answerCriteria','answerCriteria'),
                         ('objectiveIds','objectiveIds'),('conceptIds','conceptIds')]:
            require(q[new] == source[old], 'QUESTION_REUSE:' + source['code'] + ':' + old)
    text = (base / 'lesson.ko.md').read_text()
    for section in ta['sections']:
        require(section['title'] in text and all(x in text for x in section['paragraphs']), 'PROSE_REUSE')
    require(scope['sourceWorksheet'] == ta['worksheet'] and scope['sourcePinsPreserved'] == ta['sourcePins'], 'LEGACY_EVIDENCE_LOST')
    ids = [e['id'] for e in p['entities']]
    require(len(ids) == len(set(ids)) == 30, 'ENTITY_ID_COUNT')
    entities = {e['id']: e for e in p['entities']}
    reused = [ta['id']] + ta['objectiveIds'] + [q['id'] for q in ta['questions']] + ta['conceptIds']
    require(scope['reusedEditorialIds'] == reused and len(reused) == 10, 'REUSED_ID_DRIFT')
    require(set(scope['newEditorialIds']) == set(ids) - set(reused) and len(scope['newEditorialIds']) == 20, 'NEW_ID_COUNT')
    for e in p['entities']:
        loc = e['locator']
        f = local(base, loc['file'])
        if 'jsonPointer' in loc:
            require(pointer(load(f), loc['jsonPointer'])['id'] == e['id'], 'LOCATOR_ID_MISMATCH')
        if 'fragment' in loc:
            require('<a id="' + loc['fragment'] + '"></a>' in f.read_text(), 'MISSING_ANCHOR')
    for kind, rows in [('objective',p['objectives']), ('concept',p['concepts']),
                       ('scenario-evidence',p['scenarioEvidence']), ('reference',p['references']),
                       ('question',practice['questions']), ('flashcard',cards['cards']),
                       ('practice',[practice['exercise']])]:
        row_ids=[x['id'] for x in rows]
        require(len(row_ids)==len(set(row_ids)) and set(row_ids)=={e['id'] for e in p['entities'] if e['kind']==kind}, 'ENTITY_COLLECTION_MISMATCH:'+kind)
    require({r['entityId'] for r in p['assetReviewRecords']} == set(ids) and len(p['assetReviewRecords']) == len(ids), 'RIGHTS_COVERAGE')
    kinds = collections.Counter(e['kind'] for e in p['entities'])
    expected_counts = {'entities':len(ids),'relations':len(p['relations']),'objectives':kinds['objective'],
                       'blocks':kinds['block'],'scenarioEvidence':kinds['scenario-evidence'],
                       'questions':kinds['question'],'explanations':kinds['explanation'],
                       'cards':kinds['flashcard'],'exercises':kinds['practice'],
                       'concepts':kinds['concept'],'references':kinds['reference']}
    require(p['counts'] == expected_counts, 'COUNTS_DRIFT')
    triples = [(r['source'], r['predicate'], r['target']) for r in p['relations']]
    require(len(triples) == len(set(triples)), 'DUPLICATE_RELATION')
    allowed = {'contains':('lesson', set(kinds)-{'lesson'}), 'targetsObjective':({'block','question','explanation','flashcard','practice'},'objective'),
               'usesConcept':({'objective','block','question','explanation','flashcard','practice'},'concept'),
               'usesEvidence':({'question','practice'},'scenario-evidence'),
               'hasExplanation':('question','explanation'), 'citesPrimarySource':('lesson','reference')}
    for a, pred, b in triples:
        require(a in entities and b in entities and pred in allowed, 'DANGLING_RELATION')
        left, right = allowed[pred]
        require(entities[a]['kind'] in ({left} if isinstance(left,str) else left) and
                entities[b]['kind'] in ({right} if isinstance(right,str) else right), 'RELATION_DIRECTION_KIND')
    required = {(ta['id'],'contains',e['id']) for e in p['entities'] if e['id'] != ta['id']}
    emap = {e['code']:e['id'] for e in p['scenarioEvidence']}
    for source, q in zip(ta['questions'], practice['questions'][:3]):
        require(q['scenarioEvidenceIds'] == [emap[x] for x in source['caseRecordReferences']], 'CASE_BINDING')
    for q in practice['questions']:
        exp = [e for e in p['entities'] if e['kind']=='explanation' and e['code']==q['code']+'-A']
        require(len(exp)==1, 'EXPLANATION_COUNT')
        required.add((q['id'],'hasExplanation',exp[0]['id']))
        require(q['modelAnswer'] in (base/'answers.ko.md').read_text() and q['explanation'] in (base/'answers.ko.md').read_text(), 'ANSWER_TEXT')
        for o in q['objectiveIds']:required.add((exp[0]['id'],'targetsObjective',o))
        for c in q['conceptIds']:required.add((exp[0]['id'],'usesConcept',c))
    for x in practice['questions'] + [practice['exercise']] + cards['cards']:
        for key, pred in [('objectiveIds','targetsObjective'),('conceptIds','usesConcept'),('scenarioEvidenceIds','usesEvidence')]:
            for target in x.get(key,[]):required.add((x['id'],pred,target))
    for ref in p['references']:required.add((ta['id'],'citesPrimarySource',ref['id']))
    require(required <= set(triples), 'MISSING_REQUIRED_RELATION')
    for o in p['objectives']:
        incoming = {entities[a]['kind'] for a,pred,b in triples if pred=='targetsObjective' and b==o['id']}
        require({'block','question','explanation','flashcard','practice'} <= incoming, 'OBJECTIVE_PATH_INCOMPLETE')
    # Six compatible packages are schema-checked separately; immutable V5 remains historical.
    v5 = load(root/'content/SEVEN_PROGRAMME_CONTENT_STATUS_20261025_V5.json')
    sibling_ids=[]
    for row in v5['authoringPackages']:
        directory = root/'content'/Path(row['path']).parent
        sibling = load(directory/'learning-package.json')
        sibling_ids += [e['id'] for e in sibling['entities']]
        for file,kind in [('learning-package.json','package'),('practice.ko.json','practice')]:
            validate(load(directory/file),load(directory/'package.schema.json'),kind,str((directory/file).relative_to(root)))
    validate(v5,load(root/'content/drafts/info-process-industrial-engineer/tables-keys/package.schema.json'),'programmeStatus','content/SEVEN_PROGRAMME_CONTENT_STATUS_20261025_V5.json')
    require(len(sibling_ids)==196 and not set(sibling_ids)&set(ids), 'SIBLING_ID_COLLISION')
    expected_v6=copy.deepcopy(v5)
    expected_v6.update(formatRevision=6,parentHead=BASE,newPackage='drafts/sw-weakness/object-authorization/learning-package.json')
    for row in expected_v6['programmes']:
        row['addedInThisDraft']=int(row['type']=='program')
        if row['type']=='program':row.update(authoringPackagesInCurrentTree=1,nextAuthoringFocus=v6['programmes'][4]['nextAuthoringFocus'])
    expected_v6['totals'].update(parentProgrammeAuthoringPackages=5,allProgrammeAuthoringPackages=6)
    for a in expected_v6['authoringPackages']:a['treatment']='PRESERVED_PARENT_PACKAGE'
    expected_v6['authoringPackages'].append({'programmeId':'prog:sw_weakness_diagnostician','path':expected_v6['newPackage'],'treatment':'NEW_IN_THIS_DRAFT'})
    expected_v6['handbookRead']['scope']=v6['handbookRead']['scope']
    require(v6==expected_v6, 'STATUS_V6_DRIFT')
    # Real execution now, then compare with the independently retained receipt.
    executed = subprocess.run([sys.executable,str(base/'verify_lab.py')],capture_output=True,text=True,timeout=15)
    require(executed.returncode==0, 'SYNTHETIC_EXECUTION_FAILED:' + executed.stdout + executed.stderr)
    actual = strict_json(executed.stdout)
    saved = load(base/'execution.receipt.json')
    # The Python patch version is environment metadata; all observations and input hashes must match.
    same=copy.deepcopy(saved);same['python']=actual['python']
    require(actual==same and actual['status']=='PASS', 'RECEIPT_MISMATCH')
    require(actual['originalTA07ExecutionState']==actual['actualApplicationExploit']==actual['concurrencyAndCache']=='NOT_RUN', 'EXECUTION_SCOPE_ESCALATION')
    for path,digest in observed.items():require(sha(local(root,path))==digest,'READ_INPUT_CHANGED')
    return {'status':'PASS','scope':'EDITORIAL_REUSE_AND_SYNTHETIC_MEMORY_ONLY','baseHead':BASE,
            'dependencies':deps,'sourcePinCount':len(scope['compatibilityInputPins']),
            'newSchemaDocuments':documents[:4],'preservedSchemaDocuments':documents[4:],
            'counts':p['counts'],'reusedEditorialIds':10,'newEditorialEntityIds':20,
            'siblingEntities':196,'sixPackageUniqueEntityIds':len(set(sibling_ids+ids)),
            'newStaticCases':actual['staticCaseCount'],'serialRevocationRequests':2,'dualRoleRevocationRequests':2,
            'negativeControlCases':len(actual['negativeControl']),
            'originalTA07ExecutionState':'NOT_RUN','actualApplicationExploit':'NOT_RUN',
            'concurrencyAndCache':'NOT_RUN','learnerState':'NOT_OBSERVED',
            'canonicalWrites':0,'learnerEvidenceWrites':0,'officialMappingApproval':'HOLD',
            'expertApproval':'HOLD','rightsStatus':'UNKNOWN','rightsApproval':'HOLD',
            'publicationDecision':'HOLD','publishable':False}


# Source selection is fixed independently of mutable package declarations.
PACKAGE_SCHEMA_SHA256 = 'e0a722c5d0f6089fead461f0a683402f93cb191e44cd61943cfe504ba4ae35bd'
SOURCE_SCOPE_SHA256 = '36232bd8ecd83d6f9f944b9bae74cbcc9273be3aafc29632956029d2b5586c4a'

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    args=parser.parse_args()
    try:
        print(json.dumps(review(args.root),ensure_ascii=False,indent=2))
    except Exception as exc:
        print(json.dumps({'status':'FAIL','error':str(exc),'publishable':False},ensure_ascii=False))
        raise SystemExit(1)
