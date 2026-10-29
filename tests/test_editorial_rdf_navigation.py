"""Synthetic, non-publishing checks of direct-only editorial navigation."""
import copy
from pathlib import Path
import sys
import unittest

from rdflib import Graph, Literal, RDF, SKOS, URIRef

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import editorial_rdf_navigation as nav

RULES = {'contains': [['lesson'], ['objective', 'concept', 'question', 'explanation']],
         'usesConcept': [['objective', 'question'], ['concept']],
         'targetsObjective': [['question'], ['objective']],
         'hasExplanation': [['question'], ['explanation']]}
CONTRACT = {'classes': {x: x.title() for x in ('lesson','objective','concept','question','explanation')},
            'rules': RULES}


class PrivateNavigationTests(unittest.TestCase):
    def setUp(self):
        self.g = Graph()
        self.ids = {name: URIRef('editorial:' + name + ':one')
                    for name in ('lesson', 'objective', 'concept', 'question', 'explanation')}
        for name, node in self.ids.items():
            fields = [(RDF.type, nav.E.Entity), (nav.E.id, Literal(str(node))),
                      (nav.E.kind, Literal(name)),
                      (SKOS.prefLabel, Literal('테스트 ' + name, lang='ko')),
                      (nav.E.reviewState, Literal('PROPOSED')),
                      (nav.E.rightsStatus, Literal('UNKNOWN')),
                      (nav.E.publicationDecision, Literal('HOLD')),
                      (nav.E.publishable, Literal(False)),
                      (nav.E.referenceOnly, Literal(False)),
                      (nav.E.sourcePath, Literal('synthetic.json')),
                      (nav.E.sourcePointer, Literal('/entities/0')),
                      (nav.E.sourceValueSha256, Literal('a'*64))]
            for pred, obj in fields:
                self.g.add((node, pred, obj))
        self.g.add((self.ids['lesson'], nav.E.contains, self.ids['objective']))
        self.g.add((self.ids['objective'], nav.E.usesConcept, self.ids['concept']))
        self.g.add((self.ids['question'], nav.E.usesConcept, self.ids['concept']))
        self.g.add((self.ids['question'], nav.E.targetsObjective, self.ids['objective']))
        self.g.add((self.ids['question'], nav.E.hasExplanation, self.ids['explanation']))

    def index(self):
        return nav.extract_verified_editorial(self.g, CONTRACT)

    def test_explicit_bidirectional_index_without_new_assertions(self):
        index = self.index()
        concept, objective = index['concepts'][0], index['objectives'][0]
        self.assertEqual(concept['directObjectiveIds'], [str(self.ids['objective'])])
        self.assertEqual(concept['directMaterialIds'], [str(self.ids['question'])])
        self.assertEqual(objective['directConceptIds'], [str(self.ids['concept'])])
        self.assertEqual(objective['directMaterialIds'], [str(self.ids['question'])])
        self.assertEqual(index['questionExplanations'][0]['directExplanationIds'],
                         [str(self.ids['explanation'])])
        self.assertEqual(len(index['directLinks']), 5)

    def test_shared_question_does_not_infer_objective_concept(self):
        self.g.remove((self.ids['objective'], nav.E.usesConcept, self.ids['concept']))
        index = self.index()
        self.assertEqual(index['concepts'][0]['directObjectiveIds'], [])
        self.assertEqual(index['objectives'][0]['directConceptIds'], [])

    def test_rejects_publication_or_rights_escalation(self):
        concept = self.ids['concept']
        self.g.set((concept, nav.E.publishable, Literal(True)))
        with self.assertRaisesRegex(ValueError, 'NAV_PUBLICATION_ESCALATION'):
            self.index()
        self.g.set((concept, nav.E.publishable, Literal(False)))
        self.g.set((concept, nav.E.rightsStatus, Literal('AUTHORIZED')))
        with self.assertRaisesRegex(ValueError, 'NAV_AUTHORITY_ESCALATION'):
            self.index()

    def test_rejects_reversed_or_dangling_links(self):
        self.g.add((self.ids['concept'], nav.E.targetsObjective, self.ids['objective']))
        with self.assertRaisesRegex(ValueError, 'NAV_WRONG_RELATION_DIRECTION'):
            self.index()
        self.g.remove((self.ids['concept'], nav.E.targetsObjective, self.ids['objective']))
        self.g.add((self.ids['question'], nav.E.usesConcept, URIRef('editorial:concept:missing')))
        with self.assertRaisesRegex(ValueError, 'NAV_DANGLING_LINK'):
            self.index()

    def test_rejects_ambiguous_label_and_no_new_semantic_edge(self):
        self.g.add((self.ids['concept'], SKOS.prefLabel, Literal('중복', lang='ko')))
        with self.assertRaisesRegex(ValueError, 'NAV_MISSING_OR_AMBIGUOUS_FIELD'):
            self.index()
        self.g.remove((self.ids['concept'], SKOS.prefLabel, Literal('중복', lang='ko')))
        before = set(self.g)
        self.assertEqual(self.index(), self.index())
        self.assertEqual(set(self.g), before)


if __name__ == '__main__':
    unittest.main()
