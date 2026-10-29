"""Offline preview must remain held, isolated and markup-safe."""
import json
import re
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import editorial_rdf_navigation_preview as preview


def synthetic_report():
    concept = {'id':'editorial:concept:1','kind':'concept','labelKo':'<script>alert(1)</script>', 'referenceOnly':False}
    objective = {'id':'editorial:objective:1','kind':'objective','labelKo':'학습목표','referenceOnly':False}
    question = {'id':'editorial:question:1','kind':'question','labelKo':'문항','referenceOnly':False}
    explanation = {'id':'editorial:explanation:1','kind':'explanation','labelKo':'해설','referenceOnly':False}
    for node in (concept, objective, question, explanation):
        node.update(sourcePath='fixture.json', sourcePointer='/entities/0',
                    sourceValueSha256='a'*64)
    data = {'nodes':[concept,objective,question,explanation],
            'concepts':[{'id':concept['id'],'directObjectiveIds':[objective['id']], 'directMaterialIds':[question['id']]}],
            'objectives':[{'id':objective['id'],'directConceptIds':[concept['id']], 'directMaterialIds':[question['id']], 'containingLessonIds':[]}],
            'questionExplanations':[{'questionId':question['id'],'directExplanationIds':[explanation['id']]}],
            'directLinks':[{'source':objective['id'],'predicate':'usesConcept','target':concept['id']},
                           {'source':question['id'],'predicate':'usesConcept','target':concept['id']},
                           {'source':question['id'],'predicate':'targetsObjective','target':objective['id']},
                           {'source':question['id'],'predicate':'hasExplanation','target':explanation['id']}]}
    return {'status':'PRIVATE_CANDIDATE','scope':'DIRECT_EDITORIAL_METADATA_LINKS_ONLY',
            'authority':dict(preview.AUTHORITY),
            'declaredReferences':{'count':33,'role':'ISOLATED_NON_AUTHORITATIVE_METADATA_NOT_NAVIGATION_EDGES'},
            'navigation':data,'counts':{k:len(v) for k,v in data.items()}}


class PreviewTests(unittest.TestCase):
    def test_escapes_hostile_label_and_contains_no_network_resources(self):
        page=preview.render(synthetic_report())
        self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;',page)
        self.assertNotIn('<script>',page)
        self.assertIn("default-src 'none'",page)
        self.assertIn('href="#n-',page)
        self.assertNotIn('https://',page)

    def test_all_internal_navigation_links_have_targets(self):
        page=preview.render(synthetic_report())
        targets=set(re.findall(r'<article id="([^"]+)"',page))
        references=set(re.findall(r'<a href="#([^"]+)"',page))
        self.assertTrue(references <= targets | {'concepts','objectives','questions','materials'})
        self.assertIn('그 외 메타데이터 항목',page)

    def test_held_authority_and_nonsemantic_declarations(self):
        row=synthetic_report()
        row['authority']['publishable']=True
        with self.assertRaisesRegex(ValueError,'PREVIEW_AUTHORITY_HOLD'):
            preview.render(row)
        row=synthetic_report()
        row['declaredReferences']['role']='CANONICAL'
        with self.assertRaisesRegex(ValueError,'PREVIEW_DECLARATION_BOUNDARY'):
            preview.render(row)

    def test_refuses_invalid_counts_and_missing_targets(self):
        row=synthetic_report()
        row['counts']['concepts']=99
        with self.assertRaisesRegex(ValueError,'PREVIEW_COUNTS'):
            preview.render(row)
        row=synthetic_report()
        row['navigation']['concepts'][0]['directObjectiveIds']=['editorial:objective:missing']
        with self.assertRaisesRegex(ValueError,'PREVIEW_LINK_TARGET'):
            preview.render(row)

    def test_creates_only_new_offline_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            source=root/'private.json'
            source.write_text(json.dumps(synthetic_report()),encoding='utf-8')
            target=root/'preview.html'
            self.assertEqual(preview.run(source,target),target)
            self.assertTrue(target.read_text(encoding='utf-8').startswith('<!doctype html>'))
            with self.assertRaisesRegex(ValueError,'PREVIEW_OUTPUT_MUST_BE_NEW_OUTSIDE_REPO'):
                preview.run(source,target)

    def test_refuses_forged_navigation_or_semantic_relations(self):
        row=synthetic_report()
        row['navigation']['concepts'][0]['directObjectiveIds']=[]
        with self.assertRaisesRegex(ValueError,'PREVIEW_INDEX_EDGE_MISMATCH'):
            preview.render(row)
        row=synthetic_report()
        row['navigation']['directLinks'].append({'source':'editorial:concept:1',
                                                  'predicate':'sameAs', 'target':'editorial:objective:1'})
        row['counts']['directLinks'] += 1
        with self.assertRaisesRegex(ValueError,'PREVIEW_UNSUPPORTED_RELATION'):
            preview.render(row)

    def test_missing_question_index_cannot_hide_direct_explanation(self):
        row=synthetic_report()
        row['navigation']['questionExplanations']=[]
        row['counts']['questionExplanations']=0
        with self.assertRaisesRegex(ValueError, 'PREVIEW_INDEX_INCOMPLETE:questionExplanations'):
            preview.render(row)

    def test_missing_one_concept_index_cannot_hide_graph_node(self):
        row=synthetic_report()
        first=row['navigation']['nodes'][0]
        extra=dict(first, id='editorial:concept:second', labelKo='추가 개념')
        row['navigation']['nodes'].append(extra)
        row['counts']['nodes']+=1
        with self.assertRaisesRegex(ValueError, 'PREVIEW_INDEX_INCOMPLETE:concepts'):
            preview.render(row)

    def test_missing_or_malformed_provenance_fails_closed(self):
        row=synthetic_report()
        row['navigation']['nodes'][0].pop('sourceValueSha256',None)
        with self.assertRaisesRegex(ValueError, 'PREVIEW_NODE_PROVENANCE'):
            preview.render(row)

    def test_duplicate_keys_or_non_finite_json_cannot_override_held_policy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            source=root/'private.json'
            target=root/'preview.html'
            record=synthetic_report()
            original=json.dumps(record,ensure_ascii=False)
            duplicate=original.replace('"publishable": false',
                                       '"publishable": true, "publishable": false',1)
            self.assertNotEqual(duplicate,original)
            source.write_text(duplicate,encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'PREVIEW_DUPLICATE_JSON_KEY'):
                preview.run(source,target)
            self.assertFalse(target.exists())
            source.write_text(original.replace('"count": 33','"count": NaN',1),encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'PREVIEW_NON_FINITE_JSON'):
                preview.run(source,target)
            self.assertFalse(target.exists())

    def test_prevents_false_private_status(self):
        row=synthetic_report()
        row['status']='PUBLISHABLE'
        with self.assertRaisesRegex(ValueError,'PREVIEW_UNVERIFIED_SCOPE'):
            preview.render(row)


if __name__ == '__main__':
    unittest.main()
