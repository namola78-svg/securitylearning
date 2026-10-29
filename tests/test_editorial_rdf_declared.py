"""Execute independent SHACL mutations against source-bound declaration metadata."""
import copy
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

from rdflib import Dataset, Literal, RDF, URIRef

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import editorial_rdf as base
import editorial_rdf_declared as declared

D, SH = declared.D, declared.SH


class DeclaredRdfTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = declared.load_sources(ROOT)
        cls.rows, cls.audit = declared.expected_metadata(cls.docs)
        cls.shapes = declared.compile_shapes(cls.rows, ROOT)
        cls.references = [node for node, props in cls.rows.items() if props[RDF.type] == D.DeclaredReference]
        cls.first = cls.references[0]
        cls.results = []

    @classmethod
    def tearDownClass(cls):
        evidence = os.environ.get('SECURITYLEARNING_DECLARED_TEST_EVIDENCE')
        if evidence:
            output = Path(evidence).resolve()
            if output.is_relative_to(ROOT) or output.exists():
                raise ValueError('EVIDENCE_MUST_BE_NEW_AND_OUTSIDE_REPOSITORY')
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(json.dumps(cls.results, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    def candidate(self):
        ds = declared.project(self.rows)
        return ds, ds.graph(declared.GRAPH)

    def rejected(self, dataset):
        conforms, report, _ = declared.check_dataset(dataset, self.shapes)
        self.assertFalse(conforms)
        results = list(report.subjects(RDF.type, SH.ValidationResult))
        self.assertTrue(results)
        self.results.append({'test': self.id(), 'mechanism': 'SHACL', 'conforms': False,
                             'violations': [{key: str(report.value(n, SH[key]) or '')
                                             for key in ['focusNode', 'sourceShape', 'resultMessage',
                                                         'sourceConstraintComponent']} for n in results]})
        return report

    def changed(self, predicate, value):
        ds, graph = self.candidate()
        graph.set((self.first, predicate, value))
        self.rejected(ds)

    def test_valid_metadata_counts_and_no_editorial_assertions(self):
        ds, graph = self.candidate()
        self.assertTrue(declared.check_dataset(ds, self.shapes)[0])
        self.assertEqual(len(self.references), 33)
        self.assertEqual(len(list(graph.subjects(RDF.type, D.EndpointDescription))), 22)
        self.assertEqual(sum(row['predicate'] == 'DECLARED_QUERY_REFERENCE' for row in self.audit), 9)
        self.assertFalse(list(graph.subjects(RDF.type, base.E.Assertion)))
        self.assertFalse(any(str(p).startswith(str(base.E)) for _, p, _ in graph))
        self.assertFalse(list(graph.triples((None, RDF.predicate, None))))
        self.results.append({'test': self.id(), 'mechanism': 'SHACL', 'conforms': True})

    def test_query_codes_resolve_to_exact_preserved_ids(self):
        for row in self.audit:
            if row['predicate'] == 'DECLARED_QUERY_REFERENCE':
                target = self.rows[URIRef(row['target'])]
                original = base.pointer(self.docs[declared.VALUES], str(target[D.snapshotPointer]))
                self.assertEqual(original['code'], row['originalValue'])
                self.assertEqual(original['id'], row['target'])
        self.results.append({'test': self.id(), 'mechanism': 'source resolution', 'status': 'PASS'})

    def test_unknown_declaration_type(self):
        self.changed(D.declarationType, Literal('usesConcept'))

    def test_reversed_direction(self):
        ds, graph = self.candidate()
        source, target = graph.value(self.first, D.source), graph.value(self.first, D.target)
        graph.set((self.first, D.source, target))
        graph.set((self.first, D.target, source))
        self.rejected(ds)

    def test_wrong_target_of_same_kind(self):
        self.changed(D.target, URIRef(self.audit[5]['target']))

    def test_query_target_is_another_real_query(self):
        ds, graph = self.candidate()
        queries = [r for r in self.audit if r['predicate'] == 'DECLARED_QUERY_REFERENCE']
        graph.set((URIRef(queries[0]['rdfResource']), D.target, URIRef(queries[1]['target'])))
        self.rejected(ds)

    def test_missing_endpoint_description(self):
        ds, graph = self.candidate()
        graph.remove((graph.value(self.first, D.target), None, None))
        self.rejected(ds)

    def test_missing_reference_target(self):
        ds, graph = self.candidate()
        graph.remove((self.first, D.target, None))
        self.rejected(ds)

    def test_missing_entire_reference(self):
        ds, graph = self.candidate()
        graph.remove((self.first, None, None))
        self.rejected(ds)

    def test_removed_reference_type_does_not_evade_targeting(self):
        ds, graph = self.candidate()
        graph.remove((self.first, RDF.type, None))
        self.rejected(ds)

    def test_endpoint_id_forgery(self):
        ds, graph = self.candidate()
        graph.set((graph.value(self.first, D.target), D.id, Literal('editorial:objective:forged')))
        self.rejected(ds)

    def test_reference_resource_id_forgery(self):
        ds, graph = self.candidate()
        for _, predicate, value in list(graph.triples((self.first, None, None))):
            graph.add((D.forged, predicate, value))
        graph.remove((self.first, None, None))
        self.rejected(ds)

    def test_original_pointer_forgery(self):
        self.changed(D.originalPointer, Literal('/sqlJoinLab/questions/5/objectiveIds/0'))

    def test_projection_row_pointer_forgery(self):
        self.changed(D.rowPointer, Literal('/projectedReferences/32'))

    def test_snapshot_pointer_forgery(self):
        self.changed(D.snapshotPointer, Literal('/records/0/value/questions/5/objectiveIds/0'))

    def test_source_path_forgery(self):
        self.changed(D.sourcePath, Literal('another-source.json'))

    def test_source_head_forgery(self):
        self.changed(D.sourceHead, Literal('0' * 40))

    def test_source_file_hash_forgery(self):
        self.changed(D.sourceFileSha256, Literal('0' * 64))

    def test_source_value_hash_forgery(self):
        self.changed(D.sourceValueSha256, Literal('0' * 64))

    def test_consistent_claim_and_hash_forgery(self):
        ds, graph = self.candidate()
        row = copy.deepcopy(self.audit[0])
        row['target'] = self.audit[5]['target']
        graph.set((self.first, D.target, URIRef(row['target'])))
        forged = {key: row[key] for key in self.docs[declared.PROJECTION]['projectedReferences'][0]}
        graph.set((self.first, D.sourceValueSha256, Literal(base.digest(base.canonical(forged).encode()))))
        self.rejected(ds)

    def test_original_query_code_forgery(self):
        ds, graph = self.candidate()
        query = next(row for row in self.audit if row['predicate'] == 'DECLARED_QUERY_REFERENCE')
        graph.set((URIRef(query['rdfResource']), D.originalValue, Literal('J99')))
        self.rejected(ds)

    def test_duplicate_reference_resource(self):
        ds, graph = self.candidate()
        for _, predicate, value in list(graph.triples((self.first, None, None))):
            graph.add((D.duplicate, predicate, value))
        report = self.rejected(ds)
        self.assertTrue(any('DUPLICATE_DECLARED_REFERENCE' in str(v)
                            for v in report.objects(None, SH.resultMessage)))

    def test_multiple_targets(self):
        ds, graph = self.candidate()
        graph.add((self.first, D.target, URIRef(self.audit[5]['target'])))
        self.rejected(ds)

    def test_approval_escalation(self):
        self.changed(D.semanticApproval, Literal(True))

    def test_proposed_state_escalation(self):
        self.changed(D.projectionState, Literal('APPROVED'))

    def test_canonical_relation_id_injection(self):
        self.changed(D.canonicalRelationId, URIRef('urn:canonical:relation:forged'))

    def test_editorial_relation_injection(self):
        ds, graph = self.candidate()
        graph.add((graph.value(self.first, D.source), base.E.targetsObjective,
                   graph.value(self.first, D.target)))
        self.rejected(ds)

    def test_reified_semantic_statement_injection(self):
        ds, graph = self.candidate()
        graph.add((self.first, RDF.type, RDF.Statement))
        graph.add((self.first, RDF.predicate, base.E.usesConcept))
        self.rejected(ds)

    def test_unknown_subject_using_only_unknown_predicate(self):
        ds, graph = self.candidate()
        graph.add((URIRef('urn:rogue'), URIRef('urn:unknown:predicate'), Literal('injected')))
        self.rejected(ds)

    def test_publication_escalation(self):
        ds, graph = self.candidate()
        graph.set((D.projection, D.publishable, Literal(True)))
        self.rejected(ds)

    def test_learner_evidence_write_escalation(self):
        ds, graph = self.candidate()
        graph.set((D.projection, D.learnerEvidenceWrites, Literal(1)))
        self.rejected(ds)

    def test_unexpected_named_graph(self):
        ds, _ = self.candidate()
        ds.graph(URIRef('urn:wrong-graph')).add((D.projection, RDF.type, D.Projection))
        with self.assertRaisesRegex(ValueError, 'UNEXPECTED_NAMED_GRAPH'):
            declared.check_dataset(ds, self.shapes)
        self.results.append({'test': self.id(), 'mechanism': 'dataset scope', 'status': 'REJECTED'})

    def test_default_graph_injection(self):
        ds, _ = self.candidate()
        ds.default_context.add((D.projection, RDF.type, D.Projection))
        with self.assertRaisesRegex(ValueError, 'DEFAULT_GRAPH_NOT_EMPTY'):
            declared.check_dataset(ds, self.shapes)
        self.results.append({'test': self.id(), 'mechanism': 'dataset scope', 'status': 'REJECTED'})

    def test_duplicate_source_occurrence_before_rdf_set_collapse(self):
        docs = copy.deepcopy(self.docs)
        docs[declared.PROJECTION]['projectedReferences'][1] = copy.deepcopy(docs[declared.PROJECTION]['projectedReferences'][0])
        with self.assertRaisesRegex(ValueError, 'DUPLICATE_DECLARED_REFERENCE'):
            declared.inspect_sources(docs)
        self.results.append({'test': self.id(), 'mechanism': 'source preflight', 'status': 'REJECTED'})

    def test_source_query_target_must_match_exact_original_code(self):
        docs = copy.deepcopy(self.docs)
        query = next(r for r in docs[declared.PROJECTION]['projectedReferences']
                     if r['predicate'] == 'DECLARED_QUERY_REFERENCE')
        query['target'] = docs[declared.VALUES]['records'][0]['value']['queryCases'][5]['id']
        with self.assertRaisesRegex(ValueError, 'DECLARED_DIRECTION_POINTER_OR_TARGET'):
            declared.inspect_sources(docs)
        self.results.append({'test': self.id(), 'mechanism': 'source preflight', 'status': 'REJECTED'})

    def test_source_byte_tampering(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for path in declared.PINS:
                dest = root / path
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes((ROOT / path).read_bytes() + b' ')
            with self.assertRaisesRegex(ValueError, 'DECLARED_SOURCE_CHANGED'):
                declared.load_sources(root)
        self.results.append({'test': self.id(), 'mechanism': 'pinned source bytes', 'status': 'REJECTED'})


if __name__ == '__main__':
    unittest.main()
