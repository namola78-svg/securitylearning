"""Known source-ID aliases may coexist only when they name the same entity."""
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

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from content_integrity import Checker, semantic_hash, validate_repository
from editorial_validation import validate_editorial

requires_engine = unittest.skipUnless(importlib.util.find_spec('jsonschema'), 'NOT_RUN: pinned full engine unavailable')
KINDS = ('Lesson', 'LearningObjective', 'ContentBlock', 'Question', 'Flashcard', 'PracticalExercise', 'TechnicalReference')


class SourceAliasIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        shutil.copytree(ROOT / 'content', self.root / 'content')
        self.base = self.root / 'content/drafts/info-process-engineer/c12'
        self.module = json.loads((self.base / 'module.json').read_text())
        self.snapshot = json.loads((self.base / 'source.snapshot.json').read_text())

    def reference(self, kind='Question'):
        i, entity = next((i,e) for i,e in enumerate(self.snapshot['entities']) if e['kind']==kind)
        return {'snapshotFile': 'source.snapshot.json', 'jsonPointer': '/entities/'+str(i),
                'capturedLibraryEntityPointer': self.snapshot['source']['entityPointers'][entity['id']],
                'entityId': entity['id'], 'entitySha256': semantic_hash(entity)}

    def check_ref(self, ref, kind='Question', field='sourceReference'):
        checker = Checker(self.root)
        if field == 'direct':
            node = ref
        else:
            node = {'sourceEntityId': ref.get('entityId',ref.get('sourceEntityId')),
                    field: [ref] if field=='sourceReferences' else ref}
        checker.source_ref(node,self.module,self.base,self.base/'module.json','fixture',kind)
        return checker

    def codes(self, checker):
        return {e['code'] for e in checker.errors}

    def test_current_corpus_and_existing_single_alias_forms_stay_read_only(self):
        before = {p:p.read_bytes() for p in (self.root/'content/drafts').rglob('*') if p.is_file()}
        with patch('socket.socket',side_effect=AssertionError('no network')), \
             patch('subprocess.Popen',side_effect=AssertionError('no examples')):
            result = validate_repository(self.root,require_index=True)
        self.assertEqual(result['status'],'PASS',result['errors'])
        self.assertEqual(result['moduleEditorialDefinitionIdsChecked'],619)
        self.assertEqual(result['assetRecordsChecked'],844)
        self.assertFalse(result['publishable'])
        self.assertEqual(before,{p:p.read_bytes() for p in before})

    def test_conflicting_alias_is_rejected_in_each_reference_location(self):
        for field in ('sourceReference','currentSourceReference','sourceReferences','direct'):
            with self.subTest(field=field):
                ref=self.reference();ref['sourceEntityId']='editorial:question:conflicting-id'
                checker=self.check_ref(ref,field=field)
                self.assertIn('SOURCE_ID_ALIAS_MISMATCH',self.codes(checker),checker.errors)

    def test_missing_both_identifiers_does_not_guess_an_entity(self):
        ref=self.reference();del ref['entityId']
        checker=self.check_ref(ref)
        self.assertIn('SOURCE_REFERENCE_INVALID',self.codes(checker),checker.errors)

    def test_present_null_or_wrong_type_alias_is_not_treated_as_absent(self):
        for value in (None,'',True,123,[],{}):
            with self.subTest(value=value):
                ref=self.reference();ref['sourceEntityId']=value
                checker=self.check_ref(ref)
                self.assertIn('SOURCE_ID_ALIAS_MISMATCH',self.codes(checker),checker.errors)

    def corrupt_actual_reference(self,case):
        path=self.base/('practice.ko.json' if case=='question' else 'module.json')
        data=json.loads(path.read_text())
        if case=='question':
            ref=data['questions'][0]['currentSourceReference'];other=data['questions'][1]['sourceEntityId']
        elif case=='card':
            cards=[a for a in data['assetReviewRecords'] if a['id'] in ('FC1','FC2')]
            ref=cards[0]['currentSourceReference'];other=cards[1]['sourceEntityId']
        else:
            ref=data['technicalSources'][0]['sourceReference'];other=data['technicalSources'][1]['sourceReference']['entityId']
        ref['sourceEntityId']=other
        path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
        # Keep all existing file hashes valid to isolate alias interpretation.
        index_path=self.root/'content/CANDIDATE_MODULE_INDEX.json'
        index=json.loads(index_path.read_text());row=next(r for r in index['modules'] if r['candidateId']=='C12')
        role='practice' if case=='question' else 'metadata';raw=path.read_bytes()
        row['files'][role]['blobSha']=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        index_path.write_text(json.dumps(index,ensure_ascii=False,indent=2)+'\n')

    def assert_aggregate_rejects(self,case):
        self.corrupt_actual_reference(case)
        result=validate_editorial(self.root)
        self.assertEqual(result['status'],'FAIL')
        self.assertIn('SOURCE_ID_ALIAS_MISMATCH',result['gates']['editorial']['errorCodes'])
        self.assertEqual(result['gates']['fullSchema']['fullSchemaEngine'],'PASS')
        self.assertEqual(result['gates']['fullSchema']['documents'],71)
        self.assertEqual(result['gates']['inputStability']['status'],'PASS')
        self.assertFalse(any('HASH_MISMATCH' in code for code in result['gates']['editorial']['errorCodes']))

    @requires_engine
    def test_aggregate_rejects_conflicting_question_alias(self):
        self.assert_aggregate_rejects('question')

    @requires_engine
    def test_aggregate_rejects_conflicting_card_alias(self):
        self.assert_aggregate_rejects('card')

    @requires_engine
    def test_aggregate_rejects_conflicting_technical_reference_alias(self):
        self.assert_aggregate_rejects('technical')


def role_case(kind,mode):
    def test(self):
        ref=self.reference(kind)
        original=copy.deepcopy(ref)
        if mode=='equal':ref['sourceEntityId']=ref['entityId']
        elif mode=='conflict':ref['sourceEntityId']='editorial:question:conflicting-id'
        else:ref['sourceEntityId']=ref.pop('entityId')
        expected=copy.deepcopy(ref)
        checker=self.check_ref(ref,kind=kind)
        self.assertEqual(ref,expected)
        if mode=='conflict':
            self.assertEqual(self.codes(checker),{'SOURCE_ID_ALIAS_MISMATCH'},checker.errors)
        else:self.assertEqual(checker.errors,[])
        self.assertEqual(original['entitySha256'],ref['entitySha256'])
    return test


for kind in KINDS:
    for mode in ('equal','conflict','fallback'):
        setattr(SourceAliasIntegrityTests,'test_'+kind.lower()+'_'+mode+'_aliases',role_case(kind,mode))

if __name__=='__main__':
    unittest.main()
