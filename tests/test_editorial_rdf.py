"""Source preflight plus independent synthetic RDF mutations; no JSON Schema engine."""
import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import editorial_rdf as m
from rdflib import Dataset, Graph, Literal, RDF, SKOS, URIRef, OWL

E = m.E


class EditorialRdfTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract, cls.docs, cls.manifest = m.load_sources(ROOT)
        cls.shapes = Graph().parse(ROOT/m.PROFILE/'shapes.ttl', format='turtle')
        cls.raw = (ROOT/m.PROFILE/'valid-synthetic.nq').read_bytes()

    def setUp(self):
        self.ds = Dataset()
        self.ds.parse(data=self.raw, format='nquads')
        self.g = self.ds.graph(URIRef(self.contract['namedGraph']))
        self.nodes = {str(self.g.value(n, E.kind)): n for n in self.g.subjects(RDF.type, E.Entity)}

    def check(self, expected=False, message=None):
        conforms, report, txt, violations = m.check_dataset(self.ds, self.contract, self.shapes)
        folder = os.environ.get('SECURITYLEARNING_RDF_TEST_EVIDENCE')
        if folder:
            out = Path(folder)/self._testMethodName
            out.mkdir(parents=True, exist_ok=False)
            raw = m.nquads(self.ds)
            (out/'input.nq').write_bytes(raw)
            report.serialize(destination=str(out/'report.ttl'), format='turtle')
            (out/'result.json').write_text(json.dumps({'expectedConforms': expected,
                'actualConforms': conforms, 'inputSha256': m.digest(raw), 'violations': violations}, indent=2)+'\n')
        self.assertEqual(conforms, expected, txt)
        if message:
            self.assertTrue(any(message in v['message'] for v in violations), violations)

    def edge(self, pred):
        s, p, o = next(self.g.triples((None, E[pred], None)))
        a = next(a for a in self.g.subjects(RDF.predicate, p) if self.g.value(a, RDF.subject) == s and self.g.value(a, RDF.object) == o)
        return s, p, o, a

    def replace_edge(self, pred, source=None, target=None):
        s, p, o, a = self.edge(pred)
        ns, no = source or s, target or o
        self.g.remove((s, p, o));self.g.add((ns, p, no))
        self.g.set((a, RDF.subject, ns));self.g.set((a, RDF.object, no))

    def test_valid_synthetic_graph(self):
        self.check(True)

    def test_source_export_is_deterministic_and_preserves_ids_edges(self):
        before = {r['path']: (ROOT/r['path']).read_bytes() for r in self.manifest['files']}
        with patch.dict(sys.modules, {'jsonschema': None, 'referencing': None}):
            ds, counts = m.project(self.contract, self.docs)
            self.assertEqual(m.nquads(ds), m.nquads(m.project(self.contract, self.docs)[0]))
        self.assertEqual((counts['primaryEntities'], counts['referenceOnlyEntities'], counts['internalRelations'], counts['assertions']), (288,3,941,945))
        graph = ds.graph(URIRef(self.contract['namedGraph']))
        for path in self.contract['packagePaths']:
            d = self.docs[path]
            for n in d['entities']:
                self.assertEqual(graph.value(URIRef(n['id']), E.kind), Literal(n['kind']))
            for e in d['relations']:
                self.assertIn((URIRef(e['source']), E[e['predicate']], URIRef(e['target'])), graph)
        self.assertFalse(list(graph.triples((None, OWL.sameAs, None))))
        self.assertEqual(before, {p: (ROOT/p).read_bytes() for p in before})

    def test_wrong_domain(self):
        self.replace_edge('usesConcept', source=self.nodes['objective'])
        # Objective usesConcept is allowed in TA07/TD07. Explanation is never an
        # assessment question for hasExplanation, so use that predicate instead.
        self.replace_edge('hasExplanation', source=self.nodes['concept'])
        self.check()

    def test_wrong_range(self):
        self.replace_edge('targetsObjective', target=self.nodes['concept'])
        self.check(message='RANGE_targetsObjective')

    def test_reversed_direction(self):
        s,p,o,a = self.edge('usesConcept')
        self.replace_edge('usesConcept', source=o, target=s)
        self.check()

    def test_missing_reference(self):
        self.replace_edge('usesConcept', target=URIRef('editorial:concept:00000000-0000-5000-8000-999999999999'))
        self.check(message='RANGE_usesConcept')

    def test_duplicate_rdf_id(self):
        self.g.add((URIRef('urn:fixture:duplicate'), E.id, Literal(str(self.nodes['concept']))))
        self.check(message='DUPLICATE_ID')

    def test_missing_id(self):
        self.g.remove((self.nodes['concept'], E.id, None))
        self.check(message='ENTITY_ID')

    def test_wrong_node_type(self):
        n = self.nodes['objective'];self.g.remove((n,RDF.type,E.Objective));self.g.add((n,RDF.type,E.Concept))
        self.check(message='NODE_KIND_CONCEPT')

    def test_missing_declared_class(self):
        self.g.remove((self.nodes['question'], RDF.type, E.Question))
        self.check()

    def test_missing_language_tag(self):
        self.g.set((self.nodes['concept'], SKOS.prefLabel, Literal('합성')))
        self.check(message='LABEL_LANGUAGE')

    def test_missing_provenance(self):
        self.g.remove((self.nodes['concept'], E.sourceValueSha256, None))
        self.check(message='SOURCE_VALUE_HASH')

    def test_missing_explanation(self):
        s,p,o,a = self.edge('hasExplanation');self.g.remove((s,p,o));self.g.remove((a,None,None))
        self.check(message='QUESTION_EXPLANATION_REQUIRED')

    def test_missing_objective_path(self):
        s,p,o,a=self.edge('targetsObjective');self.g.remove((s,p,o));self.g.remove((a,None,None))
        self.check(message='QUESTION_OBJECTIVE_REQUIRED')

    def test_missing_concept_path(self):
        s,p,o,a=self.edge('usesConcept');self.g.remove((s,p,o));self.g.remove((a,None,None))
        self.check(message='QUESTION_CONCEPT_REQUIRED')

    def test_duplicate_assertion(self):
        a=self.edge('usesConcept')[3]
        for p,o in list(self.g.predicate_objects(a)):
            self.g.add((E['fixture-duplicate-assertion'],p,o))
        self.check(message='DUPLICATE_ASSERTION')

    def test_reified_assertion_without_edge(self):
        s,p,o,a=self.edge('usesConcept');self.g.remove((s,p,o))
        self.check(message='ASSERTION_EDGE_MISMATCH')

    def test_direct_edge_without_assertion(self):
        a=self.edge('usesConcept')[3];self.g.remove((a,None,None))
        self.check(message='UNREIFIED_EDGE')

    def test_reified_identity_promotion(self):
        a=self.edge('usesConcept')[3];self.g.set((a,RDF.predicate,OWL.sameAs))
        self.check(message='ASSERTION_PREDICATE')

    def test_unapproved_publication(self):
        self.g.set((E.projection,E.publishable,Literal(True)))
        self.check(message='PUBLICATION_HOLD')

    def test_unapproved_rights(self):
        self.g.set((self.nodes['question'],E.rightsStatus,Literal('AUTHORIZED')))
        self.check(message='RIGHTS_HOLD')

    def test_canonical_id_claim(self):
        self.g.add((self.nodes['concept'],E.canonicalId,Literal('concept:invented')))
        self.check(message='CANONICAL_HOLD')

    def test_canonical_approval_claim(self):
        self.g.set((E.projection,E.canonicalApproval,Literal('APPROVED')))
        self.check(message='CANONICAL_HOLD')

    def test_equivalence_approval_claim(self):
        self.g.set((E.projection,E.semanticEquivalenceApproved,Literal(True)))
        self.check(message='IDENTITY_HOLD')

    def test_reference_only_cannot_hide_primary_orphan(self):
        self.g.set((self.nodes['concept'],E.referenceOnly,Literal(True)))
        self.check(message='REFERENCE_SCOPE_ESCALATION')

    def test_unknown_rdf_type(self):
        self.g.add((E['rogue'],RDF.type,OWL.Class))
        self.check(message='UNKNOWN_RDF_TYPE')

    def test_untyped_subject(self):
        self.g.add((E['rogue'],E.sourcePath,Literal('invented.json')))
        self.check(message='UNTYPED_SUBJECT')

    def test_source_specific_domain_cannot_borrow_ta07_rules(self):
        self.replace_edge('usesConcept',source=self.nodes['objective'])
        self.g.set((self.edge('usesConcept')[3],E.sourcePath,Literal(self.contract['packagePaths'][0])))
        self.check(message='SOURCE_PROFILE_DOMAIN')

    def test_two_explanations_for_one_question(self):
        original=self.nodes['explanation']
        clone=URIRef('editorial:explanation:00000000-0000-5000-8000-999999999999')
        for p,o in list(self.g.predicate_objects(original)):
            self.g.add((clone,p,Literal(str(clone)) if p==E.id else o))
        s,p,o,a=self.edge('hasExplanation')
        self.g.add((s,p,clone))
        for pred,obj in list(self.g.predicate_objects(a)):
            self.g.add((E['fixture-extra-assertion'],pred,clone if pred==RDF.object else obj))
        self.check(message='QUESTION_EXPLANATION_REQUIRED')

    def test_same_kind_context_direction_is_pinned(self):
        original=self.docs[self.contract['navigationPath']]['contextCandidateRefs'][0]['original']
        self.g.add((URIRef(original['target']),E.relatedEditorialContext,URIRef(original['source'])))
        self.check(message='CONTEXT_DIRECTION_OR_ID_DRIFT')

    def test_unexpected_named_graph(self):
        self.ds.graph(URIRef('urn:fixture:other')).add((E.projection,OWL.sameAs,E.scheme))
        with self.assertRaisesRegex(ValueError,'UNEXPECTED_NAMED_GRAPH'):
            m.check_dataset(self.ds,self.contract,self.shapes)

    def test_default_graph_pollution(self):
        self.ds.default_context.add((E.projection,OWL.sameAs,E.scheme))
        with self.assertRaisesRegex(ValueError,'DEFAULT_GRAPH_NOT_EMPTY'):
            m.check_dataset(self.ds,self.contract,self.shapes)

    def test_identical_duplicate_source_id_before_rdf_collapse(self):
        docs=copy.deepcopy(self.docs);p=self.contract['packagePaths'][0]
        docs[p]['entities'].append(copy.deepcopy(docs[p]['entities'][0]))
        with self.assertRaisesRegex(ValueError,'DUPLICATE_SOURCE_ID'):
            m.project(self.contract,docs)

    def test_cross_package_id_collision(self):
        docs=copy.deepcopy(self.docs);a,b=self.contract['packagePaths'][:2]
        docs[b]['entities'][0]['id']=docs[a]['entities'][0]['id']
        with self.assertRaisesRegex(ValueError,'DUPLICATE_SOURCE_ID'):
            m.project(self.contract,docs)

    def test_duplicate_source_relation(self):
        docs=copy.deepcopy(self.docs);p=self.contract['packagePaths'][0]
        docs[p]['relations'].append(copy.deepcopy(docs[p]['relations'][0]))
        with self.assertRaisesRegex(ValueError,'DUPLICATE_SOURCE_RELATION'):
            m.project(self.contract,docs)

    def test_source_same_as_claim(self):
        docs=copy.deepcopy(self.docs);p=self.contract['packagePaths'][0]
        docs[p]['entities'][0]['canonicalId']='concept:invented'
        with self.assertRaisesRegex(ValueError,'SOURCE_APPROVAL_ESCALATION'):
            m.project(self.contract,docs)

    def test_context_target_original_drift(self):
        docs=copy.deepcopy(self.docs);nav=docs[self.contract['navigationPath']]
        nav['contextCandidateRefs'][0]['targetOriginal']['titleKo']='invented'
        with self.assertRaisesRegex(ValueError,'CONTEXT_TARGET_DRIFT'):
            m.project(self.contract,docs)

    def test_duplicate_json_key(self):
        with self.assertRaisesRegex(ValueError,'DUPLICATE_JSON_KEY'):
            m.strict('{"publishable":false,"publishable":true}')

    def test_source_pin_change_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for p in [str(m.PROFILE/'inputs.json')]+[r['path'] for r in self.manifest['files']]:
                target=root/p;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/p,target)
            (root/self.contract['packagePaths'][0]).write_bytes(b'{}')
            with self.assertRaisesRegex(ValueError,'PINNED_SOURCE_CHANGED'):
                m.load_sources(root)

    def test_malformed_rdf_cli_records_parser_failure_exit_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp);data=tmp/'bad.nq';data.write_text('this is not N-Quads')
            cmd=[sys.executable,str(ROOT/'scripts/editorial_rdf.py'),'--data',str(data),'--output',str(tmp/'result')]
            p=subprocess.run(cmd,capture_output=True,text=True,timeout=30)
            self.assertEqual(p.returncode,1,p.stderr)
            result=json.loads((tmp/'result/result.json').read_text())
            self.assertEqual(result['stages']['rdfParser'],'FAIL')
            self.assertEqual(result['stages']['SHACL'],'NOT_RUN')
            self.assertEqual(result['exitCode'],1)

    def test_wrong_graph_cli_leaves_shacl_not_run(self):
        self.ds.default_context.add((E.projection,OWL.sameAs,E.scheme))
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp);data=tmp/'bad-graph.nq';data.write_bytes(m.nquads(self.ds))
            p=subprocess.run([sys.executable,str(ROOT/'scripts/editorial_rdf.py'),
                '--data',str(data),'--output',str(tmp/'result')],capture_output=True,text=True,timeout=30)
            self.assertEqual(p.returncode,1,p.stderr)
            result=json.loads((tmp/'result/result.json').read_text())
            self.assertEqual(result['stages']['datasetScope'],'FAIL')
            self.assertEqual(result['stages']['SHACL'],'NOT_RUN')


def semantic_promotion_test(predicate):
    def test(self):
        self.g.add((self.nodes['concept'],predicate,self.nodes['objective']))
        self.check(message='UNSUPPORTED_OR_SEMANTIC_PROMOTION_PREDICATE')
    return test


for name,pred in [('owl_same_as',OWL.sameAs),('owl_equivalent_class',OWL.equivalentClass),
                  ('skos_exact_match',SKOS.exactMatch),('skos_related',SKOS.related),
                  ('skos_broader',SKOS.broader),('editorial_prerequisite',E.prerequisiteOf)]:
    setattr(EditorialRdfTests,'test_forbid_'+name,semantic_promotion_test(pred))


if __name__ == '__main__':
    unittest.main()
