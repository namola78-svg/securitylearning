#!/usr/bin/env python3
"""Read-only classification of Editorial ID reuse and RDF graph references.

Consumes a pinned PR #145 checkout and an already SHA-validated three-graph
N-Quads result. Never infers equivalent identities or authorizes publication.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path

from rdflib import Dataset, RDF, URIRef
from rdflib.namespace import OWL

from audit_editorial_three_graph_candidate import (
    P145, audit_ids, digest, need, pinned, strict_json, write_json
)

EDITORIAL_GRAPH = URIRef('urn:securitylearning:editorial-rdf:v1:supplemental:graph:1e2c8106fdc2864c5bc4f09778705cefd9fc20fa')
DECLARED_GRAPH = URIRef('urn:securitylearning:declared-reference-rdf:v1:graph:0db097493472401737e1dbc0294d31f69611dd7e')
C02_GRAPH = URIRef('urn:securitylearning:editorial-rdf:c02:f2a0c287567e2fe06531e4035842b67916c4ceaf')
E = 'urn:securitylearning:editorial-rdf:v1:'
D = 'urn:securitylearning:declared-reference-rdf:v1:'
ENTITY = URIRef(E + 'Entity')
DECLARATION = URIRef(D + 'DeclaredReference')
ENDPOINT = URIRef(D + 'EndpointDescription')
SEMANTIC = {URIRef(E + name) for name in (
    'usesConcept', 'targetsObjective', 'hasExplanation')}
EXPECTED_GRAPHS = {EDITORIAL_GRAPH, DECLARED_GRAPH, C02_GRAPH}


def canonical_hash(value):
    import hashlib
    return hashlib.sha256(json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(',', ':')
    ).encode()).hexdigest()


def documented_occurrence(root, raw):
    rel = raw['path']
    need(isinstance(rel, str) and rel.startswith('content/')
         and '\\' not in rel and '..' not in Path(rel).parts,
         'UNSAFE_CANDIDATE_PATH')
    path = (root / rel).resolve(strict=True)
    need(path.is_relative_to(root.resolve()) and path.is_file()
         and not path.is_symlink(), 'CANDIDATE_OUTSIDE_ROOT')
    pointer = raw['pointer']
    tokens = pointer.split('/')
    need(len(tokens) == 3 and tokens[:2] == ['', 'entities']
         and tokens[2].isdecimal(), 'UNSUPPORTED_CANDIDATE_POINTER')
    document = strict_json(path)
    i = int(tokens[2])
    need(isinstance(document, dict)
         and isinstance(document.get('entities'), list)
         and i < len(document['entities']), 'CANDIDATE_POINTER_MISSING')
    entity = document['entities'][i]
    need(isinstance(entity, dict) and entity.get('id') == raw['id']
         and entity.get('kind') == raw['kind'], 'CANDIDATE_SOURCE_DRIFT')
    return {
        'id': entity['id'], 'path': rel, 'pointer': pointer,
        'kind': entity['kind'], 'sourceAssetId': entity.get('sourceAssetId'),
        'sourceEntityId': entity.get('sourceEntityId'),
        'locator': entity.get('locator'),
        'sourceAssetLocator': entity.get('sourceAssetLocator'),
        'entityPayloadSha256': canonical_hash(entity),
        'classification': raw['classification']
    }


def classify_occurrences(rows):
    need(len(rows) >= 2, 'NOT_A_REUSE_CANDIDATE')
    keys = [(r['path'], r['pointer']) for r in rows]
    need(len(set(keys)) == len(keys), 'DUPLICATE_CANDIDATE_POINTER')
    paths = Counter(r['path'] for r in rows)
    if max(paths.values()) > 1:
        category = 'DUPLICATE_DECLARATION_IN_ONE_CONTAINER'
    elif len({r['kind'] for r in rows}) > 1:
        category = 'KIND_CONFLICT_ACROSS_CONTAINERS'
    elif len({r['entityPayloadSha256'] for r in rows}) == 1:
        category = 'IDENTICAL_ENTITY_PAYLOAD_REUSE'
    elif (len({canonical_hash((r['kind'], r['sourceAssetId'],
                               r['sourceEntityId'], r['locator'],
                               r['sourceAssetLocator'])) for r in rows}) == 1
          and any(r['sourceAssetId'] is not None or
                  r['sourceEntityId'] is not None for r in rows)):
        category = 'ALIGNED_SOURCE_LOCATORS_REVIEW_REQUIRED'
    else:
        category = 'UNRESOLVED_REUSE_REVIEW_REQUIRED'
    return {
        'id': rows[0]['id'], 'category': category,
        'hasEightPackagePrimary': any(r['classification'] ==
                                      'eight-package-primary' for r in rows),
        'classificationIsNotApproval': True,
        'occurrences': rows
    }


def classify_candidates(root, inventory):
    need(inventory['status'] == 'PASS_SCOPED' and
         inventory['eightPackageCounts'] == {
             'entities': 303, 'relations': 911, 'programmes': 7,
             'uniqueIds': 303
         }, 'PRIMARY_INVENTORY_NOT_VERIFIED')
    results = []
    for row in inventory['reuseCandidates']:
        instances = [documented_occurrence(root, dict(x, id=row['id']))
                     for x in row['occurrences']]
        results.append(classify_occurrences(instances))
    need(len(results) == inventory['reuseCandidateCount'],
         'CANDIDATE_COVERAGE_DRIFT')
    return {
        'status': 'PASS_SCOPED',
        'scope': 'TRACKED_CONTENT_DIRECT_ENTITIES_ONLY_NOT_CANONICAL',
        'reuseCandidates': results,
        'reuseCandidateCount': len(results),
        'countsByCategory': dict(sorted(
            Counter(r['category'] for r in results).items())),
        'sourceInventory': {
            'trackedJsonFiles': inventory['trackedJsonFiles'],
            'inspectedJsonFiles': inventory['inspectedJsonFiles'],
            'malformedJsonCount': len(inventory['malformedJsonFiles'])
        },
        'limitations': [
            'REUSE_IS_NOT_SEMANTIC_EQUIVALENCE',
            'NOT_ALL_IDS_OR_NESTED_STRUCTURES_AUDITED',
            'SOURCE_RIGHTS_NOT_ESTABLISHED'
        ]
    }


def graph_names(dataset):
    return {graph.identifier for graph in dataset.contexts() if len(graph)}


def audit_graph_references(dataset, strict_expected_counts=True):
    need(len(dataset.default_context) == 0, 'DEFAULT_GRAPH_NOT_EMPTY')
    need(graph_names(dataset) == EXPECTED_GRAPHS, 'NAMED_GRAPH_SCOPE_DRIFT')
    need(not list(dataset.quads((None, OWL.sameAs, None, None))),
         'OWL_SAME_AS_INJECTION')
    declared, editorial, c02 = (dataset.graph(uri) for uri in
                                (DECLARED_GRAPH, EDITORIAL_GRAPH, C02_GRAPH))
    old_entities = {s for s in editorial.subjects(RDF.type, ENTITY)}
    c02_entities = {s for s in c02.subjects(RDF.type, ENTITY)}
    need(not old_entities.intersection(c02_entities),
         'CROSS_GRAPH_ENTITY_ID_COLLISION')
    endpoints = {s for s in declared.subjects(RDF.type, ENDPOINT)}
    references = {s for s in declared.subjects(RDF.type, DECLARATION)}
    need(not list(editorial.subjects(RDF.type, DECLARATION))
         and not list(c02.subjects(RDF.type, DECLARATION)),
         'DECLARATION_RESOURCE_LEAK')
    need(not list(declared.subjects(RDF.type, ENTITY)),
         'DECLARATION_ENTITY_PROMOTION')
    need(not any(p in SEMANTIC for _, p, _ in declared),
         'SEMANTIC_PREDICATE_IN_DECLARATION_GRAPH')
    need(not list(declared.triples((None, RDF.predicate, None))),
         'RDF_STATEMENT_PROMOTED_IN_DECLARATION_GRAPH')
    semantic_counts = {}
    for graph, name, own, other in (
        (editorial, 'editorial', old_entities, c02_entities),
        (c02, 'c02', c02_entities, old_entities)
    ):
        count = 0
        for src, predicate, target in graph:
            if predicate not in SEMANTIC:
                continue
            count += 1
            need(src in own and target in own,
                 'SEMANTIC_ENDPOINT_ESCAPED_OWN_GRAPH:' + name)
            need(src not in other and target not in other,
                 'CROSS_GRAPH_SEMANTIC_LINK:' + name)
        semantic_counts[name] = count
    rows = []
    for node in sorted(references, key=str):
        source = list(declared.objects(node, URIRef(D + 'source')))
        target = list(declared.objects(node, URIRef(D + 'target')))
        dtype = list(declared.objects(node, URIRef(D + 'declarationType')))
        authority = list(declared.objects(node, URIRef(D + 'authority')))
        need(len(source) == len(target) == len(dtype) == len(authority) == 1,
             'DECLARATION_CARDINALITY_DRIFT')
        need(source[0] in endpoints and target[0] in endpoints,
             'DECLARATION_UNBOUND_ENDPOINT')
        need(str(authority[0]) == 'NON_AUTHORITATIVE',
             'DECLARATION_AUTHORITY_ESCALATION')
        need(str(dtype[0]) in {
            'DECLARED_OBJECTIVE_REFERENCE', 'DECLARED_CONCEPT_REFERENCE',
            'DECLARED_QUERY_REFERENCE'
        }, 'DECLARATION_TYPE_DRIFT')
        need(source[0] not in c02_entities and target[0] not in c02_entities,
             'DECLARATION_TOUCHED_C02_WITHOUT_CONTRACT')
        rows.append({
            'id': str(node), 'kind': str(dtype[0]),
            'source': str(source[0]), 'target': str(target[0]),
            'sourceDescribedInEditorial': source[0] in old_entities,
            'targetDescribedInEditorial': target[0] in old_entities,
            'classification': 'DECLARED_ONLY_NOT_SEMANTIC_EDGE'
        })
    if strict_expected_counts:
        need(len(old_entities) == 365 and len(c02_entities) == 53 and
             len(endpoints) == 22 and len(rows) == 33,
             'EXPECTED_GRAPH_ENTITY_OR_REFERENCE_COUNT_DRIFT')
    return {
        'status': 'PASS_SCOPED', 'namedGraphCount': 3,
        'defaultGraphTriples': len(dataset.default_context),
        'describedEntities': {'editorial': len(old_entities),
                              'c02': len(c02_entities)},
        'declaredEndpoints': len(endpoints),
        'declaredReferences': len(rows),
        'semanticEdgesChecked': semantic_counts,
        'declaredReferenceOccurrences': rows,
        'referencePolicy': 'NON_AUTHORITATIVE_METADATA_SEPARATE_FROM_EDITORIAL',
        'limitations': [
            'GRAPH_BOUNDARY_AND_ENDPOINTS_ONLY_NOT_SEMANTIC_APPROVAL',
            'SHACL_RESULT_REUSED_FROM_PRIOR_PINNED_EVIDENCE',
            'NO_CROSS_GRAPH_EQUIVALENCE_INFERENCE'
        ]
    }


def run(root, dataset_path, report_path, output):
    root, output = root.resolve(strict=True), output.resolve()
    need(not output.exists() and not output.is_relative_to(root),
         'OUTPUT_MUST_BE_FRESH_AND_OUTSIDE_SOURCE')
    pinned(root, P145)
    prior = strict_json(report_path)
    need(prior.get('status') == 'PASS_SCOPED' and
         prior.get('defaultGraphTriples') == 0 and
         {g['name'] for g in prior['graphs']} ==
         {str(g) for g in EXPECTED_GRAPHS},
         'PRIOR_COMBINED_REPORT_NOT_PASS')
    raw = dataset_path.read_bytes()
    need(digest(raw) == prior['combinedNQuadsSha256'],
         'PRIOR_THREE_GRAPH_INPUT_HASH_DRIFT')
    dataset = Dataset()
    dataset.parse(data=raw.decode('utf-8'), format='nquads')
    inventory = audit_ids(root)
    candidates = classify_candidates(root, inventory)
    edges = audit_graph_references(dataset)
    output.mkdir(parents=True)
    write_json(output / 'editorial-id-reuse-classification.json', candidates)
    write_json(output / 'cross-graph-reference-audit.json', edges)
    result = {
        'status': 'PASS_SCOPED_NOT_CANONICAL',
        'sourceHead': P145,
        'priorThreeGraphNQuadsSha256': digest(raw),
        'stages': {'trackedCandidateClassification': 'PASS_SCOPED',
                   'crossGraphReferenceBoundary': 'PASS_SCOPED'},
        'counts': {'reuseCandidates': candidates['reuseCandidateCount'],
                   'declaredReferences': edges['declaredReferences'],
                   'namedGraphs': edges['namedGraphCount']},
        'canonicalApproval': 'HOLD', 'rightsStatus': 'UNKNOWN',
        'publicationDecision': 'HOLD', 'publishable': False,
        'remoteCI': 'NOT_RUN',
        'completedAt': datetime.now(timezone.utc).isoformat()
    }
    write_json(output / 'summary.json', result)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--pr145-root', required=True, type=Path)
    parser.add_argument('--three-graph-nq', required=True, type=Path)
    parser.add_argument('--three-graph-report', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    try:
        result = run(args.pr145_root, args.three_graph_nq,
                     args.three_graph_report, args.out)
        print(json.dumps({'status': result['status'],
                          'stages': result['stages'],
                          'counts': result['counts']}, ensure_ascii=False))
        return 0
    except Exception as exc:
        print(json.dumps({'status': 'HOLD',
                          'error': type(exc).__name__ + ': ' + str(exc)},
                         ensure_ascii=False))
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
