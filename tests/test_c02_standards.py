"""Negative contracts for C02 standards projection; no source files modified."""
import copy, json, shutil, sys, tempfile, unittest
from pathlib import Path
from rdflib import Dataset, Graph, Literal, RDF, URIRef
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
import validate_c02_standards as m

class C02StandardsTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.package=json.loads((ROOT/'content/drafts/info-process-engineer/c02/learning-package.json').read_text(encoding='utf-8'))
  cls.contract=m.package_contract(cls.package)
  cls.shapes=Graph().parse(ROOT/'ontology/editorial-rdf-c02-v1/shapes.ttl',format='turtle')
  cls.ds=m.project(cls.package,'urn:fixture:c02')
  cls.g=cls.ds.graph(URIRef('urn:fixture:c02'))
 def check_shacl(self,expected):
  conforms,_,_,violations=m.check_dataset(self.ds,'urn:fixture:c02',self.shapes)
  self.assertEqual(conforms,expected,[v['message'] for v in violations])
 def find_id(self,value):
  return next(self.g.subjects(m.E.id,Literal(value)))
 def assertion_for(self,predicate):
  p=m.E[predicate]
  return next(a for a in self.g.subjects(RDF.predicate,p))
 def test_c02_scope_conforms(self): self.check_shacl(True)
 def test_duplicate_entity_id_rejected(self):
  p=copy.deepcopy(self.package);p['entities'][1]['id']=p['entities'][0]['id']
  with self.assertRaisesRegex(ValueError,'DUPLICATE_ENTITY_ID'):m.package_contract(p)
 def test_dangling_relation_rejected(self):
  p=copy.deepcopy(self.package);p['relations'][0]['target']='editorial:objective:missing'
  with self.assertRaisesRegex(ValueError,'DANGLING_RELATION'):m.package_contract(p)
 def test_wrong_direction_rejected(self):
  p=copy.deepcopy(self.package);p['relations'][0]['source']=p['concepts'][0]['id']
  with self.assertRaisesRegex(ValueError,'RELATION_DIRECTION_OR_RANGE'):m.package_contract(p)
 def test_duplicate_relation_rejected(self):
  p=copy.deepcopy(self.package);p['relations'].append(copy.deepcopy(p['relations'][0]))
  with self.assertRaisesRegex(ValueError,'DUPLICATE_RELATION'):m.package_contract(p)
 def test_official_mapping_promotion_rejected(self):
  p=copy.deepcopy(self.package);p['relations'][0]['officialMapping']=True
  with self.assertRaisesRegex(ValueError,'RELATION_AUTHORITY_ESCALATION'):m.package_contract(p)
 def test_rights_promotion_rejected(self):
  p=copy.deepcopy(self.package);p['assetReviewRecords'][0]['allowedActions']['redistribute']='YES'
  with self.assertRaisesRegex(ValueError,'RIGHTS_BASIS_INVENTED'):m.package_contract(p)
 def test_source_hash_pins_match_original_files(self):
  audit=m.source_hash_audit(ROOT/'content/drafts/info-process-engineer/c02',self.package)
  self.assertTrue(all(x['matches'] for x in audit))
 def test_source_hash_mismatch_is_detected(self):
  p=copy.deepcopy(self.package)
  next(x for x in p['files'] if x['path']=='lesson.ko.md')['sha256']='0'*64
  audit=m.source_hash_audit(ROOT/'content/drafts/info-process-engineer/c02',p)
  self.assertFalse(next(x for x in audit if Path(x['path']).name=='lesson.ko.md')['matches'])
 def test_real_source_byte_mutation_is_detected(self):
  base=ROOT/'content/drafts/info-process-engineer/c02'
  with tempfile.TemporaryDirectory() as temp:
   copied=Path(temp)
   for item in self.package['files']:shutil.copyfile(base/item['path'],copied/item['path'])
   path=copied/'module.json';path.write_bytes(path.read_bytes()+b' ')
   audit=m.source_hash_audit(copied,self.package)
   self.assertFalse(next(x for x in audit if Path(x['path']).name=='module.json')['matches'])
 def test_source_hash_is_stable_across_checkout_line_endings(self):
  self.assertEqual(m.source_sha(b'first\nsecond\n'),m.source_sha(b'first\r\nsecond\r\n'))
 def test_unexpected_source_file_is_rejected(self):
  p=copy.deepcopy(self.package);p['files'][0]['path']='../AGENTS.md'
  with self.assertRaisesRegex(ValueError,'SOURCE_FILE_SET_DRIFT'):m.package_contract(p)
 def test_missing_source_file_is_rejected(self):
  p=copy.deepcopy(self.package);p['files'].pop()
  with self.assertRaisesRegex(ValueError,'SOURCE_FILE_SET_DRIFT'):m.package_contract(p)
 def test_legacy_explanation_id_is_preserved_with_scoped_iri(self):
  node=self.find_id('Q1-EXPLANATION')
  self.assertEqual(str(node),'urn:securitylearning:editorial-id:Q1-EXPLANATION')
  self.assertFalse(list(self.g.objects(node,m.E.canonicalId)))
 def test_shacl_rejects_reversed_relation_direction(self):
  s,p,o=next(self.g.triples((None,m.E.usesConcept,None)));a=self.assertion_for('usesConcept')
  self.g.remove((s,p,o));self.g.add((o,p,s));self.g.set((a,RDF.subject,o));self.g.set((a,RDF.object,s));self.check_shacl(False)
 def test_shacl_rejects_wrong_source_domain(self):
  s,p,o=next(self.g.triples((None,m.E.usesConcept,None)));a=self.assertion_for('usesConcept')
  objective=self.find_id(next(e['id'] for e in self.package['entities'] if e['kind']=='objective'))
  self.g.remove((s,p,o));self.g.add((objective,p,o));self.g.set((a,RDF.subject,objective));self.check_shacl(False)
 def test_shacl_rejects_rights_escalation(self):
  node=self.find_id(self.package['entities'][0]['id']);self.g.set((node,m.E.rightsStatus,Literal('AUTHORIZED')));self.check_shacl(False)
 def test_shacl_rejects_unreified_or_unsupported_promotion(self):
  s,p,o=next(self.g.triples((None,m.E.usesConcept,None)));self.g.add((s,m.E.prerequisiteOf,o));self.check_shacl(False)

if __name__=='__main__':unittest.main(verbosity=2)
