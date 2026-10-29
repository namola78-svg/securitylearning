"""Independent SHACL mutation tests over graph-owner-preserving audit records."""
import sys
from pathlib import Path
import unittest

from rdflib import Literal, RDF, URIRef
from rdflib.namespace import OWL

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
from test_three_graph_cross_semantic import fixture, ED, DECL, C02, EE, CC, RR
from three_graph_cross_shacl import D, E, verify_shacl


class ThreeGraphShaclTests(unittest.TestCase):
    def check(self, dataset):
        return verify_shacl(
            dataset, ED, DECL, C02,
            shapes_path=ROOT / "ontology/editorial-rdf-v1/three-graph-cross-shapes.ttl",
        )

    def rejected(self, mutation, message="CROSS_GRAPH_SHACL_FAIL"):
        ds = fixture()
        mutation(ds)
        with self.assertRaisesRegex(ValueError, message):
            self.check(ds)

    def test_baseline(self):
        self.assertEqual(self.check(fixture())["crossGraphSHACL"], "PASS_SCOPED")

    def test_missing_editorial_projection(self):
        self.rejected(lambda d: d.graph(ED).remove((E.projection, RDF.type, E.Projection)))

    def test_missing_c02_canonical_hold(self):
        self.rejected(lambda d: d.graph(C02).remove((E.projection, E.canonicalApproval, None)))

    def test_missing_editorial_entity_rights(self):
        self.rejected(lambda d: d.graph(ED).remove((EE, E.rightsStatus, None)))

    def test_declared_projection_write_escalation(self):
        self.rejected(lambda d: d.graph(DECL).set((D.projection, D.canonicalWrites, Literal(1))))

    def test_missing_declared_projection_rights(self):
        self.rejected(lambda d: d.graph(DECL).remove((D.projection, D.rightsStatus, None)))

    def test_missing_declared_reference_authority(self):
        self.rejected(lambda d: d.graph(DECL).remove((RR, D.authority, None)))

    def test_declared_semantic_approval(self):
        self.rejected(lambda d: d.graph(DECL).set((RR, D.semanticApproval, Literal(True))))

    def test_cross_graph_definition_collision(self):
        self.rejected(lambda d: d.graph(C02).add((EE, RDF.type, E.Entity)),
                      "CROSS_GRAPH_DEFINITION_COLLISION")

    def test_declared_definition_disallowed(self):
        self.rejected(lambda d: d.graph(DECL).add((EE, RDF.type, E.Entity)))

    def test_declared_relation_promotion(self):
        self.rejected(lambda d: d.graph(DECL).add((RR, E.targetsObjective, CC)),
                      "DECLARATION_SEMANTIC_PREDICATE_PROMOTION")

    def test_c02_to_editorial_relation(self):
        self.rejected(lambda d: d.graph(C02).add((CC, E.usesConcept, EE)),
                      "CROSS_GRAPH_SEMANTIC_OR_REIFIED_EDGE")

    def test_editorial_to_c02_reified_object(self):
        self.rejected(lambda d: d.graph(ED).add(
            (URIRef("urn:test:assertion"), RDF.object, CC)),
            "CROSS_GRAPH_SEMANTIC_OR_REIFIED_EDGE")

    def test_same_as_injection(self):
        self.rejected(lambda d: d.graph(C02).add((CC, OWL.sameAs, EE)),
                      "SAME_AS_PROHIBITED")

    def test_declared_reference_leak(self):
        self.rejected(lambda d: d.graph(C02).add((RR, RDF.type, D.DeclaredReference)))

    def test_duplicate_hold_value(self):
        self.rejected(lambda d: d.graph(C02).add(
            (CC, E.publicationDecision, Literal("APPROVED"))))

    def test_default_graph_injection(self):
        self.rejected(lambda d: d.default_context.add((EE, RDF.type, E.Entity)),
                      "DEFAULT_GRAPH_NOT_EMPTY")

    def test_unregistered_graph(self):
        self.rejected(lambda d: d.graph(URIRef("urn:test:rogue")).add(
            (RR, RDF.type, D.DeclaredReference)), "NAMED_GRAPH_SCOPE_DRIFT")


if __name__ == "__main__":
    unittest.main(verbosity=2)
