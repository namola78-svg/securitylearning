"""Scoped three-graph isolation and adversarial regressions; read-only."""
from pathlib import Path
import sys
import unittest

from rdflib import Dataset, Graph, RDF, URIRef
from rdflib.compare import isomorphic

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import editorial_rdf_combined as combined
import validate_c02_standards as c02


class ThreeGraphIsolationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        (cls.editorial_ds, cls.declared_ds, _, cls.audit,
         _, _) = combined.build_expected(ROOT)
        cls.editorial_id = combined.EDITORIAL_GRAPH
        cls.declared_id = combined.DECLARED_GRAPH
        cls.c02_id = URIRef(
            "urn:securitylearning:editorial-rdf:c02:" + c02.PACKAGE_HEAD
        )
        package = c02.strict((ROOT / c02.BASE / "learning-package.json").read_bytes())
        c02.package_contract(package)
        hashes = c02.source_hash_audit(ROOT / c02.BASE, package)
        if len(hashes) != 6 or not all(row["matches"] for row in hashes):
            raise AssertionError("C02_SOURCE_HASH_MISMATCH")
        cls.c02_ds = c02.project(package, str(cls.c02_id))
        shapes = Graph().parse(ROOT / c02.PROFILE / "shapes.ttl", format="turtle")
        conforms, _, _, violations = c02.check_dataset(
            cls.c02_ds, str(cls.c02_id), shapes
        )
        if not conforms or violations:
            raise AssertionError("C02_SHACL_FAIL")
        cls.sources = [
            (cls.editorial_id, cls.editorial_ds.graph(cls.editorial_id)),
            (cls.declared_id, cls.declared_ds.graph(cls.declared_id)),
            (cls.c02_id, cls.c02_ds.graph(cls.c02_id)),
        ]
        cls.ids = {identifier for identifier, _ in cls.sources}
        cls.same_as = URIRef("http://www.w3.org/2002/07/owl#sameAs")
        cls.original_entity_ids = {
            str(subject)
            for subject in cls.editorial_ds.graph(cls.editorial_id).subjects(
                RDF.type, combined.E.Entity
            )
        }
        cls.c02_entity_ids = {
            str(subject)
            for subject in cls.c02_ds.graph(cls.c02_id).subjects(
                RDF.type, c02.E.Entity
            )
        }
        if not cls.original_entity_ids or len(cls.c02_entity_ids) != 53:
            raise AssertionError("ENTITY_SCOPE_INCOMPLETE")
        if cls.original_entity_ids & cls.c02_entity_ids:
            raise AssertionError("CROSS_GRAPH_DEFINITION_ID_COLLISION")

    @classmethod
    def fresh(cls):
        dataset = Dataset()
        for identifier, original in cls.sources:
            dest = dataset.graph(identifier)
            for triple in original:
                dest.add(triple)
        return dataset

    @classmethod
    def verify(cls, dataset):
        def require(ok, code):
            if not ok:
                raise ValueError(code)

        require(len(dataset.default_context) == 0, "DEFAULT_GRAPH_INJECTION")
        require(
            {g.identifier for g in dataset.contexts() if len(g)} == cls.ids,
            "GRAPH_SCOPE_CHANGED",
        )
        for identifier, _ in cls.sources:
            require(
                not list(dataset.graph(identifier).triples((None, cls.same_as, None))),
                "SAME_AS_INJECTION",
            )
        dgraph = dataset.graph(cls.declared_id)
        for predicate in (combined.E.usesConcept, combined.E.targetsObjective):
            require(
                not list(dgraph.triples((None, predicate, None))),
                "DECLARATION_PROMOTED_TO_EDITORIAL",
            )
        cgraph = dataset.graph(cls.c02_id)
        require(
            not list(cgraph.subjects(RDF.type, combined.D.DeclaredReference)),
            "DECLARATION_LEAKED_TO_C02",
        )
        actual_ed = {
            str(subject) for subject in dataset.graph(cls.editorial_id).subjects(
                RDF.type, combined.E.Entity
            )
        }
        actual_c02 = {
            str(subject) for subject in cgraph.subjects(RDF.type, c02.E.Entity)
        }
        require(
            not (actual_ed & actual_c02),
            "CROSS_GRAPH_DEFINITION_ID_COLLISION",
        )
        for identifier, expected in cls.sources:
            require(
                isomorphic(dataset.graph(identifier), expected),
                "GRAPH_CONTENT_CHANGED:" + str(identifier),
            )
        require(
            combined._query_declarations(dataset)
            == combined._expected_query_rows(cls.audit),
            "DECLARATION_QUERY_DRIFT",
        )

    def rejected(self, mutation, code):
        ds = self.fresh()
        mutation(ds)
        with self.assertRaisesRegex(ValueError, code):
            self.verify(ds)

    def test_baseline(self):
        self.verify(self.fresh())

    def test_default_graph_injection(self):
        def mutate(ds):
            ds.default_context.add(
                (URIRef("urn:test:default"), RDF.type, URIRef("urn:test:type"))
            )
        self.rejected(mutate, "DEFAULT_GRAPH_INJECTION")

    def test_unregistered_graph(self):
        def mutate(ds):
            ds.graph(URIRef("urn:test:unregistered")).add(
                (URIRef("urn:test:subject"), RDF.type, URIRef("urn:test:type"))
            )
        self.rejected(mutate, "GRAPH_SCOPE_CHANGED")

    def test_declaration_leak_to_c02(self):
        def mutate(ds):
            subject = next(self.declared_ds.graph(self.declared_id).subjects(
                RDF.type, combined.D.DeclaredReference
            ))
            ds.graph(self.c02_id).add(
                (subject, RDF.type, combined.D.DeclaredReference)
            )
        self.rejected(mutate, "DECLARATION_LEAKED_TO_C02")

    def test_same_as_injection(self):
        def mutate(ds):
            ids = sorted(self.c02_entity_ids)
            ds.graph(self.c02_id).add(
                (URIRef(ids[0]), self.same_as, URIRef(ids[1]))
            )
        self.rejected(mutate, "SAME_AS_INJECTION")

    def test_missing_declared_reference(self):
        def mutate(ds):
            subject = next(self.declared_ds.graph(self.declared_id).subjects(
                RDF.type, combined.D.DeclaredReference
            ))
            ds.graph(self.declared_id).remove(
                (subject, RDF.type, combined.D.DeclaredReference)
            )
        self.rejected(mutate, "GRAPH_CONTENT_CHANGED")

    def test_c02_relation_moved_to_declarations(self):
        def mutate(ds):
            triple = next(self.c02_ds.graph(self.c02_id).triples(
                (None, c02.E.targetsObjective, None)
            ))
            ds.graph(self.c02_id).remove(triple)
            ds.graph(self.declared_id).add(triple)
        self.rejected(mutate, "DECLARATION_PROMOTED_TO_EDITORIAL")

    def test_cross_graph_definition_injection(self):
        def mutate(ds):
            subject = URIRef(sorted(self.original_entity_ids)[0])
            ds.graph(self.c02_id).add((subject, RDF.type, c02.E.Entity))
        self.rejected(mutate, "CROSS_GRAPH_DEFINITION_ID_COLLISION")


if __name__ == "__main__":
    unittest.main(verbosity=2)
