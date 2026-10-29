"""Synthetic boundary/negative tests for non-authoritative reuse classification.

These do not assert a PASS for the actual PR141/145 RDF data.
"""
from __future__ import annotations

from pathlib import Path
import sys
import unittest

from rdflib import Dataset, Literal, RDF, URIRef
from rdflib.namespace import OWL

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import audit_editorial_reuse_crossgraph as t


class ReuseClassificationTests(unittest.TestCase):
    def row(self, path, pointer, kind='concept', payload='one', **fields):
        return {
            'id': 'editorial:concept:synthetic', 'path': path, 'pointer': pointer,
            'kind': kind, 'entityPayloadSha256': payload,
            'sourceAssetId': fields.get('sourceAssetId'),
            'sourceEntityId': fields.get('sourceEntityId'),
            'locator': fields.get('locator'),
            'sourceAssetLocator': fields.get('sourceAssetLocator'),
            'classification': fields.get('classification', 'other-container')
        }

    def test_identical_payload_reuse_is_not_semantic_approval(self):
        rows = [self.row('content/a.json', '/entities/0'),
                self.row('content/b.json', '/entities/1')]
        result = t.classify_occurrences(rows)
        self.assertEqual(result['category'], 'IDENTICAL_ENTITY_PAYLOAD_REUSE')
        self.assertTrue(result['classificationIsNotApproval'])

    def test_kind_conflict_retained(self):
        rows = [self.row('content/a.json', '/entities/0'),
                self.row('content/b.json', '/entities/1', kind='question')]
        self.assertEqual(t.classify_occurrences(rows)['category'],
                         'KIND_CONFLICT_ACROSS_CONTAINERS')

    def test_duplicate_in_one_container_retained(self):
        rows = [self.row('content/a.json', '/entities/0'),
                self.row('content/a.json', '/entities/1')]
        self.assertEqual(t.classify_occurrences(rows)['category'],
                         'DUPLICATE_DECLARATION_IN_ONE_CONTAINER')

    def test_aligned_provenance_is_still_candidate(self):
        rows = [self.row('content/a.json', '/entities/0', payload='A', sourceAssetId='A'),
                self.row('content/b.json', '/entities/0', payload='B', sourceAssetId='A')]
        self.assertEqual(t.classify_occurrences(rows)['category'],
                         'ALIGNED_SOURCE_LOCATORS_REVIEW_REQUIRED')

    def test_unresolved_reuse_not_promoted(self):
        rows = [self.row('content/a.json', '/entities/0', payload='A'),
                self.row('content/b.json', '/entities/0', payload='B')]
        self.assertEqual(t.classify_occurrences(rows)['category'],
                         'UNRESOLVED_REUSE_REVIEW_REQUIRED')

    def test_repeated_pointer_rejected(self):
        rows = [self.row('content/a.json', '/entities/0'),
                self.row('content/a.json', '/entities/0')]
        with self.assertRaisesRegex(ValueError, 'DUPLICATE_CANDIDATE_POINTER'):
            t.classify_occurrences(rows)


class CrossGraphReferenceTests(unittest.TestCase):
    def setUp(self):
        self.ds = Dataset()
        self.editorial = self.ds.graph(t.EDITORIAL_GRAPH)
        self.declared = self.ds.graph(t.DECLARED_GRAPH)
        self.c02 = self.ds.graph(t.C02_GRAPH)
        self.old_q = URIRef('editorial:old:question')
        self.old_c = URIRef('editorial:old:concept')
        self.c02_q = URIRef('editorial:c02:question')
        self.c02_c = URIRef('editorial:c02:concept')
        for node in (self.old_q, self.old_c):
            self.editorial.add((node, RDF.type, t.ENTITY))
            self.declared.add((node, RDF.type, t.ENDPOINT))
        for node in (self.c02_q, self.c02_c):
            self.c02.add((node, RDF.type, t.ENTITY))
        self.editorial.add((self.old_q, URIRef(t.E+'usesConcept'), self.old_c))
        self.c02.add((self.c02_q, URIRef(t.E+'targetsObjective'), self.c02_c))
        self.ref = URIRef(t.D+'reference:synthetic-1')
        self.declared.add((self.ref, RDF.type, t.DECLARATION))
        self.declared.add((self.ref, URIRef(t.D+'source'), self.old_q))
        self.declared.add((self.ref, URIRef(t.D+'target'), self.old_c))
        self.declared.add((self.ref, URIRef(t.D+'declarationType'),
                           Literal('DECLARED_CONCEPT_REFERENCE')))
        self.declared.add((self.ref, URIRef(t.D+'authority'),
                           Literal('NON_AUTHORITATIVE')))

    def check(self):
        return t.audit_graph_references(self.ds, strict_expected_counts=False)

    def test_valid_three_graph_boundary(self):
        report = self.check()
        self.assertEqual(report['namedGraphCount'], 3)
        self.assertEqual(report['declaredReferences'], 1)
        self.assertEqual(report['defaultGraphTriples'], 0)

    def test_cross_graph_semantic_endpoint_rejected(self):
        self.c02.add((self.c02_q, URIRef(t.E+'usesConcept'), self.old_c))
        with self.assertRaisesRegex(ValueError, 'SEMANTIC_ENDPOINT_ESCAPED_OWN_GRAPH'):
            self.check()

    def test_unbound_declared_target_rejected(self):
        self.declared.remove((self.ref, URIRef(t.D+'target'), self.old_c))
        self.declared.add((self.ref, URIRef(t.D+'target'),
                           URIRef('editorial:missing')))
        with self.assertRaisesRegex(ValueError, 'DECLARATION_UNBOUND_ENDPOINT'):
            self.check()

    def test_authority_promotion_rejected(self):
        self.declared.remove((self.ref, URIRef(t.D+'authority'),
                              Literal('NON_AUTHORITATIVE')))
        self.declared.add((self.ref, URIRef(t.D+'authority'), Literal('CANONICAL')))
        with self.assertRaisesRegex(ValueError, 'DECLARATION_AUTHORITY_ESCALATION'):
            self.check()

    def test_undeclared_c02_link_rejected(self):
        self.declared.add((self.c02_q, RDF.type, t.ENDPOINT))
        self.declared.remove((self.ref, URIRef(t.D+'target'), self.old_c))
        self.declared.add((self.ref, URIRef(t.D+'target'), self.c02_q))
        with self.assertRaisesRegex(ValueError, 'DECLARATION_TOUCHED_C02_WITHOUT_CONTRACT'):
            self.check()

    def test_declaration_predicate_promotion_rejected(self):
        self.declared.add((self.old_q, URIRef(t.E+'usesConcept'), self.old_c))
        with self.assertRaisesRegex(ValueError, 'SEMANTIC_PREDICATE_IN_DECLARATION_GRAPH'):
            self.check()

    def test_cross_graph_entity_collision_rejected(self):
        self.c02.add((self.old_q, RDF.type, t.ENTITY))
        with self.assertRaisesRegex(ValueError, 'CROSS_GRAPH_ENTITY_ID_COLLISION'):
            self.check()

    def test_same_as_injection_rejected(self):
        self.c02.add((self.c02_q, OWL.sameAs, self.old_q))
        with self.assertRaisesRegex(ValueError, 'OWL_SAME_AS_INJECTION'):
            self.check()

    def test_default_graph_leak_rejected(self):
        self.ds.default_context.add((self.old_q, RDF.type, t.ENTITY))
        with self.assertRaisesRegex(ValueError, 'DEFAULT_GRAPH_NOT_EMPTY'):
            self.check()


if __name__ == '__main__':
    unittest.main()
