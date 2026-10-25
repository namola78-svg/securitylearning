"""Declared source dependencies must survive citation-row deletion."""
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


class TechnicalSourceCoverageTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);shutil.copytree(ROOT/'content',self.root/'content')
        self.directory=self.root/'content/drafts/info-process-engineer'
        self.path=self.directory/'c12/module.json';self.module=json.loads(self.path.read_text())

    def save(self,module=None,path=None):
        module=self.module if module is None else module;path=self.path if path is None else path
        path.write_text(json.dumps(module,ensure_ascii=False,indent=2)+'\n')
        ip=self.root/'content/CANDIDATE_MODULE_INDEX.json';index=json.loads(ip.read_text())
        row=next(r for r in index['modules'] if self.root/'content'/r['files']['metadata']['path']==path)
        raw=path.read_bytes();row['files']['metadata']['blobSha']=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        ip.write_text(json.dumps(index,ensure_ascii=False,indent=2)+'\n')

    def check(self,path=None):
        checker=Checker(self.root);checker.module(self.path if path is None else path);return checker

    def reject(self,code,path=None):
        checker=self.check(path);codes={e['code'] for e in checker.errors}
        self.assertIn(code,codes,checker.errors)
        self.assertFalse(any('HASH_MISMATCH' in c for c in codes),checker.errors)

    def test_normal_17_modules_69_dependency_pairs_preserve_sources(self):
        before={p:p.read_bytes() for p in (self.root/'content/drafts').rglob('*') if p.is_file()}
        with patch('socket.socket',side_effect=AssertionError('no source fetching')), \
             patch('subprocess.Popen',side_effect=AssertionError('no examples')):
            result=validate_repository(self.root,require_index=True)
        self.assertEqual(result['status'],'PASS',result['errors'])
        self.assertEqual(result['technicalSourceCoverageModulesChecked'],17)
        self.assertEqual(result['technicalSourceRequirementPairsChecked'],69)
        self.assertEqual(result['technicalSourcesChecked'],93)
        self.assertEqual(len(result['technicalSourceCaptureHolds']),7)
        self.assertEqual(result['moduleEditorialDefinitionIdsChecked'],619)
        self.assertEqual(before,{p:p.read_bytes() for p in before})

    def test_required_row_deletion_is_rejected(self):
        self.module['technicalSources'].pop(0);self.save();self.reject('TECHNICAL_SOURCE_COVERAGE_MISSING')

    def test_whole_citation_list_cannot_be_cleared(self):
        self.module['technicalSources']=[];self.save();self.reject('TECHNICAL_SOURCE_COVERAGE_MISSING')

    def test_same_row_count_cannot_hide_missing_dependency(self):
        replacement=copy.deepcopy(self.module['technicalSources'][1]);replacement['id']='OTHER-CITATION'
        self.module['technicalSources'][0]=replacement;self.save();self.reject('TECHNICAL_SOURCE_COVERAGE_MISSING')

    def test_historical_hold_cannot_disappear_by_row_deletion(self):
        path=self.directory/'c04/module.json';module=json.loads(path.read_text())
        module['technicalSources']=[t for t in module['technicalSources'] if t['id']!='T-NIST-1']
        self.save(module,path);self.reject('TECHNICAL_SOURCE_HISTORY_MISSING',path)

    def test_uncaptured_history_cannot_replace_required_local_capture(self):
        path=self.directory/'c04/module.json';module=json.loads(path.read_text())
        module['technicalSources']=[t for t in module['technicalSources'] if t['id']=='T-NIST-1']
        self.save(module,path);self.reject('TECHNICAL_SOURCE_COVERAGE_MISSING',path)

    def test_explicit_block_dependency_cannot_dangle(self):
        self.module['contentBlocks'][0]['referenceEntityIds'].append('editorial:reference:unlisted-id')
        self.save();self.reject('TECHNICAL_SOURCE_COVERAGE_MISSING')

    def test_explicit_practice_dependency_cannot_dangle(self):
        path=self.path.parent/self.module['files']['practice'];practice=json.loads(path.read_text())
        practice['questions'][0]['referenceEntityIds']=['editorial:reference:unlisted-id']
        path.write_text(json.dumps(practice,ensure_ascii=False,indent=2)+'\n')
        # Isolate source coverage from the existing index byte check.
        self.reject('TECHNICAL_SOURCE_COVERAGE_MISSING')

    def test_contextual_c03_captures_are_not_forcibly_adopted(self):
        path=self.directory/'c03/module.json';module=json.loads(path.read_text())
        snapshot=json.loads((path.parent/module['integratedSource']['snapshotFile']).read_text())
        self.assertEqual(sum(e['kind']=='TechnicalReference' for e in snapshot['entities']),5)
        checker=self.check(path);self.assertEqual(checker.errors,[])
        self.assertEqual(checker.technical_requirement_pairs,3)
        self.assertEqual(len(module['technicalSources']),4)

    def test_repeated_captured_citation_can_cover_same_dependency(self):
        source=copy.deepcopy(self.module['technicalSources'][0]);source['id']='EXTRA-CITATION'
        self.module['technicalSources'].append(source);self.save()
        checker=self.check();self.assertEqual(checker.errors,[])
        self.assertEqual(checker.technical_requirement_pairs,3)

    def test_duplicate_reference_edges_do_not_create_duplicate_definitions(self):
        eid=self.module['technicalSources'][0]['editorialEntityId']
        self.module['contentBlocks'][0]['referenceEntityIds']=[eid,eid];self.save()
        checker=self.check();self.assertEqual(checker.errors,[])
        self.assertEqual(checker.technical_requirement_pairs,3)

    def test_citation_order_does_not_change_coverage(self):
        self.module['technicalSources'].reverse();self.save()
        checker=self.check();self.assertEqual(checker.errors,[])
        self.assertEqual(checker.technical_requirement_pairs,3)

    def test_legacy_note_row_deletion_does_not_clear_hold(self):
        path=self.directory/'c03/module.json';module=json.loads(path.read_text())
        module['technicalSources']=[t for t in module['technicalSources'] if t['id']!='N3']
        self.save(module,path);self.reject('TECHNICAL_SOURCE_HISTORY_MISSING',path)

    def test_missing_or_invalid_lesson_reference_list_is_not_inferred(self):
        practice=json.loads((self.path.parent/self.module['files']['practice']).read_text())
        original=json.loads((self.path.parent/self.module['integratedSource']['snapshotFile']).read_text())
        for value in (None,{},'editorial:reference:wrong-shape',['editorial:question:wrong-role']):
            with self.subTest(value=value):
                snapshot=copy.deepcopy(original);lesson=next(e for e in snapshot['entities'] if e['kind']=='Lesson')
                lesson['referenceIds']=value;checker=Checker(self.root)
                checker.technical_coverage(self.module,practice,snapshot,lesson['id'],set(),self.path,self.path.parent/self.module['files']['practice'])
                self.assertIn('TECHNICAL_REFERENCE_LIST_INVALID',{e['code'] for e in checker.errors})

    @requires_engine
    def test_aggregate_rejects_empty_list_despite_structural_and_stability_pass(self):
        self.module['technicalSources']=[];self.save();result=validate_editorial(self.root)
        self.assertEqual(result['status'],'FAIL')
        self.assertIn('TECHNICAL_SOURCE_COVERAGE_MISSING',result['gates']['editorial']['errorCodes'])
        self.assertEqual(result['gates']['fullSchema']['fullSchemaEngine'],'PASS')
        self.assertEqual(result['gates']['fullSchema']['documents'],71)
        self.assertEqual(result['gates']['inputStability']['status'],'PASS')

    @requires_engine
    def test_aggregate_rejects_uncaptured_proxy_despite_structural_pass(self):
        path=self.directory/'c04/module.json';module=json.loads(path.read_text())
        module['technicalSources']=[t for t in module['technicalSources'] if t['id']=='T-NIST-1']
        self.save(module,path);result=validate_editorial(self.root)
        self.assertEqual(result['status'],'FAIL')
        self.assertIn('TECHNICAL_SOURCE_COVERAGE_MISSING',result['gates']['editorial']['errorCodes'])
        self.assertEqual(result['gates']['fullSchema']['fullSchemaEngine'],'PASS')
        self.assertEqual(result['gates']['inputStability']['status'],'PASS')


def invalid_list(value):
    def test(self):
        self.module['contentBlocks'][0]['referenceEntityIds']=copy.deepcopy(value)
        self.save();self.reject('TECHNICAL_REFERENCE_LIST_INVALID')
    return test

for name,value in [('null',None),('scalar','editorial:reference:scalar'),('object',{}),('bad_entry',[{}]),('wrong_namespace',['editorial:question:wrong-role'])]:
    setattr(TechnicalSourceCoverageTests,'test_invalid_reference_list_'+name,invalid_list(value))

if __name__=='__main__':unittest.main()
