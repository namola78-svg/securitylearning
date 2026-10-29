"""Focused cross-graph policy regressions; full source projection is tested separately."""
import sys
from pathlib import Path
import unittest
from rdflib import Dataset, Literal, RDF, URIRef

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from three_graph_cross_semantic import D, E, OWL_SAME_AS, verify_cross_graph

ED = URIRef("urn:test:editorial")
DECL = URIRef("urn:test:declarations")
C02 = URIRef("urn:test:c02")
EE = URIRef("editorial:test:e1")
CC = URIRef("editorial:test:c1")
RR = URIRef("urn:test:reference:1")


def fixture():
    ds = Dataset()
    ds.graph(ED).add((EE, RDF.type, E.Entity))
    ds.graph(C02).add((CC, RDF.type, E.Entity))
    graph = ds.graph(DECL)
    graph.add((RR, RDF.type, D.DeclaredReference))
    graph.add((RR, D.authority, Literal("NON_AUTHORITATIVE")))
    graph.add((RR, D.semanticApproval, Literal(False)))
    graph.add((RR, D.canonicalRelationIdIsNull, Literal(True)))
    return ds


def check(ds):
    return verify_cross_graph(ds, ED, DECL, C02,
                              expected_declarations=1, expected_c02_entities=1)


class CrossSemanticPolicyTests(unittest.TestCase):
    def rejected(self, mutation, error):
        ds = fixture()
        mutation(ds)
        with self.assertRaisesRegex(ValueError, error):
            check(ds)

    def test_baseline(self):
        self.assertEqual(check(fixture())["status"], "PASS_SCOPED")

    def test_collision(self):
        self.rejected(lambda ds: ds.graph(C02).add((EE, RDF.type, E.Entity)),
                      "CROSS_GRAPH_DEFINITION_COLLISION")

    def test_cross_graph_subject_ownership(self):
        self.rejected(lambda ds: ds.graph(C02).add((EE, E.reviewState, Literal("PROPOSED"))),
                      "CROSS_GRAPH_SUBJECT_OWNERSHIP")

    def test_cross_graph_semantic_relation(self):
        self.rejected(lambda ds: ds.graph(C02).add((CC, E.usesConcept, EE)),
                      "C02_RELATION_CROSSES_EDITORIAL")

    def test_declaration_semantic_promotion(self):
        self.rejected(lambda ds: ds.graph(DECL).add((RR, E.targetsObjective, CC)),
                      "DECLARATION_SEMANTIC_PREDICATE_PROMOTION")

    def test_declared_reference_leak(self):
        self.rejected(lambda ds: ds.graph(C02).add((RR, RDF.type, D.DeclaredReference)),
                      "DECLARATION_RESOURCE_LEAK")

    def test_same_as(self):
        self.rejected(lambda ds: ds.graph(C02).add((CC, OWL_SAME_AS, EE)),
                      "SAME_AS_PROHIBITED")

    def test_publication_promotion(self):
        self.rejected(lambda ds: ds.graph(C02).add((CC, E.publishable, Literal(True))),
                      "AUTHORITY_OR_PUBLICATION_ESCALATION")

    def test_canonical_write_promotion(self):
        self.rejected(lambda ds: ds.graph(ED).add((EE, E.canonicalWrites, Literal(1))),
                      "AUTHORITY_OR_PUBLICATION_ESCALATION")

    def test_declaration_authority(self):
        self.rejected(lambda ds: ds.graph(DECL).set((RR, D.authority, Literal("AUTHORITATIVE"))),
                      "DECLARATION_AUTHORITY_ESCALATION")

    def test_declaration_semantic_approval(self):
        self.rejected(lambda ds: ds.graph(DECL).set((RR, D.semanticApproval, Literal(True))),
                      "DECLARATION_SEMANTIC_APPROVAL_ESCALATION")

    def test_declaration_canonical_promotion(self):
        self.rejected(lambda ds: ds.graph(DECL).set((RR, D.canonicalRelationIdIsNull, Literal(False))),
                      "DECLARATION_CANONICAL_PROMOTION")

    def test_missing_declared_reference(self):
        self.rejected(lambda ds: ds.graph(DECL).remove((RR, RDF.type, D.DeclaredReference)),
                      "DECLARATION_COUNT_DRIFT")

    def test_default_graph_injection(self):
        self.rejected(lambda ds: ds.default_context.add((EE, RDF.type, E.Entity)),
                      "DEFAULT_GRAPH_NOT_EMPTY")

    def test_extra_graph(self):
        self.rejected(lambda ds: ds.graph(URIRef("urn:test:extra")).add((EE, RDF.type, E.Entity)),
                      "NAMED_GRAPH_SCOPE_DRIFT")


if __name__ == "__main__":
    unittest.main(verbosity=2)
