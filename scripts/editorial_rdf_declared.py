"""Non-authoritative JOIN declaration metadata, isolated from editorial assertions.

Bindings are compiled from pinned source bytes, never from candidate RDF claims.
No inference, URL fetching, database access, approvals or learner Evidence writes.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
from importlib.metadata import version
import json
from pathlib import Path
import platform
import sys

from rdflib import Dataset, Graph, Literal, Namespace, RDF, URIRef
from rdflib.collection import Collection
from rdflib.compare import isomorphic
from pyshacl import validate

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import editorial_rdf as base

D = Namespace('urn:securitylearning:declared-reference-rdf:v1:')
SH = base.SH
PROFILE = Path('ontology/editorial-rdf-v1')
SOURCE_HEAD = '7d5f522302b7dd0f3a9e172cd0cc76d70c11f373'
BASE_HEAD = '0db097493472401737e1dbc0294d31f69611dd7e'
GRAPH = D['graph:' + BASE_HEAD]
PROJECTION = 'content/reused/handbook-v47/sql-join/reference-projection.json'
VALUES = 'content/reused/handbook-v47/sql-join/source-values.json'
PINS = {
    PROJECTION: '3f2b28e04c2353935df797376244dd094451fce67eb13b8251ec601fe19a3252',
    VALUES: '523445e15ba7c8a22bb585821c3b6f2582e82ab7d92227df0b234e3b51214d78',
}
KINDS = {
    'DECLARED_OBJECTIVE_REFERENCE': ('objectiveIds', 'objective'),
    'DECLARED_CONCEPT_REFERENCE': ('conceptIds', 'concept'),
    'DECLARED_QUERY_REFERENCE': ('queryReferences', 'query'),
}


def load_sources(root=ROOT):
    docs = {}
    for path, sha in PINS.items():
        raw = base.local(root, path).read_bytes()
        base.require(base.digest(raw) == sha, 'DECLARED_SOURCE_CHANGED:' + path)
        docs[path] = base.strict(raw)
    return docs


def inspect_sources(docs):
    """Resolve original occurrence identity, including query code -> preserved ID.

    JSON Pointer here describes the original document, whereas snapshotPointer
    resolves against source-values.json. Neither pointer is a semantic relation.
    """
    projection, values = docs[PROJECTION], docs[VALUES]
    base.require(projection['canonicalWrites'] == 0 and projection['learnerEvidenceWrites'] == 0
                 and projection['expertApproval'] == 'HOLD'
                 and projection['rightsStatus'] == 'UNKNOWN'
                 and projection['publicationDecision'] == 'HOLD'
                 and projection['publishable'] is False
                 and projection['officialMappings'] == []
                 and projection['reviewer'] is None and projection['decision'] is None,
                 'DECLARED_POLICY_ESCALATION')
    records = values['records']
    base.require(len({r['pointer'] for r in records}) == len(records), 'DUPLICATE_RECORD_POINTER')
    lab_index = next(i for i, r in enumerate(records) if r['pointer'] == '/sqlJoinLab')
    lab = records[lab_index]['value']
    snapshot_base = '/records/' + str(lab_index) + '/value'
    endpoints = {}

    def endpoint(value, kind, original, snapshot):
        eid = value['id']
        base.require(eid not in endpoints, 'DUPLICATE_ENDPOINT_ID:' + eid)
        endpoints[eid] = {'kind': kind, 'originalPointer': original,
                          'snapshotPointer': snapshot, 'value': value}

    endpoint(lab, 'reading', '/sqlJoinLab', snapshot_base)
    endpoint(lab['worksheet'], 'worksheet', '/sqlJoinLab/worksheet', snapshot_base + '/worksheet')
    for field, kind in [('queryCases', 'query'), ('questions', 'question')]:
        for i, value in enumerate(lab[field]):
            suffix = '/' + field + '/' + str(i)
            endpoint(value, kind, '/sqlJoinLab' + suffix, snapshot_base + suffix)
    for i, record in enumerate(records):
        if i == lab_index:
            continue
        value = record['value']
        kind = 'objective' if record['pointer'].startswith('/entities/') else 'concept'
        endpoint(value, kind, record['pointer'], '/records/' + str(i) + '/value')
    preserved = projection['preservedEditorialIds']
    base.require(len(preserved) == len(set(preserved)) == 22 and set(preserved) == set(endpoints),
                 'DECLARED_ENDPOINT_SET')
    base.require(projection['sourceReadingId'] == lab['id'], 'DECLARED_READING_ID')
    codes = {q['code']: q['id'] for q in lab['queryCases']}
    base.require(len(codes) == len(lab['queryCases']), 'DUPLICATE_QUERY_CODE')
    expected = set()
    for qi, question in enumerate(lab['questions']):
        for kind, (field, _) in KINDS.items():
            for ri, original_target in enumerate(question[field]):
                target = codes[original_target] if field == 'queryReferences' else original_target
                ptr = f'/sqlJoinLab/questions/{qi}/{field}/{ri}'
                expected.add((question['id'], kind, target, ptr))
    refs, occurrences, triples = [], set(), set()
    for i, ref in enumerate(projection['projectedReferences']):
        kind = ref['predicate']
        base.require(kind in KINDS, 'DECLARED_KIND')
        base.require(ref['projectionState'] == 'PROPOSED' and ref['semanticApproval'] is False
                     and ref['canonicalRelationId'] is None, 'DECLARED_APPROVAL_ESCALATION')
        key = (ref['source'], kind, ref['target'], ref['sourcePointer'])
        triple = key[:3]
        base.require(key not in occurrences and triple not in triples, 'DUPLICATE_DECLARED_REFERENCE')
        occurrences.add(key)
        triples.add(triple)
        base.require(key in expected, 'DECLARED_DIRECTION_POINTER_OR_TARGET')
        base.require(ref['source'] in endpoints and ref['target'] in endpoints,
                     'DECLARED_MISSING_ENDPOINT')
        base.require(endpoints[ref['source']]['kind'] == 'question'
                     and endpoints[ref['target']]['kind'] == KINDS[kind][1], 'DECLARED_DIRECTION')
        snap = snapshot_base + ref['sourcePointer'][len('/sqlJoinLab'):]
        original_value = base.pointer(values, snap)
        refs.append({'rowPointer': '/projectedReferences/' + str(i), 'row': ref,
                     'snapshotPointer': snap, 'originalValue': original_value})
    base.require(occurrences == expected and len(refs) == 33, 'DECLARED_REFERENCE_COVERAGE')
    return endpoints, refs


def record_id(ptr):
    # Export occurrence identifier, never an editorial/canonical relation ID.
    return D['reference:' + base.digest((PROJECTION + '#' + ptr).encode())]


def expected_metadata(docs):
    endpoints, refs = inspect_sources(docs)
    rows = {}
    for eid, endpoint in endpoints.items():
        node = URIRef(eid)
        rows[node] = {
            RDF.type: D.EndpointDescription, D.id: Literal(eid), D.kind: Literal(endpoint['kind']),
            D.sourcePath: Literal(VALUES), D.originalPointer: Literal(endpoint['originalPointer']),
            D.snapshotPointer: Literal(endpoint['snapshotPointer']),
            D.sourceValueSha256: Literal(base.digest(base.canonical(endpoint['value']).encode())),
            D.sourceFileSha256: Literal(PINS[VALUES]), D.sourceHead: Literal(SOURCE_HEAD),
        }
    audit = []
    for ref in refs:
        row, ptr = ref['row'], ref['rowPointer']
        node = record_id(ptr)
        rows[node] = {
            RDF.type: D.DeclaredReference, D.source: URIRef(row['source']),
            D.target: URIRef(row['target']), D.declarationType: Literal(row['predicate']),
            D.sourcePath: Literal(PROJECTION), D.rowPointer: Literal(ptr),
            D.originalPointer: Literal(row['sourcePointer']),
            D.sourceValueSha256: Literal(base.digest(base.canonical(row).encode())),
            D.sourceFileSha256: Literal(PINS[PROJECTION]), D.sourceHead: Literal(SOURCE_HEAD),
            D.snapshotPath: Literal(VALUES), D.snapshotPointer: Literal(ref['snapshotPointer']),
            D.snapshotFileSha256: Literal(PINS[VALUES]), D.originalValue: Literal(ref['originalValue']),
            D.projectionState: Literal(row['projectionState']), D.semanticApproval: Literal(False),
            # RDF has no JSON null: explicit marker, with canonical relation property forbidden.
            D.canonicalRelationIdIsNull: Literal(True), D.authority: Literal('NON_AUTHORITATIVE'),
        }
        audit.append({'rdfResource': str(node), **row, 'rowPointer': ptr,
                      'snapshotPointer': ref['snapshotPointer'], 'originalValue': ref['originalValue']})
    rows[D.projection] = {
        RDF.type: D.Projection, D.baseHead: Literal(BASE_HEAD), D.sourceHead: Literal(SOURCE_HEAD),
        D.authority: Literal('NON_AUTHORITATIVE'), D.canonicalApproval: Literal('HOLD'),
        D.expertApproval: Literal('HOLD'),
        D.semanticEquivalenceApproved: Literal(False), D.officialMappingApproval: Literal('HOLD'),
        D.rightsApproval: Literal('HOLD'), D.rightsStatus: Literal('UNKNOWN'),
        D.publicationDecision: Literal('HOLD'), D.publishable: Literal(False),
        D.canonicalWrites: Literal(0), D.learnerEvidenceWrites: Literal(0),
    }
    return rows, audit


def project(rows):
    dataset = Dataset()
    graph = dataset.graph(GRAPH)
    for node, properties in rows.items():
        for predicate, value in properties.items():
            graph.add((node, predicate, value))
    return dataset


def compile_shapes(rows, root=ROOT):
    """Closed per-resource bindings from trusted sources + reusable type shapes.

    Each expected targetNode remains targeted even if its rdf:type or entire
    description is removed. Global subject membership rejects injected records.
    Candidate RDF cannot modify the independent expected values.
    """
    from rdflib import BNode
    shapes = Graph().parse(root / PROFILE / 'declared-shapes.ttl', format='turtle')
    shapes.bind('d', D)
    shapes.bind('sh', SH)
    universe = D.SourceBoundSubjects
    shapes.add((universe, RDF.type, SH.NodeShape))
    for predicate in {p for props in rows.values() for p in props}:
        shapes.add((universe, SH.targetSubjectsOf, predicate))
    members = BNode()
    Collection(shapes, members, sorted(rows, key=str))
    shapes.add((universe, SH['in'], members))
    # Also reject a rogue subject that uses only unknown predicates/classes.
    guard = BNode()
    guard_shape = D.AllSubjectsGuard
    shapes.add((guard_shape, RDF.type, SH.NodeShape))
    shapes.add((guard_shape, SH.targetNode, D.projection))
    shapes.add((guard_shape, SH.sparql, guard))
    shapes.add((guard, SH.message, Literal('UNEXPECTED_METADATA_SUBJECT')))
    allowed = ', '.join(node.n3() for node in sorted(rows, key=str))
    shapes.add((guard, SH.select, Literal(
        'SELECT $this WHERE { ?subject ?predicate ?object . '
        'FILTER (?subject NOT IN (' + allowed + ')) }')))
    for node, properties in sorted(rows.items(), key=lambda row: str(row[0])):
        shape = D['binding:' + base.digest(str(node).encode())]
        shapes.add((shape, RDF.type, SH.NodeShape))
        shapes.add((shape, SH.targetNode, node))
        shapes.add((shape, SH.closed, Literal(True)))
        for predicate, expected in sorted(properties.items(), key=lambda row: str(row[0])):
            prop = BNode()
            shapes.add((shape, SH.property, prop))
            shapes.add((prop, SH.path, predicate))
            shapes.add((prop, SH.minCount, Literal(1)))
            shapes.add((prop, SH.maxCount, Literal(1)))
            shapes.add((prop, SH.hasValue, expected))
    return shapes


def check_dataset(dataset, shapes):
    base.check_scope(dataset, {'namedGraph': str(GRAPH)})
    return validate(dataset.graph(GRAPH), shacl_graph=shapes, inference='none',
                    advanced=False, meta_shacl=True, do_owl_imports=False, js=False,
                    allow_warnings=False, allow_infos=False)


def run(root, output):
    root, output = root.resolve(), output.resolve()
    base.require(not output.is_relative_to(root) and not output.exists(), 'OUTPUT_MUST_BE_NEW_AND_OUTSIDE_REPOSITORY')
    output.mkdir(parents=True)
    started = datetime.now(timezone.utc).isoformat()
    docs = load_sources(root)
    rows, audit = expected_metadata(docs)
    dataset, shapes = project(rows), compile_shapes(rows, root)
    raw = base.nquads(dataset)
    reparsed = Dataset()
    reparsed.parse(data=raw.decode(), format='nquads')
    base.require(isomorphic(dataset.graph(GRAPH), reparsed.graph(GRAPH)), 'DECLARED_ROUNDTRIP')
    conforms, shacl_report, report_text = check_dataset(reparsed, shapes)
    # Exercise the serialized shape bindings as a separate parser boundary.
    shapes_raw = shapes.serialize(format='turtle')
    parsed_shapes = Graph().parse(data=shapes_raw, format='turtle')
    base.require(check_dataset(reparsed, parsed_shapes)[0], 'DECLARED_SERIALIZED_SHAPES_FAIL')
    (output / 'declared.nq').write_bytes(raw)
    (output / 'bound-shapes.ttl').write_text(shapes_raw, encoding='utf-8')
    shacl_report.serialize(destination=output / 'shacl-report.ttl', format='turtle')
    (output / 'shacl-report.txt').write_text(report_text, encoding='utf-8')
    (output / 'reference-audit.json').write_text(json.dumps(audit, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    report = {
        'status': 'PASS_SCOPED' if conforms else 'FAIL', 'basePR139Head': BASE_HEAD,
        'sourceHead': SOURCE_HEAD, 'namedGraph': str(GRAPH), 'sourcePins': PINS,
        'startedAt': started, 'completedAt': datetime.now(timezone.utc).isoformat(),
        'command': [sys.executable, *sys.argv], 'python': platform.python_version(),
        'engine': {key: version(key) for key in ['rdflib', 'pyshacl']},
        'shaclOptions': {'inference': 'none', 'advanced': False, 'meta_shacl': True,
                         'do_owl_imports': False, 'js': False,
                         'allow_warnings': False, 'allow_infos': False},
        'counts': {'endpointDescriptions': 22, 'declaredReferences': len(audit),
                   'declarationTypes': dict(Counter(row['predicate'] for row in audit)),
                   'triples': len(dataset.graph(GRAPH)), 'editorialAssertionsAdded': 0},
        'rdfNQuadsSha256': base.digest(raw), 'shaclConforms': bool(conforms),
        'validatorInputs': {path: base.digest((root / path).read_bytes()) for path in
                            ['scripts/editorial_rdf.py', 'scripts/editorial_rdf_declared.py',
                             str(PROFILE / 'declared-shapes.ttl')]},
        'stages': {'pinnedSourceBytes': 'PASS', 'originalPointerAndQueryCodeResolution': 'PASS',
                   'RDFParser': 'PASS', 'SHACL': 'PASS' if conforms else 'FAIL',
                   'serializedShapesReplay': 'PASS', 'NQuadsRoundTrip': 'PASS'},
        'canonicalApproval': 'HOLD', 'expertApproval': 'HOLD', 'semanticEquivalenceApproved': False,
        'officialMappingApproval': 'HOLD', 'rightsApproval': 'HOLD', 'rightsStatus': 'UNKNOWN',
        'publicationDecision': 'HOLD', 'publishable': False,
        'canonicalWrites': 0, 'learnerEvidenceWrites': 0,
        'NOT_RUN': ['remote CI', 'production/DB/browser', 'expert approval', 'rights verification'],
        'exitCode': 0 if conforms else 1,
    }
    (output / 'validation.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        report = run(ROOT, args.output)
    except Exception as exc:
        # Validation failure is never reported as scoped PASS or approval.
        failure = {'status': 'FAIL', 'error': str(exc), 'exitCode': 1,
                   'publicationDecision': 'HOLD', 'canonicalWrites': 0, 'learnerEvidenceWrites': 0}
        print(json.dumps(failure, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report['exitCode']


if __name__ == '__main__':
    raise SystemExit(main())
