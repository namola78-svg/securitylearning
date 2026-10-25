"""Independent drift and faulty-model regressions; no product or real account access."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('sw_review',ROOT/'scripts/sw_object_authorization_review.py')
review=importlib.util.module_from_spec(spec);spec.loader.exec_module(review)


class PackageRegression(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        scope=json.loads((ROOT/review.PACKAGE/'source-scope.json').read_text())
        paths={p['path'] for p in scope['compatibilityInputPins']}
        paths|={str(p.relative_to(ROOT)) for p in (ROOT/review.PACKAGE).iterdir() if p.is_file()}
        paths.add('content/SEVEN_PROGRAMME_CONTENT_STATUS_20261025_V6.json')
        for p in paths:
            target=self.root/p;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/p,target)
        self.base=self.root/review.PACKAGE

    def tearDown(self):
        self.tmp.cleanup()

    def edit(self,file,change):
        path=self.base/file
        data=json.loads(path.read_text());change(data)
        path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
        if file!='learning-package.json':self.repin(file)

    def repin(self,file):
        p=self.base/'learning-package.json';data=json.loads(p.read_text())
        for item in data['files']:
            if item['path']==file:item['sha256']=hashlib.sha256((self.base/file).read_bytes()).hexdigest()
        p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')

    def rejected(self,expected):
        with self.assertRaisesRegex(ValueError,expected):review.review(self.root)

    def model_mutation(self,old,new):
        p=self.base/'model.py';text=p.read_text();self.assertIn(old,text)
        p.write_text(text.replace(old,new));self.repin('model.py')
        self.rejected('SYNTHETIC_EXECUTION_FAILED|RECEIPT_MISMATCH')

    def test_baseline(self):
        r=review.review(self.root)
        self.assertEqual((r['counts']['entities'],r['counts']['relations']),(30,119))
        self.assertEqual((len(r['newSchemaDocuments']),len(r['preservedSchemaDocuments'])),(4,11))
        self.assertEqual(r['actualApplicationExploit'],'NOT_RUN')

    def test_parent_source_byte_drift(self):
        path=self.root/'content/bridges/handbook-v47/courses/sw-weakness.ko.md'
        path.write_bytes(path.read_bytes()+b'\nchanged')
        self.rejected('SOURCE_SHA256_CHANGED')

    def test_provenance_approval_escalation(self):
        self.edit('source-scope.json',lambda d:d.update(sourceReviewState='APPROVED'))
        self.rejected('SOURCE_SCOPE_CHANGED')

    def test_original_execution_promotion(self):
        self.edit('execution.receipt.json',lambda d:d.update(originalTA07ExecutionState='PASS'))
        self.rejected('RECEIPT_MISMATCH')

    def test_g3_optimistic_expectation(self):
        self.edit('lab-cases.json',lambda d:d['cases'][2].update(expectedCode='ALLOW',expectedBodyLoads=1))
        self.rejected('SYNTHETIC_EXECUTION_FAILED')

    def test_g4_original_not_run_changed(self):
        self.edit('lab-cases.json',lambda d:d['cases'][3].update(originalExecutionState='PASS'))
        self.rejected('SYNTHETIC_EXECUTION_FAILED')

    def test_missing_object_authorization(self):
        self.model_mutation("if owner is None or not (session_user == owner or session_user in current_reviewers):","if False:")

    def test_policy_error_fail_open(self):
        self.model_mutation("return result('POLICY_ERROR')","return result('ALLOW', bodies[doc_id])")

    def test_claims_trusted_as_owner(self):
        self.model_mutation("owner = owners.get(doc_id)","owner = session_user if claims and claims.get('is_owner') else owners.get(doc_id)")

    def test_denial_body_read(self):
        self.model_mutation("return result('DENY')","trace['bodyLoads'] += 1\n        return result('DENY')")

    def test_stale_reviewer_grant(self):
        self.model_mutation("current_reviewers = reviewers.get(doc_id, set())","current_reviewers = reviewers.get(doc_id, set()) | {'reviewer7'}")

    def test_false_actual_exploit_claim(self):
        self.edit('execution.receipt.json',lambda d:d.update(actualApplicationExploit='PASS'))
        self.rejected('RECEIPT_MISMATCH')

    def test_question_text_rewritten_under_old_id(self):
        self.edit('practice.ko.json',lambda d:d['questions'][0].update(modelAnswer='로그인만으로 충분하다.'))
        self.rejected('QUESTION_REUSE')

    def test_reused_objective_id_reminted(self):
        self.edit('learning-package.json',lambda d:d['objectives'][0].update(id='editorial:objective:00000000-0000-5000-8000-000000000000'))
        self.rejected('OBJECTIVE_REUSE')

    def test_question_explanation_edge_removed(self):
        def change(d):
            d['relations']=[r for r in d['relations'] if r['predicate']!='hasExplanation'];d['counts']['relations']=len(d['relations'])
        self.edit('learning-package.json',change);self.rejected('MISSING_REQUIRED_RELATION')

    def test_relation_direction_reversed(self):
        def change(d):
            r=next(r for r in d['relations'] if r['predicate']=='targetsObjective');r['source'],r['target']=r['target'],r['source']
        self.edit('learning-package.json',change);self.rejected('RELATION_DIRECTION_KIND')

    def test_flashcard_path_disconnected(self):
        def change(d):
            card=next(e['id'] for e in d['entities'] if e['kind']=='flashcard')
            d['relations']=[r for r in d['relations'] if r['source']!=card];d['counts']['relations']=len(d['relations'])
        self.edit('learning-package.json',change);self.rejected('MISSING_REQUIRED_RELATION')

    def test_locator_wrong_id(self):
        def change(d):
            e=next(e for e in d['entities'] if e['kind']=='question');e['locator']['jsonPointer']='/questions/1'
        self.edit('learning-package.json',change);self.rejected('LOCATOR_ID_MISMATCH')

    def test_canonical_official_and_rights_escalations(self):
        original=json.loads((self.base/'learning-package.json').read_text())
        mutations=[lambda d:d.update(officialMappings=[{'id':'invented'}]),
                   lambda d:d['entities'][0].update(canonicalId='concept:invented'),
                   lambda d:d['relations'][0].update(canonicalRelationId='relation:invented'),
                   lambda d:d['assetReviewRecords'][0].update(status='APPROVED'),
                   lambda d:d.update(expertApproval='APPROVED'),
                   lambda d:d.update(publishable=True)]
        for mutation in mutations:
            with self.subTest(mutation=mutations.index(mutation)):
                p=copy.deepcopy(original);mutation(p)
                (self.base/'learning-package.json').write_text(json.dumps(p,ensure_ascii=False)+'\n')
                self.rejected('SCHEMA_INVALID')

    def test_sw_program_reclassified(self):
        self.edit('learning-package.json',lambda d:d['programme'].update(type='credential'))
        self.rejected('SCHEMA_INVALID')

    def test_status_completion_invented(self):
        path=self.root/'content/SEVEN_PROGRAMME_CONTENT_STATUS_20261025_V6.json'
        data=json.loads(path.read_text());data['totals']['completedProgrammes']=1
        path.write_text(json.dumps(data));self.rejected('SCHEMA_INVALID')

    def test_external_schema_retrieval_denied(self):
        self.edit('package.schema.json',lambda d:d.update({'$ref':'https://example.invalid/schema'}))
        self.rejected('EXTERNAL_SCHEMA_REF|PACKAGE_SCHEMA_CHANGED')


if __name__=='__main__':unittest.main()
