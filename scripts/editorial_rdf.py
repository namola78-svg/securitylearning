"""Isolated, metadata-only editorial RDF/SHACL profile. No JSON Schema imports.

Exit 0: scoped validation conforms; 1: input/RDF/SHACL failure; 2: CLI usage.
Never reads a database, fetches a URL, approves content or writes learner evidence.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import platform
import sys

from rdflib import Dataset, Graph, Literal, Namespace, RDF, SKOS, URIRef
from rdflib.compare import isomorphic
from pyshacl import validate

ROOT = Path(__file__).resolve().parents[1]
PROFILE = Path('ontology/editorial-rdf-v1')
MANIFEST_SHA256 = '5b188042468a79b070f8bf5c5713dc8564db3c514bc9f0306fc349cd7cf43334'
E = Namespace('urn:securitylearning:editorial-rdf:v1:')
SH = Namespace('http://www.w3.org/ns/shacl#')


def require(ok, code):
    if not ok:
        raise ValueError(code)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def strict(raw):
    def pairs(rows):
        out = {}
        for key, value in rows:
            require(key not in out, 'DUPLICATE_JSON_KEY:' + key)
            out[key] = value
        return out
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda s: (_ for _ in ()).throw(ValueError('NON_FINITE_JSON:' + s)))


def local(root, path):
    candidate = (root / path).resolve()
    require(candidate.is_relative_to(root.resolve()), 'OUTSIDE_REPOSITORY')
    return candidate


def pointer(value, path):
    require(path.startswith('/'), 'INVALID_POINTER')
    for key in path[1:].split('/'):
        key = key.replace('~1', '/').replace('~0', '~')
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value


def load_sources(root=ROOT):
    raw = local(root, PROFILE / 'inputs.json').read_bytes()
    require(digest(raw) == MANIFEST_SHA256, 'SOURCE_MANIFEST_CHANGED')
    manifest = strict(raw)
    documents = {}
    for row in manifest['files']:
        path = local(root, row['path'])
        raw = path.read_bytes()
        blob = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        require(digest(raw) == row['sha256'] and blob == row['gitBlobSha'],
                'PINNED_SOURCE_CHANGED:' + row['path'])
        mode = '100755' if path.stat().st_mode & 0o111 else '100644'
        require(mode == row['mode'], 'PINNED_MODE_CHANGED:' + row['path'])
        if path.suffix == '.json':
            documents[row['path']] = strict(raw)
    contract = strict(local(root, PROFILE / 'contract.json').read_bytes())
    require(contract['sourceHead'] == manifest['sourceHead'], 'SOURCE_HEAD_MISMATCH')
    return contract, documents, manifest


def held(value):
    """Claims in source JSON are constraints, never evidence of authorization."""
    forbidden = {'canonicalId', 'canonicalRelationId', 'reviewer', 'decision', 'canonicalPredicate'}
    if isinstance(value, dict):
        for key, item in value.items():
            if key in forbidden:
                require(item is None, 'SOURCE_APPROVAL_ESCALATION:' + key)
            if key in {'publishable', 'officialMapping', 'semanticEquivalenceApproved'}:
                require(item is False, 'SOURCE_APPROVAL_ESCALATION:' + key)
            if key in {'canonicalApproval', 'expertApproval', 'officialMappingApproval', 'publicationDecision'}:
                require(item == 'HOLD', 'SOURCE_APPROVAL_ESCALATION:' + key)
            if key == 'rightsStatus':
                require(item == 'UNKNOWN', 'SOURCE_APPROVAL_ESCALATION:' + key)
            if key == 'officialMappings':
                require(item == [], 'SOURCE_APPROVAL_ESCALATION:' + key)
            if key in {'canonicalWrites', 'learnerEvidenceWrites'}:
                require(type(item) is int and item == 0, 'SOURCE_APPROVAL_ESCALATION:' + key)
            held(item)
    elif isinstance(value, list):
        for item in value:
            held(item)


def add_provenance(graph, node, path, ptr, value):
    graph.add((node, E.sourcePath, Literal(path)))
    graph.add((node, E.sourcePointer, Literal(ptr)))
    graph.add((node, E.sourceValueSha256, Literal(digest(canonical(value).encode()))))


def add_entity(graph, contract, entity, path, ptr, original, reference_only=False):
    node, kind = URIRef(entity['id']), entity['kind']
    require(kind in contract['classes'], 'UNKNOWN_NODE_KIND')
    # Legacy seven-track/seven-domain IDs are shared across kinds. Preserve them;
    # the explicit source kind, rather than an invented replacement ID, sets type.
    require(entity['id'].startswith('editorial:'), 'ID_NAMESPACE_MISMATCH')
    graph.add((node, RDF.type, E.Entity))
    graph.add((node, RDF.type, E[contract['classes'][kind]]))
    graph.add((node, E.id, Literal(entity['id'])))
    graph.add((node, E.kind, Literal(kind)))
    graph.add((node, E.referenceOnly, Literal(reference_only)))
    graph.add((node, SKOS.prefLabel, Literal(entity['labelKo'], lang='ko')))
    if kind == 'concept':
        graph.add((node, RDF.type, SKOS.Concept))
        graph.add((node, SKOS.inScheme, E.scheme))
    for key, val in [('reviewState', 'PROPOSED'), ('rightsStatus', 'UNKNOWN'),
                     ('publicationDecision', 'HOLD'), ('publishable', False)]:
        graph.add((node, E[key], Literal(val)))
    add_provenance(graph, node, path, ptr, original)


def add_assertion(graph, edge, path, ptr):
    # Source has no relation ID. This is an export record ID derived from location,
    # never a newly minted concept ID or a canonical relation ID.
    assertion = E['assertion:' + digest((path + '#' + ptr).encode())]
    subject, predicate, obj = URIRef(edge['source']), E[edge['predicate']], URIRef(edge['target'])
    graph.add((subject, predicate, obj))
    for p, o in [(RDF.type, E.Assertion), (RDF.type, RDF.Statement),
                 (RDF.subject, subject), (RDF.predicate, predicate), (RDF.object, obj),
                 (E.reviewState, Literal('PROPOSED')), (E.officialMapping, Literal(False))]:
        graph.add((assertion, p, o))
    add_provenance(graph, assertion, path, ptr, edge)


def project(contract, documents):
    """Pure mapping; preflight rejects duplicate occurrences before RDF set collapse.

    Endpoint type/direction are deliberately left to independently executable SHACL.
    Pins are enforced by load_sources for normal invocation; tests mutate copies.
    """
    nav = documents[contract['navigationPath']]
    held(nav)
    require([p['path'] for p in nav['preservedNavigation']['packages']] + [nav['schedulingPath']]
            == contract['packagePaths'], 'PACKAGE_SCOPE_DRIFT')
    dataset = Dataset()
    graph = dataset.graph(URIRef(contract['namedGraph']))
    graph.add((E.scheme, RDF.type, SKOS.ConceptScheme))
    graph.add((E.projection, RDF.type, E.Projection))
    for key, val in [('sourceHead', contract['sourceHead']), ('scope', contract['scope']),
                     ('canonicalApproval', 'HOLD'), ('expertApproval', 'HOLD'),
                     ('officialMappingApproval', 'HOLD'), ('publicationDecision', 'HOLD'),
                     ('semanticEquivalenceApproved', False), ('publishable', False),
                     ('canonicalWrites', 0), ('learnerEvidenceWrites', 0),
                     ('inputManifestSha256', MANIFEST_SHA256)]:
        graph.add((E.projection, E[key], Literal(val)))
    # Preserve as opaque metadata; not a semantic edge or a prerequisite assertion.
    graph.add((E.projection, E.readingOrderJson, Literal(canonical(nav['osReadingSequence']))))
    nodes, edges, internal_count = {}, set(), 0
    for path in contract['packagePaths']:
        package = documents[path]
        held(package)
        for i, entity in enumerate(package['entities']):
            require(entity['id'] not in nodes, 'DUPLICATE_SOURCE_ID:' + entity['id'])
            require(entity['reviewState'] == 'PROPOSED', 'SOURCE_REVIEW_STATE')
            nodes[entity['id']] = entity['kind']
            add_entity(graph, contract, entity, path, '/entities/' + str(i), entity)
        for i, edge in enumerate(package['relations']):
            require(edge['state'] == 'PROPOSED', 'SOURCE_RELATION_STATE')
            triple = (edge['source'], edge['predicate'], edge['target'])
            require(triple not in edges, 'DUPLICATE_SOURCE_RELATION')
            edges.add(triple)
            add_assertion(graph, edge, path, '/relations/' + str(i))
            internal_count += 1
    require(len(nodes) == contract['primaryEntities'], 'PRIMARY_COUNT_DRIFT')
    primary_ids = set(nodes)
    require(internal_count == contract['internalRelations'], 'RELATION_COUNT_DRIFT')
    # Resolve real source snapshots before minting reference-only descriptions.
    refs = nav['contextCandidateRefs']
    require(len(refs) == contract['contextReferences'], 'CONTEXT_COUNT_DRIFT')
    for ref in refs:
        edge = pointer(documents[ref['sourcePath']], ref['sourcePointer'])
        require(edge == ref['original'], 'CONTEXT_SOURCE_DRIFT')
        require(edge['state'] == 'PROPOSED' and edge['predicate'] == 'relatedEditorialContext',
                'CONTEXT_SEMANTIC_PROMOTION')
        original = pointer(documents[ref['targetSourcePath']], ref['targetSourcePointer'])
        require(original == ref['targetOriginal'] and original[ref['targetIdField']] == edge['target']
                and digest(canonical(original).encode()) == ref['targetValueSha256']
                == edge['targetValueSha256'], 'CONTEXT_TARGET_DRIFT')
        if edge['target'] in nodes:
            require(nodes[edge['target']] == ref['targetKind'], 'CONTEXT_TYPE_DRIFT')
        else:
            label = original.get('titleKo') or original.get('text') or original.get('prefLabel', {}).get('value')
            require(isinstance(label, str) and label, 'CONTEXT_LABEL_MISSING')
            add_entity(graph, contract, {'id': edge['target'], 'kind': ref['targetKind'], 'labelKo': label},
                       ref['targetSourcePath'], ref['targetSourcePointer'], original, True)
            nodes[edge['target']] = ref['targetKind']
        triple = (edge['source'], edge['predicate'], edge['target'])
        require(triple not in edges, 'DUPLICATE_SOURCE_RELATION')
        edges.add(triple)
        add_assertion(graph, edge, ref['sourcePath'], ref['sourcePointer'])
    return dataset, {'primaryEntities': len(primary_ids), 'referenceOnlyEntities': len(nodes)-len(primary_ids),
                     'internalRelations': internal_count, 'contextReferences': len(refs),
                     'assertions': len(edges), 'triples': len(graph)}


def nquads(dataset):
    """No blank nodes in export: sorting full N-Quads gives byte determinism."""
    return ('\n'.join(sorted(line for line in dataset.serialize(format='nquads').splitlines() if line.strip())) + '\n').encode()


def check_scope(dataset, contract):
    expected = URIRef(contract['namedGraph'])
    require(len(dataset.default_context) == 0, 'DEFAULT_GRAPH_NOT_EMPTY')
    require({g.identifier for g in dataset.contexts() if len(g)} == {expected}, 'UNEXPECTED_NAMED_GRAPH')


def check_dataset(dataset, contract, shapes):
    check_scope(dataset, contract)
    expected = URIRef(contract['namedGraph'])
    conforms, report, report_text = validate(dataset.graph(expected), shacl_graph=shapes,
        inference='none', advanced=False, meta_shacl=True, do_owl_imports=False,
        js=False, allow_warnings=False, allow_infos=False)
    require(isinstance(report, Graph), 'SHACL_ENGINE_FAILURE')
    violations = []
    for node in report.subjects(RDF.type, SH.ValidationResult):
        violations.append({key: str(report.value(node, SH[term]) or '') for key, term in
                           [('focusNode', 'focusNode'), ('sourceShape', 'sourceShape'),
                            ('path', 'resultPath'), ('value', 'value'), ('message', 'resultMessage'),
                            ('component', 'sourceConstraintComponent')]})
    return bool(conforms), report, report_text, sorted(violations, key=canonical)


def run(root, output, data=None):
    root, output = root.resolve(), output.resolve()
    # Outputs cannot overwrite repository sources or a previous run's evidence.
    require(not output.is_relative_to(root), 'OUTPUT_MUST_BE_OUTSIDE_REPOSITORY')
    output.mkdir(parents=True, exist_ok=False)
    stages = {key: 'NOT_RUN' for key in ['sourcePreflight', 'projection', 'rdfParser',
                                       'datasetScope', 'shapesParser', 'SHACL']}
    result = {'status': 'FAIL', 'stages': stages, 'startedAt': datetime.now(timezone.utc).isoformat(),
              'command': [sys.executable, *sys.argv], 'python': platform.python_version(),
              'versions': {p: version(p) for p in ['rdflib', 'pyshacl', 'owlrl', 'pyparsing', 'packaging', 'prettytable', 'html5rdf', 'wcwidth']},
              'canonicalApproval': 'HOLD', 'expertApproval': 'HOLD', 'officialMappingApproval': 'HOLD',
              'rightsApproval': 'HOLD', 'publicationDecision': 'HOLD', 'semanticEquivalenceApproved': False,
              'publishable': False, 'canonicalWrites': 0, 'learnerEvidenceWrites': 0,
              'JSONSchemaEngine': 'NOT_RUN_IN_THIS_COMMAND',
              'shaclOptions': {'inference': 'none', 'meta_shacl': True, 'do_owl_imports': False,
                               'advanced': False, 'js': False, 'allow_warnings': False, 'allow_infos': False},
              'NOT_RUN': ['production projection/DB', 'expert semantic approval', 'rights verification',
                          'official mappings', 'browser/product/HTTP', 'full-repository tests',
                          'full SELECT/process/JOIN and other module graphs', 'remote CI']}
    stage = 'sourcePreflight'
    try:
        contract, documents, manifest = load_sources(root)
        result['sourceInputs'] = manifest
        result['validatorInputs'] = [{ 'path': str(p), 'sha256': digest(local(root, p).read_bytes())}
                                    for p in [Path('scripts/editorial_rdf.py'), PROFILE/'inputs.json',
                                              PROFILE/'contract.json', PROFILE/'shapes.ttl', PROFILE/'requirements.lock']]
        stages[stage] = 'PASS'
        if data is None:
            stage = 'projection'
            dataset, result['counts'] = project(contract, documents)
            raw = nquads(dataset)
            require(nquads(project(contract, documents)[0]) == raw, 'NONDETERMINISTIC_EXPORT')
            stages[stage] = 'PASS'
        else:
            result['suppliedDataset'] = str(data)
            raw = data.read_bytes()
        (output/'projection.nq').write_bytes(raw)
        result['rdfInputSha256'] = digest(raw)
        stage = 'rdfParser'
        parsed = Dataset()
        parsed.parse(data=raw, format='nquads')
        if data is None:
            require(isomorphic(dataset.graph(URIRef(contract['namedGraph'])), parsed.graph(URIRef(contract['namedGraph']))), 'RDF_ROUNDTRIP_DRIFT')
        stages[stage] = 'PASS'
        stage = 'datasetScope'
        check_scope(parsed, contract)
        stages[stage] = 'PASS'
        stage = 'shapesParser'
        shapes = Graph().parse(data=local(root, PROFILE/'shapes.ttl').read_bytes(), format='turtle')
        result['shapesTriples'] = len(shapes)
        stages[stage] = 'PASS'
        stage = 'SHACL'
        conforms, report, txt, violations = check_dataset(parsed, contract, shapes)
        report.serialize(destination=str(output/'shacl-report.ttl'), format='turtle')
        (output/'shacl-report.txt').write_text(txt, encoding='utf-8')
        result['violations'] = violations
        stages[stage] = 'PASS' if conforms else 'FAIL'
        result['status'] = 'PASS_SCOPED' if conforms else 'FAIL'
    except Exception as exc:
        stages[stage] = 'FAIL'
        result['error'] = type(exc).__name__ + ': ' + str(exc)
    result['exitCode'] = 0 if result['status'] == 'PASS_SCOPED' else 1
    result['completedAt'] = datetime.now(timezone.utc).isoformat()
    (output/'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--output', type=Path, required=True, help='New directory outside the repository')
    parser.add_argument('--data', type=Path, help='Optional local N-Quads to validate without exporting JSON')
    args = parser.parse_args()
    try:
        result = run(args.root, args.output, args.data)
    except Exception as exc:
        print(json.dumps({'status': 'FAIL', 'error': str(exc), 'exitCode': 1}))
        raise SystemExit(1)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(result['exitCode'])
