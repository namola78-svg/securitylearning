"""Negative source-integrity regressions for the supplemental RDF extension."""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import editorial_rdf as base
import editorial_rdf_supplemental as ext
from rdflib import Graph


class SupplementalRdfTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract, cls.base_docs, _ = base.load_sources(ROOT)
        cls.manifest, cls.docs, cls.manifest_sha = ext.read_manifest(ROOT)

    def copied(self):
        return copy.deepcopy(self.docs)

    def inspect(self, docs):
        return ext.inspect_sources(self.contract, self.base_docs, self.manifest, docs)

    def test_counts_references_and_existing_reference_only_promotion(self):
        nodes, relations, audit = self.inspect(self.copied())
        self.assertEqual(len(relations), 1176)
        self.assertEqual(len(audit['joinPreservedIds']), 22)
        self.assertEqual(audit['joinDeclaredReferences'], 33)
        self.assertEqual(len(audit['workbookReferencedIds']), 22)
        self.assertEqual(audit['workbookRdfRelationsAdded'], 0)
        self.assertEqual(len(audit['promotedReferenceOnlyIds']), 1)

    def test_duplicate_primary_id_is_rejected(self):
        docs = self.copied()
        docs[ext.SELECT]['entities'][0]['id'] = 'editorial:concept:6ce5ba0e-9cbe-513f-a4ae-2ad40e13f4e2'
        with self.assertRaisesRegex(ValueError, 'DUPLICATE_SOURCE_ID'):
            self.inspect(docs)

    def test_dangling_relation_endpoint_is_rejected(self):
        docs = self.copied()
        docs[ext.SELECT]['relations'][0]['target'] = 'editorial:concept:missing'
        with self.assertRaisesRegex(ValueError, 'DANGLING_REFERENCE'):
            self.inspect(docs)

    def test_reversed_concept_relation_is_rejected_by_domain_contract(self):
        docs = self.copied()
        edge = next(row for row in docs[ext.SELECT]['relations'] if row['predicate'] == 'usesConcept')
        edge['source'], edge['target'] = edge['target'], edge['source']
        with self.assertRaisesRegex(ValueError, 'RELATION_DOMAIN|RELATION_RANGE'):
            self.inspect(docs)

    def test_join_reference_direction_must_match_original_json_pointer(self):
        docs = self.copied()
        row = docs[ext.JOIN]['projectedReferences'][0]
        row['source'], row['target'] = row['target'], row['source']
        with self.assertRaisesRegex(ValueError, 'JOIN_REFERENCE_POINTER_MISMATCH'):
            self.inspect(docs)

    def test_workbook_must_resolve_to_existing_editorial_ids(self):
        docs = self.copied()
        docs[ext.WORKBOOK]['sections'][0]['questionId'] = 'editorial:question:missing'
        with self.assertRaisesRegex(ValueError, 'WORKBOOK_DANGLING_REFERENCE'):
            self.inspect(docs)

    def test_entity_provenance_mutation_is_rejected(self):
        entity = self.docs[ext.SELECT]['entities'][0]
        graph = Graph()
        base.add_entity(graph, self.contract, entity, ext.SELECT, '/entities/0', entity)
        ext.verify_entity_provenance(graph, entity, ext.SELECT, '/entities/0')
        graph.set((base.URIRef(entity['id']), base.E.sourcePointer, base.Literal('/entities/999')))
        with self.assertRaisesRegex(ValueError, 'ENTITY_PROVENANCE_DRIFT'):
            ext.verify_entity_provenance(graph, entity, ext.SELECT, '/entities/0')


if __name__ == '__main__':
    unittest.main()
