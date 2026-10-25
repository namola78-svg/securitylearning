"""Technical citations bind identity; reused citations are not owned definitions."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from content_integrity import Checker,validate_repository
from editorial_validation import validate_editorial
requires_engine=unittest.skipUnless(importlib.util.find_spec('jsonschema'),'NOT_RUN: pinned full engine unavailable')


class TechnicalSourceIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);shutil.copytree(ROOT/'content',self.root/'content')
        self.path=self.root/'content/drafts/info-process-engineer/c12/module.json'
        self.module=json.loads(self.path.read_text())

    def save(self,module=None,path=None):
        module=self.module if module is None else module;path=self.path if path is None else path
        path.write_text(json.dumps(module,ensure_ascii=False,indent=2)+'\n')
        index_path=self.root/'content/CANDIDATE_MODULE_INDEX.json';index=json.loads(index_path.read_text())
        row=next(r for r in index['modules'] if self.root/'content'/r['files']['metadata']['path']==path)
        raw=path.read_bytes();row['files']['metadata']['blobSha']=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        index_path.write_text(json.dumps(index,ensure_ascii=False,indent=2)+'\n')

    def codes(self,checker):return {e['code'] for e in checker.errors}

    def check_module(self,path=None):
        checker=Checker(self.root);checker.module(self.path if path is None else path);return checker

    def reject(self,code):
        self.save();checker=self.check_module()
        self.assertIn(code,self.codes(checker),checker.errors)
        self.assertFalse(any('HASH_MISMATCH' in c for c in self.codes(checker)),checker.errors)

    def test_current_93_records_86_local_snapshots_7_holds_are_read_only(self):
        before={p:p.read_bytes() for p in (self.root/'content/drafts').rglob('*') if p.is_file()}
        with patch('socket.socket',side_effect=AssertionError('no new source fetching')), \
             patch('subprocess.Popen',side_effect=AssertionError('no examples')):
            result=validate_repository(self.root,require_index=True)
        self.assertEqual(result['status'],'PASS',result['errors'])
        self.assertEqual(result['technicalSourcesChecked'],93)
        self.assertEqual(result['technicalSourcesWithLocalSnapshot'],86)
        holds=result['technicalSourceCaptureHolds'];self.assertEqual(len(holds),7)
        self.assertEqual({r['id'] for r in holds},{'N1','N2','N3','T-NIST-1','T-NIST-2','T-NIST-3','T-NIST-4'})
        self.assertTrue(all(r['status']=='HOLD' and r['snapshotValidation']=='NOT_RUN' for r in holds))
        self.assertTrue(all(r['historicalBaselineMatch'] for r in holds))
        self.assertEqual(result['moduleEditorialDefinitionIdsChecked'],619)
        self.assertEqual(len(result['warnings']),9)
        self.assertFalse(result['publishable'])
        self.assertEqual(before,{p:p.read_bytes() for p in before})

    def test_parent_id_cannot_disagree_with_captured_reference(self):
        self.module['technicalSources'][0]['editorialEntityId']='editorial:reference:unbound-id'
        self.reject('TECHNICAL_SOURCE_ID_MISMATCH')

    def test_other_valid_reference_cannot_be_substituted(self):
        a,b=self.module['technicalSources'][:2];a['sourceReference']=copy.deepcopy(b['sourceReference'])
        self.reject('TECHNICAL_SOURCE_ID_MISMATCH')

    def test_declared_identity_cannot_lose_all_references(self):
        del self.module['technicalSources'][0]['sourceReference']
        self.reject('TECHNICAL_SOURCE_REFERENCE_REQUIRED')

    def test_captured_reference_cannot_be_downgraded_to_uncaptured_hold(self):
        del self.module['technicalSources'][0]['sourceReference']['snapshotFile']
        self.reject('TECHNICAL_SOURCE_CAPTURE_REQUIRED')

    def test_historical_uncaptured_record_change_requires_capture_review(self):
        path=self.root/'content/drafts/info-process-engineer/c04/module.json';module=json.loads(path.read_text())
        module['technicalSources'][0]['pinpoint']+=' changed historical claim';self.save(module,path)
        checker=self.check_module(path)
        self.assertIn('TECHNICAL_SOURCE_CAPTURE_REQUIRED',self.codes(checker),checker.errors)

    def test_captured_reference_cannot_lose_parent_identity(self):
        del self.module['technicalSources'][0]['editorialEntityId']
        self.reject('TECHNICAL_SOURCE_REFERENCE_REQUIRED')

    def test_duplicate_local_citation_id_is_rejected(self):
        a,b=self.module['technicalSources'][:2];b['id']=a['id']
        self.reject('DUPLICATE_ID')

    def test_missing_local_record_id_is_rejected(self):
        del self.module['technicalSources'][0]['id']
        self.reject('TECHNICAL_SOURCE_LOCAL_ID_REQUIRED')

    def test_missing_unknown_rights_uses_existing_schema_rule(self):
        del self.module['technicalSources'][0]['rightsStatus']
        self.reject('STRUCTURE_INVALID')

    def test_missing_publication_hold_uses_existing_schema_rule(self):
        del self.module['technicalSources'][0]['publicationDecision']
        self.reject('STRUCTURE_INVALID')

    def test_same_citation_with_distinct_local_id_is_not_a_duplicate_definition(self):
        source=copy.deepcopy(self.module['technicalSources'][0]);source['id']='ADDITIONAL-CITATION'
        self.module['technicalSources'].append(source);self.save()
        result=validate_repository(self.root,require_index=True)
        self.assertEqual(result['status'],'PASS',result['errors'])
        self.assertEqual(result['technicalSourcesChecked'],94)
        self.assertEqual(result['moduleEditorialDefinitionIdsChecked'],619)

    def test_uncaptured_historical_citation_still_has_identity_binding(self):
        path=self.root/'content/drafts/info-process-engineer/c04/module.json';module=json.loads(path.read_text())
        source=module['technicalSources'][0];self.assertNotIn('snapshotFile',source['sourceReference'])
        source['editorialEntityId']='editorial:reference:unbound-id';self.save(module,path)
        checker=self.check_module(path)
        self.assertIn('TECHNICAL_SOURCE_ID_MISMATCH',self.codes(checker),checker.errors)

    def test_matching_parent_aliases_and_repeated_reference_forms_are_allowed(self):
        source=self.module['technicalSources'][0];source['sourceEntityId']=source['editorialEntityId']
        source['currentSourceReference']=copy.deepcopy(source['sourceReference'])
        source['sourceReferences']=[copy.deepcopy(source['sourceReference'])];self.save()
        checker=self.check_module();self.assertEqual(checker.errors,[])
        self.assertEqual(checker.technical_source_count,3)

    def test_conflicting_parent_alias_is_rejected(self):
        source=self.module['technicalSources'][0];source['sourceEntityId']='editorial:reference:different-id'
        self.reject('TECHNICAL_SOURCE_ID_MISMATCH')

    def test_direct_reference_profile_reuses_existing_source_checker(self):
        source=self.module['technicalSources'][0];source.update(source.pop('sourceReference'));self.save()
        checker=self.check_module();self.assertEqual(checker.errors,[])
        self.assertEqual(checker.technical_capture_count,3)

    def aggregate_case(self,missing=False):
        if missing:del self.module['technicalSources'][0]['sourceReference']
        else:self.module['technicalSources'][0]['sourceReference']=copy.deepcopy(self.module['technicalSources'][1]['sourceReference'])
        self.save();result=validate_editorial(self.root)
        self.assertEqual(result['status'],'FAIL')
        code='TECHNICAL_SOURCE_REFERENCE_REQUIRED' if missing else 'TECHNICAL_SOURCE_ID_MISMATCH'
        self.assertIn(code,result['gates']['editorial']['errorCodes'])
        self.assertEqual(result['gates']['fullSchema']['fullSchemaEngine'],'PASS')
        self.assertEqual(result['gates']['fullSchema']['documents'],71)
        self.assertEqual(result['gates']['inputStability']['status'],'PASS')

    @requires_engine
    def test_aggregate_valid_hash_reference_swap_fails(self):self.aggregate_case()

    @requires_engine
    def test_aggregate_missing_capture_reference_fails(self):self.aggregate_case(True)


MUTATIONS=[
 ('null_parent_id','editorialEntityId',None,'TECHNICAL_SOURCE_ID_INVALID'),
 ('wrong_parent_id_type','editorialEntityId',[],'TECHNICAL_SOURCE_ID_INVALID'),
 ('wrong_parent_namespace','editorialEntityId','editorial:question:not-reference','TECHNICAL_SOURCE_ID_INVALID'),
 ('null_reference','sourceReference',None,'TECHNICAL_SOURCE_REFERENCE_INVALID'),
 ('non_object_reference','sourceReference',[],'TECHNICAL_SOURCE_REFERENCE_INVALID'),
 ('reference_missing_identity','sourceReference',{},'TECHNICAL_SOURCE_ID_MISMATCH'),
 ('invalid_reference_array','sourceReferences',{},'TECHNICAL_SOURCE_REFERENCE_INVALID'),
 ('non_object_reference_array_entry','sourceReferences',[None],'TECHNICAL_SOURCE_REFERENCE_INVALID'),
]

def mutation_case(key,value,code):
    def test(self):
        self.module['technicalSources'][0][key]=copy.deepcopy(value);self.reject(code)
    return test

for name,key,value,code in MUTATIONS:
    setattr(TechnicalSourceIntegrityTests,'test_'+name,mutation_case(key,value,code))

if __name__=='__main__':unittest.main()
