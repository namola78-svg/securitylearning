"""Verify safe co-query of the #139 editorial and #140 declaration graphs.

This candidate keeps the two inputs in distinct named graphs and uses explicit
SPARQL GRAPH clauses. Declaration metadata is never projected as an editorial
predicate, canonical relation, owl:sameAs assertion, or learner evidence.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from importlib.metadata import version
import json
from pathlib import Path
import platform
import sys

from rdflib import Dataset, Graph, Literal, Namespace, RDF, URIRef
from rdflib.compare import isomorphic

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import editorial_rdf as base
import editorial_rdf_supplemental as supplemental
import editorial_rdf_declared as declared

E = base.E
D = declared.D
OWL = Namespace('http://www.w3.org/2002/07/owl#')
RDF_NS = Namespace('http://www.w3.org/1999/02/22-rdf-syntax-ns#')
EDITORIAL_GRAPH = supplemental.EXT_GRAPH
DECLARED_GRAPH = declared.GRAPH

DECLARATION_QUERY = f'''PREFIX d: <{D}>
SELECT ?reference ?source ?target ?declarationType ?sourcePath ?rowPointer
       ?originalPointer ?snapshotPath ?snapshotPointer ?originalValue
       ?sourceHead ?sourceFileSha256 ?sourceValueSha256 ?snapshotFileSha256
       ?projectionState ?semanticApproval ?authority ?canonicalRelationIdIsNull
WHERE {{
  GRAPH <{DECLARED_GRAPH}> {{
    ?reference a d:DeclaredReference ;
      d:source ?source ; d:target ?target ; d:declarationType ?declarationType ;
      d:sourcePath ?sourcePath ; d:rowPointer ?rowPointer ;
      d:originalPointer ?originalPointer ; d:snapshotPath ?snapshotPath ;
      d:snapshotPointer ?snapshotPointer ; d:originalValue ?originalValue ;
      d:sourceHead ?sourceHead ; d:sourceFileSha256 ?sourceFileSha256 ;
      d:sourceValueSha256 ?sourceValueSha256 ;
      d:snapshotFileSha256 ?snapshotFileSha256 ;
      d:projectionState ?projectionState ; d:semanticApproval ?semanticApproval ;
      d:authority ?authority ; d:canonicalRelationIdIsNull ?canonicalRelationIdIsNull .
  }}
}}
ORDER BY ?rowPointer'''

EDITORIAL_ASSERTION_QUERY = f'''PREFIX e: <{E}>
SELECT (COUNT(?assertion) AS ?total)
WHERE {{ GRAPH <{EDITORIAL_GRAPH}> {{ ?assertion a e:Assertion }} }}'''

DECLARATION_COUNT_QUERY = f'''PREFIX d: <{D}>
SELECT (COUNT(?reference) AS ?total)
WHERE {{ GRAPH <{DECLARED_GRAPH}> {{ ?reference a d:DeclaredReference }} }}'''

WRONG_GRAPH_QUERY = f'''PREFIX d: <{D}>
SELECT ?reference WHERE {{ GRAPH <{EDITORIAL_GRAPH}> {{ ?reference a d:DeclaredReference }} }}'''


def _term_text(value):
    return str(value)


def _query_declarations(dataset):
    rows = []
    for row in dataset.query(DECLARATION_QUERY):
        rows.append({name: _term_text(getattr(row, name)) for name in (
            'reference', 'source', 'target', 'declarationType', 'sourcePath',
            'rowPointer', 'originalPointer', 'snapshotPath', 'snapshotPointer',
            'originalValue', 'sourceHead', 'sourceFileSha256', 'sourceValueSha256',
            'snapshotFileSha256', 'projectionState', 'authority')
        } | {
            'semanticApproval': bool(row.semanticApproval.toPython()),
            'canonicalRelationIdIsNull': bool(row.canonicalRelationIdIsNull.toPython()),
        })
    return rows


def _expected_query_rows(audit):
    expected = []
    for row in audit:
        expected.append({
            'reference': row['rdfResource'], 'source': row['source'], 'target': row['target'],
            'declarationType': row['predicate'], 'sourcePath': declared.PROJECTION,
            'rowPointer': row['rowPointer'], 'originalPointer': row['sourcePointer'],
            'snapshotPath': declared.VALUES, 'snapshotPointer': row['snapshotPointer'],
            'originalValue': str(row['originalValue']), 'sourceHead': declared.SOURCE_HEAD,
            'sourceFileSha256': declared.PINS[declared.PROJECTION],
            'sourceValueSha256': base.digest(base.canonical({key: row[key] for key in
                ('source', 'predicate', 'target', 'sourcePointer', 'projectionState',
                 'semanticApproval', 'canonicalRelationId')}).encode()),
            'snapshotFileSha256': declared.PINS[declared.VALUES],
            'projectionState': row['projectionState'],
            'semanticApproval': row['semanticApproval'],
            'authority': 'NON_AUTHORITATIVE',
            'canonicalRelationIdIsNull': row['canonicalRelationId'] is None,
        })
    return sorted(expected, key=lambda row: row['rowPointer'])


def _graph_names(dataset):
    return {g.identifier for g in dataset.contexts() if len(g)}


def _assert_exact_scope(dataset):
    base.require(len(dataset.default_context) == 0, 'DEFAULT_GRAPH_NOT_EMPTY')
    base.require(_graph_names(dataset) == {EDITORIAL_GRAPH, DECLARED_GRAPH},
                 'COMBINED_NAMED_GRAPH_SCOPE_MISMATCH')
    base.require(EDITORIAL_GRAPH != DECLARED_GRAPH, 'NAMED_GRAPH_COLLISION')


def _combine(editorial_dataset, declaration_dataset):
    editorial = editorial_dataset.graph(EDITORIAL_GRAPH)
    declaration = declaration_dataset.graph(DECLARED_GRAPH)
    combined = Dataset()
    for source_graph, graph_id in ((editorial, EDITORIAL_GRAPH),
                                   (declaration, DECLARED_GRAPH)):
        target_graph = combined.graph(graph_id)
        for triple in source_graph:
            target_graph.add(triple)
    _assert_exact_scope(combined)
    return combined


def check_combined(dataset, expected_editorial, expected_declaration, audit):
    """Fail closed on graph scope, graph content, query result, or boundary drift."""
    _assert_exact_scope(dataset)
    editorial_graph = dataset.graph(EDITORIAL_GRAPH)
    declaration_graph = dataset.graph(DECLARED_GRAPH)
    base.require(isomorphic(editorial_graph, expected_editorial), 'EDITORIAL_GRAPH_CHANGED')
    base.require(isomorphic(declaration_graph, expected_declaration), 'DECLARATION_GRAPH_CHANGED')

    rows = _query_declarations(dataset)
    expected_rows = _expected_query_rows(audit)
    base.require(rows == expected_rows, 'DECLARATION_QUERY_SOURCE_MISMATCH')
    base.require(len(rows) == 33, 'DECLARATION_QUERY_COUNT_MISMATCH')
    type_counts = {kind: sum(row['declarationType'] == kind for row in rows) for kind in
                   ('DECLARED_OBJECTIVE_REFERENCE', 'DECLARED_CONCEPT_REFERENCE',
                    'DECLARED_QUERY_REFERENCE')}
    base.require(type_counts == {'DECLARED_OBJECTIVE_REFERENCE': 6,
                                 'DECLARED_CONCEPT_REFERENCE': 18,
                                 'DECLARED_QUERY_REFERENCE': 9}, 'DECLARATION_TYPE_COUNTS')

    # These queries always name their graph. They prove declaration resources
    # remain queryable as metadata and absent from the editorial graph.
    declaration_count = int(next(iter(dataset.query(DECLARATION_COUNT_QUERY))).total.toPython())
    assertion_count = int(next(iter(dataset.query(EDITORIAL_ASSERTION_QUERY))).total.toPython())
    wrong_graph_hits = list(dataset.query(WRONG_GRAPH_QUERY))
    base.require(declaration_count == 33 and assertion_count > 0, 'GRAPH_SCOPED_QUERY_COUNTS')
    base.require(not wrong_graph_hits, 'DECLARATION_VISIBLE_IN_EDITORIAL_GRAPH')

    editorial_semantic = {E.usesConcept, E.targetsObjective}
    base.require(not any(p in editorial_semantic for _, p, _ in declaration_graph),
                 'EDITORIAL_PREDICATE_IN_DECLARATION_GRAPH')
    base.require(not list(declaration_graph.triples((None, OWL.sameAs, None))),
                 'SAME_AS_INJECTION')
    base.require(not list(declaration_graph.triples((None, RDF_NS.predicate, None))),
                 'RDF_STATEMENT_PREDICATE_INJECTION')
    return {'declarationRows': rows, 'declarationTypeCounts': type_counts,
            'editorialAssertionCount': assertion_count, 'wrongGraphQueryRows': len(wrong_graph_hits)}


def build_expected(root):
    contract, base_docs, _ = base.load_sources(root)
    manifest, supplemental_docs, manifest_sha = supplemental.read_manifest(root)
    manifest['_root'] = root
    editorial_dataset, editorial_report = supplemental.project(
        contract, base_docs, manifest, supplemental_docs, manifest_sha)

    declaration_docs = declared.load_sources(root)
    declaration_rows, audit = declared.expected_metadata(declaration_docs)
    declaration_dataset = declared.project(declaration_rows)
    shapes = declared.compile_shapes(declaration_rows, root)
    conforms, _, _ = declared.check_dataset(declaration_dataset, shapes)
    base.require(conforms, 'DECLARATION_GRAPH_SHACL_FAIL')
    return (editorial_dataset, declaration_dataset, declaration_rows, audit,
            editorial_report, declaration_docs)


def run(root, output):
    root, output = root.resolve(), output.resolve()
    base.require(not output.is_relative_to(root) and not output.exists(),
                 'OUTPUT_MUST_BE_NEW_AND_OUTSIDE_REPOSITORY')
    output.mkdir(parents=True)
    started = datetime.now(timezone.utc).isoformat()

    editorial_ds, declaration_ds, declaration_rows, audit, editorial_report, declaration_docs = build_expected(root)
    expected_editorial = editorial_ds.graph(EDITORIAL_GRAPH)
    expected_declaration = declaration_ds.graph(DECLARED_GRAPH)
    combined = _combine(editorial_ds, declaration_ds)

    # N-Quads round-trip preserves the named-graph boundary. The default graph
    # stays empty and the serialization cannot silently union graph contents.
    serialized = base.nquads(combined)
    reparsed = Dataset()
    reparsed.parse(data=serialized.decode('utf-8'), format='nquads')
    _assert_exact_scope(reparsed)
    base.require(isomorphic(reparsed.graph(EDITORIAL_GRAPH), expected_editorial),
                 'EDITORIAL_GRAPH_ROUNDTRIP')
    base.require(isomorphic(reparsed.graph(DECLARED_GRAPH), expected_declaration),
                 'DECLARATION_GRAPH_ROUNDTRIP')
    query_result = check_combined(reparsed, expected_editorial, expected_declaration, audit)

    declaration_audit = query_result['declarationRows']
    (output / 'combined.nq').write_bytes(serialized)
    (output / 'combined-declaration-query.json').write_text(
        json.dumps(declaration_audit, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    report = {
        'status': 'PASS_SCOPED', 'candidate': 'isolated-combined-rdf-query',
        'recordedAt': datetime.now(timezone.utc).isoformat(),
        'startedAt': started, 'command': [sys.executable, *sys.argv],
        'python': platform.python_version(),
        'engine': {'rdflib': version('rdflib'), 'pyshacl': version('pyshacl')},
        'graphs': {'editorial': str(EDITORIAL_GRAPH), 'declaredReferences': str(DECLARED_GRAPH),
                   'defaultGraphTriples': len(reparsed.default_context),
                   'namedGraphCount': len(_graph_names(reparsed))},
        'inputs': {'editorialSourceHead': supplemental.SOURCE_HEAD,
                   'declarationSourceHead': declared.SOURCE_HEAD,
                   'declarationBaseHead': declared.BASE_HEAD,
                   'editorialGraphTriples': len(expected_editorial),
                   'declarationGraphTriples': len(expected_declaration),
                   'declarationEndpointDescriptions': len(list(expected_declaration.subjects(
                       RDF.type, D.EndpointDescription))),
                   'declarationReferences': len(audit)},
        'query': {'explicitGraphClauses': ['editorial assertion count',
                                           'declaration provenance rows',
                                           'declaration absence from editorial graph'],
                  'rowCount': len(declaration_audit),
                  'typeCounts': query_result['declarationTypeCounts'],
                  'provenanceFieldsCompared': ['source', 'target', 'declarationType',
                      'sourcePath', 'rowPointer', 'originalPointer', 'snapshotPath',
                      'snapshotPointer', 'originalValue', 'sourceHead', 'sourceFileSha256',
                      'sourceValueSha256', 'snapshotFileSha256', 'projectionState',
                      'semanticApproval', 'authority', 'canonicalRelationIdIsNull'],
                  'originalJsonComparison': 'PASS'},
        'preservedPriorEvidence': {
            'PR138': {'status': 'PASS_SCOPED', 'triples': 14246,
                      'assertions': 945, 'sha256': 'e2b1d1bbaf74b66b4176a10ee3ec0ec8eff4173836708dd2829aa7a848257e24'},
            'PR139': {'status': 'PASS_SCOPED', 'triples': 17761,
                      'assertions': 1176, 'sha256': '9c50b73c65cad44e220146fa94196b240fed90c40abc67a0c11e5bdb0ee1eba4'},
            'PR140': {'status': 'PASS_SCOPED', 'triples': 806,
                      'endpointDescriptions': 22, 'declaredReferences': 33,
                      'sha256': '9870368dc7f0515d99749e92592e925068c78680c5051390f192068889f15187'},
            'basis': 'Existing Draft PR evidence is carried forward as separate prior results.'},
        'stages': {'independentEditorialProjection': 'PASS',
                   'editorialSHACL': 'PASS',
                   'independentDeclarationProjection': 'PASS',
                   'declarationSHACL': 'PASS',
                   'namedGraphScope': 'PASS', 'explicitGraphQueries': 'PASS',
                   'sourceJsonComparison': 'PASS', 'NQuadsRoundTrip': 'PASS',
                   'negativeRegressions': 'RECORDED_SEPARATELY'},
        'boundaries': {'canonicalAuthority': 'HOLD', 'expertSemanticReview': 'HOLD',
            'semanticEquivalenceApproved': False, 'officialMappings': 'HOLD',
            'rightsStatus': 'UNKNOWN', 'rightsVerification': 'HOLD',
            'publicationDecision': 'HOLD', 'publishable': False,
            'canonicalWrites': 0, 'learnerEvidenceWrites': 0,
            'sameAsGenerated': False, 'declaredReferencesPromoted': False},
        'remoteCI': {'PR140': 'NOT_RUN (runner_id=0, steps=[])',
                     'candidate': 'NOT_RUN until a remote run has an assigned runner and executed steps'},
        'NOT_RUN': ['candidate remote CI', 'production/DB/browser', 'official mapping approval',
                    'rights verification', 'expert semantic approval'],
        'combinedNQuadsSha256': base.digest(serialized), 'exitCode': 0,
    }
    (output / 'combined-validation.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        report = run(ROOT, args.output)
    except Exception as exc:
        failure = {'status': 'FAIL', 'error': str(exc), 'exitCode': 1,
                   'publicationDecision': 'HOLD', 'canonicalWrites': 0,
                   'learnerEvidenceWrites': 0}
        print(json.dumps(failure, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report['exitCode']


if __name__ == '__main__':
    raise SystemExit(main())
