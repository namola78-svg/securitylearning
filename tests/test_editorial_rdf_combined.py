"""Positive and adversarial tests for the separate-graph co-query contract."""
import copy
import json
import os
from pathlib import Path
import sys
import unittest

from rdflib import Dataset, Literal, RDF, URIRef

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import editorial_rdf as base
import editorial_rdf_combined as combined
import editorial_rdf_declared as declared


class CombinedRdfTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        evidence_input = os.environ.get('SECURITYLEARNING_COMBINED_EXPECTED_NQUADS')
        if evidence_input:
            cls.dataset = Dataset()
            cls.dataset.parse(data=Path(evidence_input).read_text(encoding='utf-8'), format='nquads')
            cls.editorial_graph = cls.dataset.graph(combined.EDITORIAL_GRAPH)
            cls.declaration_graph = cls.dataset.graph(combined.DECLARED_GRAPH)
            cls.audit = declared.expected_metadata(declared.load_sources())[1]
            cls.declaration_docs = declared.load_sources()
        else:
            (cls.editorial_ds, cls.declaration_ds, cls.rows, cls.audit,
             cls.editorial_report, cls.declaration_docs) = combined.build_expected(ROOT)
            cls.editorial_graph = cls.editorial_ds.graph(combined.EDITORIAL_GRAPH)
            cls.declaration_graph = cls.declaration_ds.graph(combined.DECLARED_GRAPH)
            cls.dataset = combined._combine(cls.editorial_ds, cls.declaration_ds)
        cls.results = []

    @classmethod
    def tearDownClass(cls):
        output = os.environ.get('SECURITYLEARNING_COMBINED_TEST_EVIDENCE')
        if output:
            path = Path(output).resolve()
            if path.is_relative_to(ROOT) or path.exists():
                raise ValueError('EVIDENCE_MUST_BE_NEW_AND_OUTSIDE_REPOSITORY')
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(cls.results, ensure_ascii=False, indent=2) + '\n',
                            encoding='utf-8')

    def candidate(self):
        ds = Dataset()
        for source, graph_id in ((self.editorial_graph, combined.EDITORIAL_GRAPH),
                                 (self.declaration_graph, combined.DECLARED_GRAPH)):
            target = ds.graph(graph_id)
            for triple in source:
                target.add(triple)
        return ds

    def rejected(self, ds, code):
        with self.assertRaisesRegex(ValueError, code):
            combined.check_combined(ds, self.editorial_graph, self.declaration_graph, self.audit)
        self.results.append({'test': self.id(), 'expectedRejection': code, 'status': 'PASS'})

    def test_explicit_graph_queries_return_33_original_references(self):
        result = combined.check_combined(self.dataset, self.editorial_graph,
                                         self.declaration_graph, self.audit)
        self.assertEqual(len(result['declarationRows']), 33)
        self.assertEqual(result['declarationTypeCounts'], {
            'DECLARED_OBJECTIVE_REFERENCE': 6,
            'DECLARED_CONCEPT_REFERENCE': 18,
            'DECLARED_QUERY_REFERENCE': 9,
        })
        self.assertEqual(len(list(self.dataset.query(combined.WRONG_GRAPH_QUERY))), 0)
        self.assertEqual(len(self.dataset.default_context), 0)
        self.assertEqual(combined._graph_names(self.dataset),
                         {combined.EDITORIAL_GRAPH, combined.DECLARED_GRAPH})
        self.results.append({'test': self.id(), 'status': 'PASS', 'rows': 33,
                             'mechanism': 'explicit GRAPH clauses'})

    def test_missing_reference_is_rejected(self):
        ds = self.candidate()
        reference = next(ds.graph(combined.DECLARED_GRAPH).subjects(
            RDF.type, combined.D.DeclaredReference))
        ds.graph(combined.DECLARED_GRAPH).remove((reference, None, None))
        self.rejected(ds, 'DECLARATION_GRAPH_CHANGED')

    def test_wrong_graph_access_is_rejected(self):
        ds = self.candidate()
        declaration = ds.graph(combined.DECLARED_GRAPH)
        editorial = ds.graph(combined.EDITORIAL_GRAPH)
        reference = next(declaration.subjects(RDF.type, combined.D.DeclaredReference))
        for triple in list(declaration.triples((reference, None, None))):
            declaration.remove(triple)
            editorial.add(triple)
        self.rejected(ds, 'EDITORIAL_GRAPH_CHANGED|DECLARATION_GRAPH_CHANGED')

    def test_wrong_named_graph_and_merged_graph_are_rejected(self):
        ds = Dataset()
        ds.graph(combined.EDITORIAL_GRAPH)
        merged = ds.graph(URIRef('urn:securitylearning:combined:union'))
        for source in (self.editorial_graph, self.declaration_graph):
            for triple in source:
                merged.add(triple)
        self.rejected(ds, 'COMBINED_NAMED_GRAPH_SCOPE_MISMATCH')

    def test_default_graph_injection_is_rejected(self):
        ds = self.candidate()
        ds.default_context.add((combined.D.projection, RDF.type, combined.D.Projection))
        self.rejected(ds, 'DEFAULT_GRAPH_NOT_EMPTY')

    def test_relation_type_confusion_is_rejected(self):
        ds = self.candidate()
        graph = ds.graph(combined.DECLARED_GRAPH)
        reference = next(graph.subjects(RDF.type, combined.D.DeclaredReference))
        graph.set((reference, combined.D.declarationType, Literal('usesConcept')))
        self.rejected(ds, 'DECLARATION_GRAPH_CHANGED|DECLARATION_QUERY_SOURCE_MISMATCH')

    def test_semantic_relation_generation_is_rejected(self):
        ds = self.candidate()
        graph = ds.graph(combined.EDITORIAL_GRAPH)
        row = self.audit[0]
        graph.add((URIRef(row['source']), combined.E.usesConcept, URIRef(row['target'])))
        self.rejected(ds, 'EDITORIAL_GRAPH_CHANGED')

    def test_same_as_injection_is_rejected(self):
        ds = self.candidate()
        graph = ds.graph(combined.DECLARED_GRAPH)
        row = self.audit[0]
        graph.add((URIRef(row['source']), combined.OWL.sameAs, URIRef(row['target'])))
        self.rejected(ds, 'DECLARATION_GRAPH_CHANGED|SAME_AS_INJECTION')

    def test_source_target_and_provenance_match_original_json(self):
        rows = combined._query_declarations(self.dataset)
        expected = combined._expected_query_rows(self.audit)
        self.assertEqual(rows, expected)
        projection = self.declaration_docs[declared.PROJECTION]
        for row in rows:
            index = int(row['rowPointer'].rsplit('/', 1)[1])
            original = projection['projectedReferences'][index]
            self.assertEqual(row['source'], original['source'])
            self.assertEqual(row['target'], original['target'])
            self.assertEqual(row['declarationType'], original['predicate'])
            self.assertEqual(row['originalPointer'], original['sourcePointer'])
            self.assertEqual(row['projectionState'], original['projectionState'])
            self.assertFalse(row['semanticApproval'])
            self.assertTrue(row['canonicalRelationIdIsNull'])
        self.results.append({'test': self.id(), 'status': 'PASS', 'jsonRowsCompared': 33,
                             'fields': 18})


if __name__ == '__main__':
    unittest.main(verbosity=2)
