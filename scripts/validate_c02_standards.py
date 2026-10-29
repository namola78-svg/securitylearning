"""Run pinned C02 Draft 2020-12, provenance, RDF and SHACL candidate checks."""
from __future__ import annotations
import argparse, hashlib, json, platform, sys
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from rdflib import Dataset, Graph, Literal, Namespace, RDF, SKOS, URIRef
from rdflib.namespace import SH
from pyshacl import validate
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
BASE = Path('content/drafts/info-process-engineer/c02')
PROFILE = Path('ontology/editorial-rdf-c02-v1')
SOURCE_HEAD = '4265c5da4e536553b02feec81618cec5e65c513a'
PACKAGE_HEAD = 'f2a0c287567e2fe06531e4035842b67916c4ceaf'
E = Namespace('urn:securitylearning:editorial-rdf:v1:')
CLASSES = {k: ''.join(w.title() for w in k.split('-')) for k in
           ['lesson','objective','block','scenario-evidence','question','explanation','flashcard','practice','concept','reference']}


def sha(data): return hashlib.sha256(data).hexdigest()
def source_sha(data):
    # Git's pinned source files use LF. Normalize checkout CRLF so Windows
    # core.autocrlf does not turn a byte-identical source revision into a mismatch.
    return sha(data.replace(b'\r\n', b'\n'))
def node_iri(source_id):
    # Keep valid editorial IRIs byte-for-byte; scope legacy local asset IDs reversibly.
    if source_id.startswith('editorial:'): return URIRef(source_id)
    require(source_id in {f'Q{i}-EXPLANATION' for i in range(1,12)} | {'EX1-EXPLANATION','EX2-EXPLANATION'}, 'UNSCOPED_LOCAL_ID')
    return URIRef('urn:securitylearning:editorial-id:'+source_id)
def canonical(v): return json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
def require(ok, code):
    if not ok: raise ValueError(code)
def strict(data):
    def pairs(rows):
        out={}
        for k,v in rows:
            require(k not in out, 'DUPLICATE_JSON_KEY:'+k); out[k]=v
        return out
    return json.loads(data, object_pairs_hook=pairs, parse_constant=lambda s: (_ for _ in ()).throw(ValueError('NON_FINITE_JSON:'+s)))


def add_provenance(graph,node,path,ptr,value):
    graph.add((node,E.sourcePath,Literal(path)));graph.add((node,E.sourcePointer,Literal(ptr)))
    graph.add((node,E.sourceValueSha256,Literal(sha(canonical(value).encode()))))

def nquads(dataset):
    return ('\n'.join(sorted(line for line in dataset.serialize(format='nquads').splitlines() if line.strip()))+'\n').encode()

def check_scope(dataset,graph_uri):
    expected=URIRef(graph_uri)
    require(len(dataset.default_context)==0,'DEFAULT_GRAPH_NOT_EMPTY')
    require({g.identifier for g in dataset.contexts() if len(g)}=={expected},'UNEXPECTED_NAMED_GRAPH')

def check_dataset(dataset,graph_uri,shapes):
    check_scope(dataset,graph_uri)
    conforms,report,txt=validate(dataset.graph(URIRef(graph_uri)),shacl_graph=shapes,inference='none',advanced=False,meta_shacl=True,do_owl_imports=False,js=False,allow_warnings=False,allow_infos=False)
    require(isinstance(report,Graph),'SHACL_ENGINE_FAILURE')
    violations=[]
    for node in report.subjects(RDF.type,SH.ValidationResult):
        violations.append({key:str(report.value(node,SH[term]) or '') for key,term in [('focusNode','focusNode'),('sourceShape','sourceShape'),('path','resultPath'),('value','value'),('message','resultMessage'),('component','sourceConstraintComponent')]})
    return bool(conforms),report,txt,sorted(violations,key=canonical)

def package_contract(package):
    entities=package['entities']; relations=package['relations']; ids=[e['id'] for e in entities]
    expected_files={'module.json','lesson.ko.md','practice.ko.json','answers.ko.md','learning-guide.json','learning-guide.source.json'}
    require({item['path'] for item in package['files']}==expected_files and len(package['files'])==len(expected_files),
            'SOURCE_FILE_SET_DRIFT')
    require(len(ids)==len(set(ids)), 'DUPLICATE_ENTITY_ID')
    byid={e['id']:e for e in entities}
    triples=[(r['source'],r['predicate'],r['target']) for r in relations]
    require(len(triples)==len(set(triples)), 'DUPLICATE_RELATION')
    require(len(relations)==95 and package['counts']['relations']==95, 'RELATION_COUNT_DRIFT')
    require(len(entities)==53 and package['counts']['entities']==53, 'ENTITY_COUNT_DRIFT')
    allowed={'usesConcept':({'block','question','practice'},'concept'),
             'targetsObjective':({'block','question','practice'},'objective'),
             'hasExplanation':({'question'},'explanation')}
    for n in entities:
        require(n['canonicalId'] is None and n['reviewState']=='PROPOSED' and n['rightsStatus']=='UNKNOWN'
                and n['publicationDecision']=='HOLD' and n['publishable'] is False, 'ENTITY_AUTHORITY_ESCALATION')
    for r in relations:
        require(r['source'] in byid and r['target'] in byid, 'DANGLING_RELATION')
        require(r['predicate'] in allowed, 'UNSUPPORTED_PREDICATE')
        domains,rng=allowed[r['predicate']]
        require(byid[r['source']]['kind'] in domains and byid[r['target']]['kind']==rng, 'RELATION_DIRECTION_OR_RANGE')
        require(r['state']=='PROPOSED' and r['canonicalRelationId'] is None and r['officialMapping'] is False, 'RELATION_AUTHORITY_ESCALATION')
    rights=package['assetReviewRecords']
    require(len(rights)==53 and {r['entityId'] for r in rights}==set(ids), 'RIGHTS_RECORD_COVERAGE')
    for r in rights:
        require(r['status']=='UNKNOWN' and r['verificationDecision']=='HOLD' and r['publishable'] is False, 'RIGHTS_STATUS_ESCALATION')
        require(r['rightsholder'] is None and r['licenseOrPermissionBasis'] is None and all(v is None for v in r['allowedActions'].values()), 'RIGHTS_BASIS_INVENTED')
    require(package['officialMappings']==[] and package['canonicalWrites']==0 and package['learnerEvidenceWrites']==0
            and package['rightsStatus']=='UNKNOWN' and package['publicationDecision']=='HOLD' and package['publishable'] is False,
            'PACKAGE_AUTHORITY_ESCALATION')
    return byid


def source_hash_audit(base, package):
    base=base.resolve(strict=True)
    rows=[]
    for item in package['files']:
        candidate=base/item['path']
        path=candidate.resolve(strict=True)
        require(path.is_relative_to(base) and path.is_file() and not candidate.is_symlink(), 'UNSAFE_SOURCE_FILE:'+item['path'])
        actual=source_sha(path.read_bytes())
        rows.append({'path':str(BASE/item['path']),'expectedSha256':item['sha256'],'actualSha256':actual,'matches':actual==item['sha256']})
    return rows


def project(package, graph_uri):
    ds=Dataset(); g=ds.graph(URIRef(graph_uri))
    g.add((E.scheme,RDF.type,SKOS.ConceptScheme)); g.add((E.projection,RDF.type,E.Projection))
    for k,v in [('sourceHead',SOURCE_HEAD),('scope','C02_EDITORIAL_PACKAGE_ONLY'),('canonicalApproval','HOLD'),
                ('expertApproval','HOLD'),('officialMappingApproval','HOLD'),('publicationDecision','HOLD'),
                ('semanticEquivalenceApproved',False),('publishable',False),('canonicalWrites',0),('learnerEvidenceWrites',0)]:
        g.add((E.projection,E[k],Literal(v)))
    for i,n in enumerate(package['entities']):
        node=node_iri(n['id']); kind=n['kind']
        g.add((node,RDF.type,E.Entity));g.add((node,RDF.type,E[CLASSES[kind]]));g.add((node,E.id,Literal(n['id'])))
        g.add((node,E.kind,Literal(kind)));g.add((node,E.referenceOnly,Literal(False)))
        g.add((node,SKOS.prefLabel,Literal(n['labelKo'],lang='ko')))
        if kind=='concept': g.add((node,RDF.type,SKOS.Concept));g.add((node,SKOS.inScheme,E.scheme))
        for key,val in [('reviewState','PROPOSED'),('rightsStatus','UNKNOWN'),('publicationDecision','HOLD'),('publishable',False)]:g.add((node,E[key],Literal(val)))
        add_provenance(g,node,str(BASE/'learning-package.json'),f'/entities/{i}',n)
    seen=set()
    for i,edge in enumerate(package['relations']):
        trip=(edge['source'],edge['predicate'],edge['target']);require(trip not in seen,'DUPLICATE_RELATION');seen.add(trip)
        assertion=E['assertion:'+sha((str(BASE/'learning-package.json')+f'#/relations/{i}').encode())]
        s,p,o=node_iri(edge['source']),E[edge['predicate']],node_iri(edge['target']);g.add((s,p,o))
        for pred,obj in [(RDF.type,E.Assertion),(RDF.type,RDF.Statement),(RDF.subject,s),(RDF.predicate,p),(RDF.object,o),(E.reviewState,Literal('PROPOSED')),(E.officialMapping,Literal(False))]:g.add((assertion,pred,obj))
        add_provenance(g,assertion,str(BASE/'learning-package.json'),f'/relations/{i}',edge)
    require(len(list(g.subjects(RDF.type,E.Entity)))==53,'RDF_ENTITY_COUNT')
    require(len(seen)==95,'RDF_RELATION_COUNT')
    return ds


def run(root=ROOT, output=None):
    root=root.resolve(); output=(output or Path('/tmp/c02-standard-validation')).resolve()
    require(not output.is_relative_to(root),'OUTPUT_MUST_BE_OUTSIDE_REPOSITORY');output.mkdir(parents=True,exist_ok=True)
    base=root/BASE; profile=root/PROFILE
    stage={k:'NOT_RUN' for k in ['sourceManifest','jsonSchema','packageIntegrity','sourceHashes','projection','rdfParser','datasetScope','shapesParser','shacl']}
    result={'status':'FAIL','stages':stage,'startedAt':datetime.now(timezone.utc).isoformat(),'command':[sys.executable,*sys.argv],'pythonExecutable':sys.executable,'python':platform.python_version(),
            'engines':{'jsonschema':version('jsonschema'),'rdflib':version('rdflib'),'pyshacl':version('pyshacl')},
            'sourceHead':SOURCE_HEAD,'packageHead':PACKAGE_HEAD,'C02Only':True,'approval':{'canonical':'HOLD','expert':'HOLD','officialMapping':'HOLD','rights':'HOLD','publication':'HOLD','publishable':False,'canonicalWrites':0,'learnerEvidenceWrites':0}}
    current='sourceManifest'
    try:
        pb=(base/'learning-package.json').read_bytes(); sb=(base/'package.schema.json').read_bytes()
        package=strict(pb);schema=strict(sb)
        result['inputs']={'packageSha256':sha(pb),'schemaSha256':sha(sb),'shapeSha256':sha((profile/'shapes.ttl').read_bytes()),
                         'validatorSha256':sha(Path(__file__).read_bytes()),'existingValidatorSha256':sha((root/'scripts/validate_c02_learning_package.py').read_bytes()),
                         'standardsTestSha256':sha((root/'tests/test_c02_standards.py').read_bytes()),'existingTestSha256':sha((root/'tests/test_c02_learning_package.py').read_bytes()),
                         'packageDeclaredFiles':package['files'],'packagePath':str(BASE/'learning-package.json'),'schemaPath':str(BASE/'package.schema.json')}
        stage[current]='PASS'
        current='jsonSchema';Draft202012Validator.check_schema(schema)
        errs=list(Draft202012Validator(schema).iter_errors(package))
        result['jsonSchema']={'dialect':schema['$schema'],'schemaValid':True,'packageValid':not errs,
                              'errors':[{'path':list(e.absolute_path),'message':e.message} for e in errs]}
        require(not errs,'JSON_SCHEMA_VALIDATION_FAILED');stage[current]='PASS'
        current='packageIntegrity'; package_contract(package);stage[current]='PASS'
        current='sourceHashes';audit=source_hash_audit(base,package);result['sourceHashAudit']=audit
        stage[current]='PASS' if all(x['matches'] for x in audit) else 'FAIL'
        # Keep independent RDF/SHACL checks runnable even if an external source byte pin fails.
        current='projection';graph_uri='urn:securitylearning:editorial-rdf:c02:'+PACKAGE_HEAD
        ds=project(package,graph_uri);raw=nquads(ds);(output/'projection.nq').write_bytes(raw)
        result['rdfInputSha256']=sha(raw);result['counts']={'entities':53,'relations':95,'assertions':95,'namedGraph':graph_uri};stage[current]='PASS'
        current='rdfParser';parsed=Dataset();parsed.parse(data=raw,format='nquads');stage[current]='PASS'
        current='datasetScope';check_scope(parsed,graph_uri);stage[current]='PASS'
        current='shapesParser';shapes=Graph().parse(profile/'shapes.ttl',format='turtle');result['shapesTriples']=len(shapes);stage[current]='PASS'
        current='shacl';conforms,report,txt,violations=check_dataset(parsed,graph_uri,shapes)
        report.serialize(destination=str(output/'shacl-report.ttl'),format='turtle');(output/'shacl-report.txt').write_text(txt)
        result['violations']=violations;stage[current]='PASS' if conforms else 'FAIL';require(conforms,'SHACL_NONCONFORMING')
        result['rdfShaclStatus']='PASS_SCOPED'
        result['status']='VALIDATION_HOLD_SOURCE_HASH_MISMATCH' if not all(x['matches'] for x in audit) else 'PASS_SCOPED'
    except Exception as exc:
        result['error']=type(exc).__name__+': '+str(exc)
        if stage.get(current)=='NOT_RUN':stage[current]='FAIL'
    result['exitCode']=0 if result['status']=='PASS_SCOPED' else 1
    result['completedAt']=datetime.now(timezone.utc).isoformat()
    (output/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=ROOT);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    r=run(a.root,a.output);print(json.dumps(r,ensure_ascii=False,indent=2));sys.exit(r['exitCode'])
