"""Fail-closed cross-graph semantic boundaries for three non-authoritative RDF projections.

This checker complements, never replaces, per-source pin/schema/SHACL verification.
It operates on a read-only in-memory Dataset. No inferred edges are persisted.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from rdflib import Dataset, Graph, Literal, Namespace, RDF, URIRef
from rdflib.compare import isomorphic

E = Namespace("urn:securitylearning:editorial-rdf:v1:")
D = Namespace("urn:securitylearning:declared-reference-rdf:v1:")
OWL_SAME_AS = URIRef("http://www.w3.org/2002/07/owl#sameAs")

SEMANTIC_PREDICATES = frozenset(E[name] for name in (
    "contains", "usesConcept", "targetsObjective", "usesEvidence",
    "hasExplanation", "citesPrimarySource", "citesTechnicalSource",
    "hasProgrammeContextSource", "relatedEditorialContext",
))
HELD_VALUES = {
    E.publishable: Literal(False),
    E.publicationDecision: Literal("HOLD"),
    E.rightsStatus: Literal("UNKNOWN"),
    E.canonicalApproval: Literal("HOLD"),
    E.officialMappingApproval: Literal("HOLD"),
    E.expertApproval: Literal("HOLD"),
    E.semanticEquivalenceApproved: Literal(False),
    E.officialMapping: Literal(False),
    E.canonicalWrites: Literal(0),
    E.learnerEvidenceWrites: Literal(0),
}

# Mandatory fields belong to specific resource types. Do not require a
# publication property on every RDF subject: assertions and source provenance
# have different shapes. Reject absent properties on their actual owners.
ENTITY_HELD = {
    E.reviewState: Literal("PROPOSED"),
    E.rightsStatus: Literal("UNKNOWN"),
    E.publicationDecision: Literal("HOLD"),
    E.publishable: Literal(False),
}
EDITORIAL_PROJECTION_HELD = {
    E.canonicalApproval: Literal("HOLD"),
    E.expertApproval: Literal("HOLD"),
    E.officialMappingApproval: Literal("HOLD"),
    E.publicationDecision: Literal("HOLD"),
    E.semanticEquivalenceApproved: Literal(False),
    E.publishable: Literal(False),
    E.canonicalWrites: Literal(0),
    E.learnerEvidenceWrites: Literal(0),
}
DECLARATION_PROJECTION_HELD = {
    D.authority: Literal("NON_AUTHORITATIVE"),
    D.canonicalApproval: Literal("HOLD"),
    D.expertApproval: Literal("HOLD"),
    D.semanticEquivalenceApproved: Literal(False),
    D.officialMappingApproval: Literal("HOLD"),
    D.rightsApproval: Literal("HOLD"),
    D.rightsStatus: Literal("UNKNOWN"),
    D.publicationDecision: Literal("HOLD"),
    D.publishable: Literal(False),
    D.canonicalWrites: Literal(0),
    D.learnerEvidenceWrites: Literal(0),
}


def require(ok: bool, code: str) -> None:
    if not ok:
        raise ValueError(code)


def require_exact_bindings(graph: Graph, subject: URIRef,
                           expected: dict, code: str) -> None:
    """Require exactly one specified literal per mandatory predicate.

    Empty sets must fail; a value-only check with all([]) would pass.
    """
    for predicate, value in expected.items():
        require(set(graph.objects(subject, predicate)) == {value},
                code + ":" + str(predicate))


def verify_cross_graph(dataset: Dataset, editorial_id: URIRef,
                       declared_id: URIRef, c02_id: URIRef,
                       *, expected_declarations: int = 33,
                       expected_c02_entities: int = 53) -> dict:
    """Check cross-scope rules without comparing entire graphs to a fixture.

    Exact original graph equality and SHACL are separate upstream checks.
    Literal semantics are never automatically promoted into relations.
    """
    graph_ids = {editorial_id, declared_id, c02_id}
    require(len(graph_ids) == 3, "GRAPH_IDENTIFIER_COLLISION")
    require(len(dataset.default_context) == 0, "DEFAULT_GRAPH_NOT_EMPTY")
    require({g.identifier for g in dataset.contexts() if len(g)} == graph_ids,
            "NAMED_GRAPH_SCOPE_DRIFT")
    editorial = dataset.graph(editorial_id)
    declared = dataset.graph(declared_id)
    c02 = dataset.graph(c02_id)

    editorial_ids = set(editorial.subjects(RDF.type, E.Entity))
    c02_ids = set(c02.subjects(RDF.type, E.Entity))
    require(bool(editorial_ids), "EDITORIAL_DEFINITIONS_MISSING")
    require(not (editorial_ids & c02_ids), "CROSS_GRAPH_DEFINITION_COLLISION")
    require(len(c02_ids) == expected_c02_entities, "C02_DEFINITION_COUNT_DRIFT")
    require(not list(declared.subjects(RDF.type, E.Entity)),
            "DECLARATION_EDITORIAL_ENTITY_PROMOTION")
    require(not list(editorial.subjects(RDF.type, D.DeclaredReference)) and
            not list(c02.subjects(RDF.type, D.DeclaredReference)),
            "DECLARATION_RESOURCE_LEAK")

    references = set(declared.subjects(RDF.type, D.DeclaredReference))
    require(len(references) == expected_declarations, "DECLARATION_COUNT_DRIFT")
    for reference in references:
        require(set(declared.objects(reference, D.authority)) == {Literal("NON_AUTHORITATIVE")},
                "DECLARATION_AUTHORITY_ESCALATION")
        require(set(declared.objects(reference, D.semanticApproval)) == {Literal(False)},
                "DECLARATION_SEMANTIC_APPROVAL_ESCALATION")
        require(set(declared.objects(reference, D.canonicalRelationIdIsNull)) == {Literal(True)},
                "DECLARATION_CANONICAL_PROMOTION")

    for identifier, graph in ((editorial_id, editorial),
                              (declared_id, declared), (c02_id, c02)):
        require(not list(graph.triples((None, OWL_SAME_AS, None))),
                "SAME_AS_PROHIBITED:" + str(identifier))
        for predicate, accepted in HELD_VALUES.items():
            require(all(value == accepted for value in graph.objects(None, predicate)),
                    "AUTHORITY_OR_PUBLICATION_ESCALATION:" + str(predicate))

    require(not any(predicate in SEMANTIC_PREDICATES for _, predicate, _ in declared),
            "DECLARATION_SEMANTIC_PREDICATE_PROMOTION")
    require(not any(predicate in SEMANTIC_PREDICATES and
                    (subject in c02_ids or target in c02_ids)
                    for subject, predicate, target in editorial),
            "EDITORIAL_RELATION_CROSSES_C02")
    require(not any(predicate in SEMANTIC_PREDICATES and
                    (subject in editorial_ids or target in editorial_ids)
                    for subject, predicate, target in c02),
            "C02_RELATION_CROSSES_EDITORIAL")
    require(not any(subject in editorial_ids for subject in c02.subjects()) and
            not any(subject in c02_ids for subject in editorial.subjects()),
            "CROSS_GRAPH_SUBJECT_OWNERSHIP")
    # Reified assertions also carry rdf:subject/rdf:object endpoints. An
    # attacker must not smuggle a foreign definition through those fields.
    require(not any(value in editorial_ids for predicate in (RDF.subject, RDF.object)
                    for value in c02.objects(None, predicate)),
            "C02_REIFIED_EDGE_CROSSES_EDITORIAL")
    require(not any(value in c02_ids for predicate in (RDF.subject, RDF.object)
                    for value in editorial.objects(None, predicate)),
            "EDITORIAL_REIFIED_EDGE_CROSSES_C02")

    # Fail closed on missing HOLD fields at precisely their authoritative
    # projection/definition nodes. The two editorial projections intentionally
    # share an IRI but remain in separate named graphs.
    for label, graph, entities in (
        ("EDITORIAL", editorial, editorial_ids),
        ("C02", c02, c02_ids),
    ):
        require((E.projection, RDF.type, E.Projection) in graph,
                "MISSING_" + label + "_PROJECTION")
        require_exact_bindings(graph, E.projection, EDITORIAL_PROJECTION_HELD,
                               "MISSING_OR_CHANGED_" + label + "_PROJECTION_HOLD")
        for subject in entities:
            require_exact_bindings(graph, subject, ENTITY_HELD,
                                   "MISSING_OR_CHANGED_" + label + "_ENTITY_HOLD")
    require((D.projection, RDF.type, D.Projection) in declared,
            "MISSING_DECLARATION_PROJECTION")
    require_exact_bindings(declared, D.projection, DECLARATION_PROJECTION_HELD,
                           "MISSING_OR_CHANGED_DECLARATION_PROJECTION_HOLD")

    return {
        "status": "PASS_SCOPED", "namedGraphs": 3, "defaultGraphTriples": 0,
        "editorialEntityDefinitions": len(editorial_ids),
        "c02EntityDefinitions": len(c02_ids),
        "declaredReferences": len(references),
        "crossGraphDefinitionCollisions": 0, "semanticPromotions": 0,
        "canonicalWrites": 0, "learnerEvidenceWrites": 0,
        "publicationDecision": "HOLD", "publishable": False,
        "fullRepositorySemanticAuthority": "NOT_RUN",
        "crossGraphSHACL": "NOT_RUN_EXPLICIT_PYTHON_POLICY",
    }


def run(root: Path) -> dict:
    """Load pinned source projections and run each existing independent contract."""
    root = root.resolve()
    sys.path.insert(0, str(root / "scripts"))
    import editorial_rdf_combined as combined
    import validate_c02_standards as c02

    editorial_ds, declared_ds, _, audit, _, _ = combined.build_expected(root)
    two = combined._combine(editorial_ds, declared_ds)
    combined.check_combined(two,
                            editorial_ds.graph(combined.EDITORIAL_GRAPH),
                            declared_ds.graph(combined.DECLARED_GRAPH), audit)

    package = c02.strict((root / c02.BASE / "learning-package.json").read_bytes())
    c02.package_contract(package)
    audit_rows = c02.source_hash_audit(root / c02.BASE, package)
    require(len(audit_rows) == 6 and all(x["matches"] for x in audit_rows),
            "C02_SOURCE_HASH_MISMATCH")
    c02_id = URIRef("urn:securitylearning:editorial-rdf:c02:" + c02.PACKAGE_HEAD)
    c02_ds = c02.project(package, str(c02_id))
    shapes = Graph().parse(root / c02.PROFILE / "shapes.ttl", format="turtle")
    conforms, _, _, violations = c02.check_dataset(c02_ds, str(c02_id), shapes)
    require(conforms and not violations, "C02_SHACL_FAILURE")

    combined_three = Dataset()
    scopes = (
        (combined.EDITORIAL_GRAPH, editorial_ds.graph(combined.EDITORIAL_GRAPH)),
        (combined.DECLARED_GRAPH, declared_ds.graph(combined.DECLARED_GRAPH)),
        (c02_id, c02_ds.graph(c02_id)),
    )
    for identifier, graph in scopes:
        for triple in graph:
            combined_three.graph(identifier).add(triple)
    report = verify_cross_graph(combined_three, *(identifier for identifier, _ in scopes))
    for identifier, original in scopes:
        require(isomorphic(combined_three.graph(identifier), original),
                "SOURCE_GRAPH_CHANGED:" + str(identifier))

    # Reparse with a second Dataset to ensure graph membership survives N-Quads.
    nquads = combined_three.serialize(format="nquads")
    reparsed = Dataset()
    reparsed.parse(data=nquads, format="nquads")
    verify_cross_graph(reparsed, *(identifier for identifier, _ in scopes))
    for identifier, original in scopes:
        require(isomorphic(reparsed.graph(identifier), original),
                "NQUADS_GRAPH_CHANGED:" + str(identifier))

    report.update({"editorialTriples": len(scopes[0][1]),
                   "declarationTriples": len(scopes[1][1]),
                   "c02Triples": len(scopes[2][1]),
                   "c02SourceHashes": "PASS_6_OF_6",
                   "c02SHACL": "PASS_SCOPED",
                   "editorialAndDeclarationSHACL": "PASS_SCOPED_FROM_EXISTING_VALIDATORS",
                   "roundTrip": "PASS", "remoteCI": "NOT_RUN"})
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        result = run(args.root)
    except Exception as exc:
        print(json.dumps({"status": "FAIL", "reason": str(exc),
                          "publishable": False}), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
