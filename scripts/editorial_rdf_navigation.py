"""Private, read-only navigation over validated editorial RDF (never a canonical graph)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from rdflib import RDF, SKOS, Namespace

E = Namespace('urn:securitylearning:editorial-rdf:v1:')
ROOT = Path(__file__).resolve().parents[1]
RELATIONS = ('contains', 'usesConcept', 'targetsObjective', 'hasExplanation')
MATERIALS = {'block', 'question', 'explanation', 'flashcard', 'practice'}


def require(ok, code):
    if not ok:
        raise ValueError(code)


def one(graph, subject, predicate):
    values = list(graph.objects(subject, predicate))
    require(len(values) == 1, 'NAV_MISSING_OR_AMBIGUOUS_FIELD:' + str(predicate))
    return values[0]


def extract_verified_editorial(graph, contract):
    """Extract direct editorial links only. Caller MUST validate the complete Dataset first."""
    nodes = {}
    for node in graph.subjects(RDF.type, E.Entity):
        ident = str(node)
        require(ident.startswith('editorial:') and ident not in nodes, 'NAV_ENTITY_ID')
        kind = str(one(graph, node, E.kind))
        require(kind in contract['classes'], 'NAV_UNKNOWN_ENTITY_KIND')
        require(str(one(graph, node, E.id)) == ident, 'NAV_ENTITY_ID_MISMATCH')
        for name, expected in [('reviewState', 'PROPOSED'), ('rightsStatus', 'UNKNOWN'),
                               ('publicationDecision', 'HOLD')]:
            require(str(one(graph, node, E[name])) == expected, 'NAV_AUTHORITY_ESCALATION')
        require(one(graph, node, E.publishable).toPython() is False, 'NAV_PUBLICATION_ESCALATION')
        ref_only = one(graph, node, E.referenceOnly).toPython()
        require(type(ref_only) is bool, 'NAV_INVALID_REFERENCE_FLAG')
        label = one(graph, node, SKOS.prefLabel)
        require(label.language == 'ko' and bool(str(label)), 'NAV_LABEL_INVALID')
        nodes[ident] = {
            'id': ident, 'kind': kind, 'labelKo': str(label), 'referenceOnly': ref_only,
            'sourcePath': str(one(graph, node, E.sourcePath)),
            'sourcePointer': str(one(graph, node, E.sourcePointer)),
            'sourceValueSha256': str(one(graph, node, E.sourceValueSha256)),
        }

    links = []
    for name in RELATIONS:
        for subject, target in graph.subject_objects(E[name]):
            source_id, target_id = str(subject), str(target)
            require(source_id in nodes and target_id in nodes, 'NAV_DANGLING_LINK')
            source_kind, target_kind = nodes[source_id]['kind'], nodes[target_id]['kind']
            rule = contract['rules'][name]
            require(source_kind in rule[0] and target_kind in rule[1], 'NAV_WRONG_RELATION_DIRECTION')
            links.append({'source': source_id, 'predicate': name, 'target': target_id})
    links.sort(key=lambda x: (x['predicate'], x['source'], x['target']))
    adjacency = {}
    for edge in links:
        adjacency.setdefault((edge['source'], edge['predicate']), set()).add(edge['target'])
    def outgoing(source, predicate):
        return sorted(adjacency.get((source, predicate), set()))
    def incoming(target, predicate, kinds):
        return sorted(e['source'] for e in links if e['target'] == target
                      and e['predicate'] == predicate and nodes[e['source']]['kind'] in kinds)

    concepts, objectives = [], []
    for ident in sorted(nodes):
        node = nodes[ident]
        if node['kind'] == 'concept':
            concepts.append({'id': ident,
                'directObjectiveIds': incoming(ident, 'usesConcept', {'objective'}),
                'directMaterialIds': incoming(ident, 'usesConcept', MATERIALS)})
        elif node['kind'] == 'objective':
            concepts_direct = [x for x in outgoing(ident, 'usesConcept') if nodes[x]['kind'] == 'concept']
            objectives.append({'id': ident, 'directConceptIds': concepts_direct,
                'directMaterialIds': incoming(ident, 'targetsObjective', MATERIALS),
                'containingLessonIds': incoming(ident, 'contains', {'lesson'})})
    explanations = [{'questionId': ident, 'directExplanationIds': outgoing(ident, 'hasExplanation')}
                    for ident in sorted(nodes) if nodes[ident]['kind'] == 'question']
    return {'nodes': [nodes[x] for x in sorted(nodes)], 'concepts': concepts,
            'objectives': objectives, 'questionExplanations': explanations,
            'directLinks': links}


def run(root, output):
    root, output = root.resolve(), output.resolve()
    require(not output.is_relative_to(root) and not output.exists(), 'OUTPUT_MUST_BE_NEW_OUTSIDE_REPO')
    # No unvalidated N-Quads input: original pinned source and both SHACL contracts are rebuilt.
    sys.path.insert(0, str(root / 'scripts'))
    import editorial_rdf_combined as combined
    import editorial_rdf as base
    editorial, declarations, _, audit, _, _ = combined.build_expected(root)
    dataset = combined._combine(editorial, declarations)
    verified = combined.check_combined(dataset, editorial.graph(combined.EDITORIAL_GRAPH),
                                      declarations.graph(combined.DECLARED_GRAPH), audit)
    contract, _, _ = base.load_sources(root)
    index = extract_verified_editorial(dataset.graph(combined.EDITORIAL_GRAPH), contract)
    report = {
        'status': 'PRIVATE_CANDIDATE', 'sourceGraph': str(combined.EDITORIAL_GRAPH),
        'declarationGraph': str(combined.DECLARED_GRAPH),
        'scope': 'DIRECT_EDITORIAL_METADATA_LINKS_ONLY',
        'counts': {k: len(index[k]) for k in ('nodes', 'concepts', 'objectives', 'questionExplanations', 'directLinks')},
        'declaredReferences': {'count': len(verified['declarationRows']),
                               'role': 'ISOLATED_NON_AUTHORITATIVE_METADATA_NOT_NAVIGATION_EDGES'},
        'authority': {'expertApproval': 'HOLD', 'canonicalApproval': 'HOLD',
                      'officialMappingApproval': 'HOLD', 'semanticEquivalenceApproved': False,
                      'rightsStatus': 'UNKNOWN', 'publicationDecision': 'HOLD',
                      'publishable': False, 'canonicalWrites': 0, 'learnerEvidenceWrites': 0},
        'navigation': index,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True, help='New JSON path outside repository')
    args = parser.parse_args(argv)
    try:
        report = run(ROOT, args.output)
    except Exception as exc:
        print('PRIVATE_NAVIGATION_FAIL: ' + str(exc), file=sys.stderr)
        return 1
    print(json.dumps({'status': report['status'], 'counts': report['counts'],
                      'publicationDecision': 'HOLD'}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
