"""Independent SHACL verification for owner-scoped editorial/JOIN/C02 graphs.

Build a read-only audit graph with explicit owner labels, validate that graph
with separate SHACL shapes, and preserve all original named graphs unchanged.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from rdflib import Dataset, Graph, Literal, Namespace, RDF, URIRef
from rdflib.compare import isomorphic
from rdflib.namespace import OWL, SH
from pyshacl import validate

ROOT = Path(__file__).resolve().parents[1]
PROFILE = Path("ontology/editorial-rdf-v1/three-graph-cross-shapes.ttl")
A = Namespace("urn:securitylearning:three-graph-audit:v1:")
E = Namespace("urn:securitylearning:editorial-rdf:v1:")
D = Namespace("urn:securitylearning:declared-reference-rdf:v1:")

EDITORIAL_PROJECTION_FIELDS = (
    E.canonicalApproval, E.expertApproval, E.officialMappingApproval,
    E.publicationDecision, E.semanticEquivalenceApproved, E.publishable,
    E.canonicalWrites, E.learnerEvidenceWrites,
)
DECLARED_PROJECTION_FIELDS = (
    D.authority, D.canonicalApproval, D.expertApproval, D.officialMappingApproval,
    D.rightsApproval, D.rightsStatus, D.publicationDecision,
    D.semanticEquivalenceApproved, D.publishable, D.canonicalWrites,
    D.learnerEvidenceWrites,
)
ENTITY_FIELDS = (E.reviewState, E.rightsStatus, E.publicationDecision, E.publishable)
DECLARED_REF_FIELDS = (D.authority, D.semanticApproval, D.canonicalRelationIdIsNull)
SEMANTIC_PREDICATES = frozenset(E[k] for k in (
    "contains", "usesConcept", "targetsObjective", "usesEvidence",
    "hasExplanation", "citesPrimarySource", "citesTechnicalSource",
    "hasProgrammeContextSource", "relatedEditorialContext",
))
AUDIT_EDGE_PREDICATES = SEMANTIC_PREDICATES | {OWL.sameAs, RDF.subject, RDF.object}


def require(condition: bool, code: str) -> None:
    if not condition:
        raise ValueError(code)


def _node(scope: str, role: str, value: str):
    raw = "\0".join((scope, role, value)).encode("utf-8")
    return A["record:" + sha256(raw).hexdigest()]


def _copy(audit: Graph, node: URIRef, source: Graph, subject: URIRef, predicates) -> None:
    for predicate in predicates:
        for value in source.objects(subject, predicate):
            audit.add((node, predicate, value))


def build_audit(dataset: Dataset, editorial_id: URIRef,
                declared_id: URIRef, c02_id: URIRef) -> Graph:
    """Copy observed facts with provenance; never manufacture expected values."""
    graph_ids = {editorial_id, declared_id, c02_id}
    require(len(graph_ids) == 3, "GRAPH_IDENTIFIER_COLLISION")
    require(len(dataset.default_context) == 0, "DEFAULT_GRAPH_NOT_EMPTY")
    require({g.identifier for g in dataset.contexts() if len(g)} == graph_ids,
            "NAMED_GRAPH_SCOPE_DRIFT")

    audit = Graph(identifier=A.Audit)
    for scope, source in (
        (A.EditorialGraph, dataset.graph(editorial_id)),
        (A.DeclaredGraph, dataset.graph(declared_id)),
        (A.C02Graph, dataset.graph(c02_id)),
    ):
        scope_label = str(scope)
        if scope == A.DeclaredGraph:
            subject, rdf_type, role, fields = (
                D.projection, D.Projection, A.DeclarationProjection,
                DECLARED_PROJECTION_FIELDS,
            )
        else:
            subject, rdf_type, role, fields = (
                E.projection, E.Projection, A.EditorialProjection,
                EDITORIAL_PROJECTION_FIELDS,
            )
        projection = _node(scope_label, "projection", str(subject))
        audit.add((projection, RDF.type, role))
        audit.add((projection, A.ownerGraph, scope))
        if (subject, RDF.type, rdf_type) in source:
            audit.add((projection, A.sourceProjectionPresent, Literal(True)))
        _copy(audit, projection, source, subject, fields)

        for entity in source.subjects(RDF.type, E.Entity):
            definition = _node(scope_label, "definition", str(entity))
            audit.add((definition, RDF.type, A.Definition))
            audit.add((definition, A.sourceId, entity))
            audit.add((definition, A.ownerGraph, scope))
            _copy(audit, definition, source, entity, ENTITY_FIELDS)

        for reference in source.subjects(RDF.type, D.DeclaredReference):
            node = _node(scope_label, "declaration", str(reference))
            audit.add((node, RDF.type, A.DeclaredReference))
            audit.add((node, A.sourceId, reference))
            audit.add((node, A.ownerGraph, scope))
            _copy(audit, node, source, reference, DECLARED_REF_FIELDS)

        for subject, predicate, target in source:
            if predicate not in AUDIT_EDGE_PREDICATES:
                continue
            edge = _node(scope_label, "edge", "\0".join(map(str, (subject, predicate, target))))
            audit.add((edge, RDF.type, A.Edge))
            audit.add((edge, A.ownerGraph, scope))
            audit.add((edge, A.predicate, predicate))
            audit.add((edge, A.edgeSource, subject))
            audit.add((edge, A.edgeTarget, target))
    return audit


def verify_shacl(dataset: Dataset, editorial_id: URIRef,
                 declared_id: URIRef, c02_id: URIRef,
                 shapes_path: Path | None = None) -> dict:
    audit = build_audit(dataset, editorial_id, declared_id, c02_id)
    shapes = Graph().parse(shapes_path or ROOT / PROFILE, format="turtle")
    conforms, report, _ = validate(
        audit, shacl_graph=shapes, inference="none", advanced=False,
        do_owl_imports=False, js=False, allow_warnings=False,
        allow_infos=False, meta_shacl=True,
    )
    violations = sorted({str(message)
                         for result in report.subjects(RDF.type, SH.ValidationResult)
                         for message in report.objects(result, SH.resultMessage)})
    require(bool(conforms), "CROSS_GRAPH_SHACL_FAIL:" + ";".join(violations[:10]))
    return {"status": "PASS_SCOPED", "crossGraphSHACL": "PASS_SCOPED",
            "namedGraphs": 3, "defaultGraphTriples": 0,
            "auditTriples": len(audit), "shapeTriples": len(shapes),
            "violations": [], "canonicalWrites": 0, "learnerEvidenceWrites": 0,
            "publicationDecision": "HOLD", "publishable": False,
            "wholeRepositorySemanticAuthority": "NOT_RUN", "remoteCI": "NOT_RUN"}


def run(root: Path) -> dict:
    root = root.resolve()
    sys.path.insert(0, str(root / "scripts"))
    import editorial_rdf_combined as combined
    import validate_c02_standards as c02
    import three_graph_cross_semantic as policy

    editorial_ds, declared_ds, _, refs, _, _ = combined.build_expected(root)
    two = combined._combine(editorial_ds, declared_ds)
    combined.check_combined(two, editorial_ds.graph(combined.EDITORIAL_GRAPH),
                            declared_ds.graph(combined.DECLARED_GRAPH), refs)
    package = c02.strict((root / c02.BASE / "learning-package.json").read_bytes())
    c02.package_contract(package)
    hashes = c02.source_hash_audit(root / c02.BASE, package)
    require(len(hashes) == 6 and all(row["matches"] for row in hashes),
            "C02_SOURCE_HASH_MISMATCH")
    c02_id = URIRef("urn:securitylearning:editorial-rdf:c02:" + c02.PACKAGE_HEAD)
    c02_ds = c02.project(package, str(c02_id))
    c02_shapes = Graph().parse(root / c02.PROFILE / "shapes.ttl", format="turtle")
    conforms, _, _, violations = c02.check_dataset(c02_ds, str(c02_id), c02_shapes)
    require(conforms and not violations, "C02_SHACL_FAILED")

    ds = Dataset()
    sources = (
        (combined.EDITORIAL_GRAPH, editorial_ds.graph(combined.EDITORIAL_GRAPH)),
        (combined.DECLARED_GRAPH, declared_ds.graph(combined.DECLARED_GRAPH)),
        (c02_id, c02_ds.graph(c02_id)),
    )
    for graph_id, source in sources:
        for triple in source:
            ds.graph(graph_id).add(triple)
    # Keep Python governance and source equality as independent checks.
    policy.verify_cross_graph(ds, *(identifier for identifier, _ in sources))
    result = verify_shacl(ds, *(identifier for identifier, _ in sources),
                          shapes_path=root / PROFILE)
    for identifier, source in sources:
        require(isomorphic(ds.graph(identifier), source),
                "SOURCE_GRAPH_CHANGED:" + str(identifier))
    reparsed = Dataset()
    reparsed.parse(data=ds.serialize(format="nquads"), format="nquads")
    verify_shacl(reparsed, *(identifier for identifier, _ in sources),
                 shapes_path=root / PROFILE)
    for identifier, source in sources:
        require(isomorphic(reparsed.graph(identifier), source),
                "NQUADS_GRAPH_CHANGED:" + str(identifier))

    result.update({"editorialTriples": len(sources[0][1]),
                   "declarationTriples": len(sources[1][1]),
                   "c02Triples": len(sources[2][1]),
                   "c02SourceHashes": "PASS_6_OF_6", "c02SHACL": "PASS_SCOPED",
                   "pythonCrossPolicy": "PASS_SCOPED", "roundTrip": "PASS"})
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        result = run(args.root)
    except Exception as exc:
        print(json.dumps({"status": "FAIL", "reason": str(exc),
                          "publishable": False}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
