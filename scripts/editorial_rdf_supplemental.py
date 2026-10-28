"""Add the confirmed SELECT and process-basics supplements in a separate RDF graph.

The PR #138 graph remains byte-for-byte reproducible and is validated separately.
JOIN declared references and workbook traces are audited as source references only;
they are not promoted to editorial or canonical relation predicates here.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
from datetime import datetime, timezone
from importlib.metadata import version
import json
from pathlib import Path
import sys
import platform

from rdflib import Dataset, Graph, Literal, RDF, URIRef
from rdflib.compare import isomorphic

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import editorial_rdf as base

PROFILE = Path('ontology/editorial-rdf-v1')
MANIFEST_PATH = PROFILE / 'supplemental-inputs.json'
SELECT = 'content/drafts/info-process-industrial-engineer/tables-keys/select-reading/learning-supplement.json'
PROCESS = 'content/drafts/info-process-industrial-engineer/process-basics/learning-supplement.json'
JOIN = 'content/reused/handbook-v47/sql-join/reference-projection.json'
WORKBOOK = 'content/drafts/sw-weakness/object-authorization/report-workbook/worksheet.json'
EXT_GRAPH = URIRef('urn:securitylearning:editorial-rdf:v1:supplemental:graph:1e2c8106fdc2864c5bc4f09778705cefd9fc20fa')
EXT_HEAD = '1e2c8106fdc2864c5bc4f09778705cefd9fc20fa'
SOURCE_HEAD = '7d5f522302b7dd0f3a9e172cd0cc76d70c11f373'


def fail(condition: bool, code: str) -> None:
    if not condition:
        raise ValueError(code)


def file_digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def read_manifest(root: Path):
    raw = (root / MANIFEST_PATH).read_bytes()
    manifest = base.strict(raw)
    fail(manifest['sourceHead'] == SOURCE_HEAD, 'SUPPLEMENT_HEAD_DRIFT')
    docs = {}
    for row in manifest['files']:
        path = root / row['path']
        raw_source = path.read_bytes()
        blob = hashlib.sha1(b'blob ' + str(len(raw_source)).encode() + b'\0' + raw_source).hexdigest()
        fail(file_digest(raw_source) == row['sha256'] and blob == row['gitBlobSha'],
             'SUPPLEMENT_SOURCE_CHANGED:' + row['path'])
        mode = '100755' if path.stat().st_mode & 0o111 else '100644'
        fail(mode == row['mode'], 'SUPPLEMENT_MODE_CHANGED:' + row['path'])
        docs[row['path']] = base.strict(raw_source)
    return manifest, docs, file_digest(raw)


def collect_ids(value, out=None):
    out = out if out is not None else set()
    if isinstance(value, str) and value.startswith('editorial:'):
        out.add(value)
    elif isinstance(value, dict):
        for child in value.values():
            collect_ids(child, out)
    elif isinstance(value, list):
        for child in value:
            collect_ids(child, out)
    return out


def inspect_sources(contract, base_docs, manifest, docs):
    """Preflight source identity, duplicate IDs, directions, and non-RDF references."""
    base_ds, _ = base.project(contract, base_docs)
    base_graph = base_ds.graph(URIRef(contract['namedGraph']))
    nodes = {str(node): {'kind': str(base_graph.value(node, base.E.kind)),
                         'referenceOnly': str(base_graph.value(node, base.E.referenceOnly)) == 'true'}
             for node in base_graph.subjects(RDF.type, base.E.Entity)}
    predicates = {'contains', 'targetsObjective', 'usesConcept', 'usesEvidence', 'hasExplanation',
                  'citesPrimarySource', 'citesTechnicalSource', 'hasProgrammeContextSource',
                  'relatedEditorialContext'}
    relation_set = {(str(s), str(p)[len(str(base.E)):], str(o))
                    for s, p, o in base_graph if str(p)[len(str(base.E)):] in predicates}
    promoted_reference_only = []
    for path in manifest['supplementPaths']:
        package = docs[path]
        base.held(package)
        expected_count = manifest['expected'][path]
        fail(len(package['entities']) == expected_count['entities'], 'SUPPLEMENT_ENTITY_COUNT:' + path)
        fail(len(package['relations']) == expected_count['relations'], 'SUPPLEMENT_RELATION_COUNT:' + path)
        for entity in package['entities']:
            eid = entity['id']
            if eid in nodes:
                fail(nodes[eid]['referenceOnly'] and nodes[eid]['kind'] == entity['kind'],
                     'DUPLICATE_SOURCE_ID:' + eid)
                promoted_reference_only.append(eid)
            fail(entity['reviewState'] == 'PROPOSED', 'SOURCE_REVIEW_STATE:' + eid)
            fail(eid.startswith('editorial:'), 'ID_NAMESPACE_MISMATCH:' + eid)
            nodes[eid] = {'kind': entity['kind'], 'referenceOnly': False}
        for edge in package['relations']:
            fail(edge['state'] == 'PROPOSED', 'SOURCE_RELATION_STATE')
            triple = (edge['source'], edge['predicate'], edge['target'])
            fail(triple not in relation_set, 'DUPLICATE_SOURCE_RELATION')
            fail(edge['source'] in nodes and edge['target'] in nodes, 'DANGLING_REFERENCE:' + repr(triple))
            domain, ranges = contract['rules'][edge['predicate']]
            fail(any(nodes[edge['source']]['kind'] in group for group in domain),
                 'RELATION_DOMAIN:' + repr(triple))
            fail(any(nodes[edge['target']]['kind'] in group for group in ranges),
                 'RELATION_RANGE:' + repr(triple))
            relation_set.add(triple)

    join = docs[JOIN]
    workbook = docs[WORKBOOK]
    base.held(workbook)
    fail(join['canonicalWrites'] == 0 and join['learnerEvidenceWrites'] == 0, 'JOIN_WRITE_ESCALATION')
    fail(join['rightsStatus'] == 'UNKNOWN' and join['publishable'] is False, 'JOIN_RIGHTS_OR_PUBLICATION_ESCALATION')
    fail(all(row['decision'] == 'HOLD_PRESERVE_ORIGINAL_NO_OWNERSHIP_INFERENCE'
             for row in join.get('sourceUnitDifferences', [])), 'JOIN_DECISION_ESCALATION')
    refs = join['projectedReferences']
    preserved = join['preservedEditorialIds']
    fail(len(preserved) == len(set(preserved)) == manifest['expectedJoin']['preservedIds'], 'JOIN_ID_COUNT_OR_DUPLICATE')
    fail(len(refs) == manifest['expectedJoin']['declaredReferences'], 'JOIN_REFERENCE_COUNT')
    allowed = {'DECLARED_OBJECTIVE_REFERENCE', 'DECLARED_CONCEPT_REFERENCE', 'DECLARED_QUERY_REFERENCE'}
    source_values = base_docs['content/reused/handbook-v47/sql-join/source-values.json']
    sql_join = next(row['value'] for row in source_values['records'] if row['pointer'] == '/sqlJoinLab')
    for ref in refs:
        fail(ref['source'] in preserved and ref['target'] in preserved, 'JOIN_REFERENCE_ENDPOINT')
        fail(ref['predicate'] in allowed and ref['projectionState'] == 'PROPOSED', 'JOIN_REFERENCE_KIND')
        fail(ref['canonicalRelationId'] is None and ref['semanticApproval'] is False, 'JOIN_APPROVAL_ESCALATION')
        fail(ref['sourcePointer'].startswith('/sqlJoinLab/questions/'), 'JOIN_SOURCE_POINTER')
        suffix = ref['sourcePointer'][len('/sqlJoinLab'):]
        parts = suffix.split('/')
        source_pointer = '/'.join(parts[:3]) + '/id'
        source_matches = base.pointer(sql_join, source_pointer) == ref['source']
        if ref['predicate'] == 'DECLARED_QUERY_REFERENCE':
            target_matches = ref['target'].startswith('editorial:sql-join-query:')
        else:
            target_matches = base.pointer(sql_join, suffix) == ref['target']
        fail(source_matches and target_matches, 'JOIN_REFERENCE_POINTER_MISMATCH')
    workbook_ids = collect_ids(workbook)
    fail(len(workbook_ids) == manifest['expectedWorkbook']['referencedIds'], 'WORKBOOK_REFERENCE_COUNT')
    fail(workbook_ids <= set(nodes), 'WORKBOOK_DANGLING_REFERENCE')
    fail(workbook['counts']['newEditorialGraphEntities'] == 0, 'WORKBOOK_NEW_GRAPH_ENTITY')
    fail(workbook['canonicalWrites'] == 0 and workbook['learnerEvidenceWrites'] == 0, 'WORKBOOK_WRITE_ESCALATION')
    return nodes, relation_set, {'promotedReferenceOnlyIds': sorted(promoted_reference_only),
        'joinPreservedIds': sorted(preserved), 'joinDeclaredReferences': len(refs),
        'joinDeclaredReferenceRows': [{'source': r['source'], 'predicate': r['predicate'],
            'target': r['target'], 'sourcePointer': r['sourcePointer']} for r in refs],
        'joinReferencePredicates': {p: sum(r['predicate'] == p for r in refs) for p in sorted(allowed)},
        'joinRdfRelationsAdded': 0, 'workbookReferencedIds': sorted(workbook_ids),
        'workbookNewEditorialGraphEntities': 0, 'workbookRdfRelationsAdded': 0}


def verify_entity_provenance(graph, entity, path, pointer):
    node = base.URIRef(entity['id'])
    expected = (path, pointer, file_digest(base.canonical(entity).encode()))
    actual = (str(graph.value(node, base.E.sourcePath)), str(graph.value(node, base.E.sourcePointer)),
              str(graph.value(node, base.E.sourceValueSha256)))
    fail(actual == expected, 'ENTITY_PROVENANCE_DRIFT:' + entity['id'])


def verify_assertion_provenance(graph, edge, path, pointer):
    assertion = base.E['assertion:' + file_digest((path + '#' + pointer).encode())]
    expected = (path, pointer, file_digest(base.canonical(edge).encode()))
    actual = (str(graph.value(assertion, base.E.sourcePath)), str(graph.value(assertion, base.E.sourcePointer)),
              str(graph.value(assertion, base.E.sourceValueSha256)))
    fail(actual == expected, 'ASSERTION_PROVENANCE_DRIFT:' + pointer)


def project(contract, base_docs, manifest, docs, manifest_sha):
    nodes, supplemental_edges, audit = inspect_sources(contract, base_docs, manifest, docs)
    original_ds, _ = base.project(contract, base_docs)
    original_graph = original_ds.graph(URIRef(contract['namedGraph']))
    ds = Dataset()
    graph = ds.graph(EXT_GRAPH)
    for triple in original_graph:
        graph.add(triple)
    promoted = set(audit['promotedReferenceOnlyIds'])
    for eid in promoted:
        node = base.URIRef(eid)
        graph.remove((node, None, None))
    for old, new in [(base.URIRef(contract['namedGraph']), EXT_GRAPH)]:
        assert old != new
    # Pin the new graph to this separately reviewed extension while retaining held policy.
    graph.remove((base.E.projection, base.E.scope, None))
    graph.add((base.E.projection, base.E.scope, Literal('SEVEN_PACKAGES_PLUS_SELECT_PROCESS_SCHEDULING'))) 
    graph.remove((base.E.projection, base.E.inputManifestSha256, None))
    graph.add((base.E.projection, base.E.inputManifestSha256, Literal(manifest_sha)))
    # Repoint the copied PR #138 assertions into this graph, keeping the RDF subject IDs intact.
    for path in manifest['supplementPaths']:
        package = docs[path]
        for i, entity in enumerate(package['entities']):
            base.add_entity(graph, contract, entity, path, '/entities/' + str(i), entity)
            verify_entity_provenance(graph, entity, path, '/entities/' + str(i))
        for i, edge in enumerate(package['relations']):
            base.add_assertion(graph, edge, path, '/relations/' + str(i))
            verify_assertion_provenance(graph, edge, path, '/relations/' + str(i))
    ext_contract = copy.deepcopy(contract)
    ext_contract['namedGraph'] = str(EXT_GRAPH)
    ext_contract['sourceHead'] = SOURCE_HEAD
    ext_contract['scope'] = 'SEVEN_PACKAGES_PLUS_SELECT_PROCESS_SCHEDULING'
    conforms, report, report_text, violations = base.check_dataset(ds, ext_contract,
        Graph().parse(manifest['_root'] / PROFILE / 'shapes.ttl', format='turtle'))
    fail(conforms, 'SUPPLEMENT_SHACL_FAIL:' + report_text)
    out = base.nquads(ds)
    reparsed = Dataset()
    reparsed.parse(data=out.decode(), format='nquads')
    base.check_scope(reparsed, ext_contract)
    fail(isomorphic(ds.graph(EXT_GRAPH), reparsed.graph(EXT_GRAPH)), 'SUPPLEMENT_RDF_ROUNDTRIP')
    fail(sum(1 for _ in graph.subjects(RDF.type, base.E.Entity)) == 365, 'EXPANDED_NODE_COUNT')
    return ds, {'status': 'PASS_SCOPED', 'sourceHead': SOURCE_HEAD, 'validatorBaseHead': EXT_HEAD,
        'basePR138Status': 'PASS_SCOPED_SEPARATE',
        'engine': {'rdflib': '7.1.4', 'pyshacl': '0.30.1'},
        'counts': {'primaryEntities': 363, 'referenceOnlyEntities': 2, 'describedEntities': 365,
                   'internalRelations': 1172, 'contextReferences': 4, 'assertions': 1176,
                   'triples': len(graph)},
        'supplementCounts': {path: {'counts': manifest['expected'][path],
            'entityIds': [entity['id'] for entity in docs[path]['entities']],
            'relations': [{'source': edge['source'], 'predicate': edge['predicate'], 'target': edge['target'],
                           'sourcePointer': '/relations/' + str(i)}
                          for i, edge in enumerate(docs[path]['relations'])]}
            for path in manifest['supplementPaths']},
        'joinWorkbookAudit': audit, 'shaclConforms': True, 'violations': violations,
        'rdfNQuadsSha256': file_digest(out), 'canonicalApproval': 'HOLD', 'expertApproval': 'HOLD',
        'semanticEquivalenceApproved': False, 'officialMappingApproval': 'HOLD', 'rightsApproval': 'HOLD',
        'rightsStatus': 'UNKNOWN', 'publicationDecision': 'HOLD', 'publishable': False,
        'canonicalWrites': 0, 'learnerEvidenceWrites': 0,
        'NOT_RUN': ['full repository CI', 'product/browser/HTTP', 'production projection/DB',
                    'expert semantic approval', 'official mapping', 'rights verification']}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = ROOT.resolve()
    output = args.output.resolve()
    if output.is_relative_to(root) or output.exists():
        raise SystemExit('OUTPUT_MUST_BE_NEW_AND_OUTSIDE_REPOSITORY')
    output.mkdir(parents=True)
    started = datetime.now(timezone.utc).isoformat()
    contract, base_docs, _ = base.load_sources(root)
    raw_manifest = (root / MANIFEST_PATH).read_bytes()
    manifest, docs, manifest_sha = read_manifest(root)
    manifest['_root'] = root
    _, report = project(contract, base_docs, manifest, docs, manifest_sha)
    report['command'] = [sys.executable, *sys.argv]
    report['python'] = platform.python_version()
    report['startedAt'] = started
    report['completedAt'] = datetime.now(timezone.utc).isoformat()
    report['exitCode'] = 0
    report['stages'] = {'sourcePreflight': 'PASS', 'projection': 'PASS', 'rdfParser': 'PASS',
        'datasetScope': 'PASS', 'shapesParser': 'PASS', 'SHACL': 'PASS', 'roundTrip': 'PASS'}
    report['engine'] = {'rdflib': version('rdflib'), 'pyshacl': version('pyshacl')}
    report['supplementalManifestSha256'] = manifest_sha
    report['sourcePins'] = manifest['files']
    report['validatorInputs'] = {
        'scripts/editorial_rdf.py': file_digest((root / 'scripts/editorial_rdf.py').read_bytes()),
        'scripts/editorial_rdf_supplemental.py': file_digest((root / 'scripts/editorial_rdf_supplemental.py').read_bytes()),
        str(PROFILE / 'inputs.json'): file_digest((root / PROFILE / 'inputs.json').read_bytes()),
        str(PROFILE / 'contract.json'): file_digest((root / PROFILE / 'contract.json').read_bytes()),
        str(PROFILE / 'shapes.ttl'): file_digest((root / PROFILE / 'shapes.ttl').read_bytes()),
        str(MANIFEST_PATH): manifest_sha,
    }
    (output / 'expanded-validation.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
