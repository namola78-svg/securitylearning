import copy
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import sjq04_count_scope_review as v


class ReferenceRegression(unittest.TestCase):
    def setUp(self):
        self.docs = [v.read(n) for n in ('inputs/source-values.json', 'inputs/reference-projection.json',
            'inputs/concept-review.json', 'selected-originals.json', 'review-candidates.json')]

    def reject(self, change, reason=None):
        docs = copy.deepcopy(self.docs)
        change(*docs)
        with self.assertRaisesRegex(ValueError, reason or '.'):
            v.validate_documents(*docs)

    def test_valid_bounded_reference_graph(self):
        r = v.validate_documents(*self.docs)
        self.assertEqual((r['preservedIds'],r['declaredQuestionReferences']), (22,33))

    def test_original_prompt_change(self):
        self.reject(lambda s,p,r,o,c: s['records'][0]['value']['questions'][3].__setitem__('prompt','changed'))

    def test_original_answer_change(self):
        self.reject(lambda s,p,r,o,c: s['records'][0]['value']['questions'][3].__setitem__('answer','changed'))

    def test_original_explanation_change(self):
        self.reject(lambda s,p,r,o,c: s['records'][0]['value']['questions'][3].__setitem__('explanation','changed'))

    def test_original_criteria_change(self):
        self.reject(lambda s,p,r,o,c: s['records'][0]['value']['questions'][3]['answerCriteria'].pop())

    def test_original_question_id_change(self):
        self.reject(lambda s,p,r,o,c: s['records'][0]['value']['questions'][3].__setitem__('id','unknown'))

    def test_original_concept_definition_change(self):
        self.reject(lambda s,p,r,o,c: s['records'][8]['value'].__setitem__('definition','COUNT(*)'))

    def test_original_rowcount_reference_removed(self):
        self.reject(lambda s,p,r,o,c: s['records'][0]['value']['questions'][3]['conceptIds'].pop(0))

    def test_dangling_concept_reference(self):
        self.reject(lambda s,p,r,o,c: s['records'][0]['value']['questions'][0]['conceptIds'].__setitem__(0,'missing'), 'DANGLING_REFERENCE')

    def test_wrong_target_kind(self):
        self.reject(lambda s,p,r,o,c: s['records'][1]['value'].__setitem__('kind','Question'), 'TARGET_KIND')

    def test_duplicate_id(self):
        self.reject(lambda s,p,r,o,c: s['records'][0]['value']['queryCases'][1].__setitem__('id',s['records'][0]['value']['queryCases'][0]['id']), 'DUPLICATE')

    def test_projection_edge_removed(self):
        self.reject(lambda s,p,r,o,c: p['projectedReferences'].pop(), 'PROJECTION_CHANGED')

    def test_projection_pointer_changed(self):
        self.reject(lambda s,p,r,o,c: p['projectedReferences'][17].__setitem__('sourcePointer','/other'), 'PROJECTION_CHANGED')

    def test_projection_semantic_approval(self):
        self.reject(lambda s,p,r,o,c: p['projectedReferences'][17].__setitem__('semanticApproval',True), 'PROJECTION_CHANGED')

    def test_source_unit_hold_erased(self):
        self.reject(lambda s,p,r,o,c: p['sourceUnitDifferences'].pop(), 'SOURCE_UNIT_HOLD')

    def test_r09_reclassified(self):
        self.reject(lambda s,p,r,o,c: r['candidates'][8].__setitem__('candidateKind','SHARED_CORE_CANDIDATE'))

    def test_r09_source_pointer_changed(self):
        self.reject(lambda s,p,r,o,c: r['candidates'][8]['preservedReferenceEvidence'].__setitem__('pointer','/wrong'))

    def test_candidate_fake_approval(self):
        self.reject(lambda s,p,r,o,c: c.__setitem__('reviewer','invented'), 'GUARD_CHANGED')

    def test_candidate_publish_promoted(self):
        self.reject(lambda s,p,r,o,c: c.__setitem__('publishable',True), 'GUARD_CHANGED')

    def test_official_mapping_added(self):
        self.reject(lambda s,p,r,o,c: c['officialMappings'].append({'fake':'mapping'}), 'GUARD_CHANGED')

    def test_rights_approval_invented(self):
        self.reject(lambda s,p,r,o,c: c.__setitem__('rightsStatus','VERIFIED'), 'GUARD_CHANGED')

    def test_source_patch_forbidden(self):
        self.reject(lambda s,p,r,o,c: c['sourceEdits'].append({'op':'replace'}), 'WOULD_APPLY')

    def test_narrower_rowcount_relation_forbidden(self):
        self.reject(lambda s,p,r,o,c: c['comparisonOptions'][1]['newConcepts'][0].__setitem__('broader',v.ROWCOUNT), 'SEMANTIC_RELATION')

    def test_new_concept_uses_existing_id(self):
        self.reject(lambda s,p,r,o,c: c['comparisonOptions'][1]['newConcepts'][0].__setitem__('candidateKey',v.ROWCOUNT), 'NAMESPACE')

    def test_candidate_overlay_target_missing(self):
        self.reject(lambda s,p,r,o,c: c['comparisonOptions'][1]['referenceOverlay'][0].__setitem__('target','missing'), 'OVERLAY_CHANGED')

    def test_count_dml_boundary_removed(self):
        self.reject(lambda s,p,r,o,c: c['comparisonOptions'][1]['newConcepts'][0]['excludedScope'].remove('DML_AFFECTED_ROWS'), 'BOUNDARIES')

    def test_scoring_silently_applied(self):
        self.reject(lambda s,p,r,o,c: c['clarificationCandidate'].__setitem__('appliedToScoring',True), 'SCORING_CHANGED')

    def test_objective_replacement_forbidden(self):
        self.reject(lambda s,p,r,o,c: c['objectiveCandidate'].__setitem__('replacesObjectiveId','original'), 'OBJECTIVE_REPLACED')

    def test_original_fixture_approval_forbidden(self):
        self.reject(lambda s,p,r,o,c: c['preservedJoinHolds'].__setitem__('originalFixtureBytesAvailable',True), 'BYTE_HOLD')

    def test_expert_decision_invented(self):
        self.reject(lambda s,p,r,o,c: c['expertQuestions'][0].__setitem__('decision','APPROVED'), 'EXPERT_DECISION')

    def test_global_closure_claim_forbidden(self):
        self.reject(lambda s,p,r,o,c: c.__setitem__('globalReferenceClosureVerified',True), 'WOULD_APPLY')


class InputPins(unittest.TestCase):
    def test_exact_git_blobs_and_sha256(self):
        self.assertEqual(v.verify_pins(),13)

    def test_changed_input_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/v.BASE
            root.mkdir(parents=True)
            shutil.copy(v.ROOT/'inputs.json', root/'inputs.json')
            for item in v.read('inputs.json'):
                target=Path(tmp)/item['path'];target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy(v.REPO_ROOT/item['path'],target)
            with v.source_path(root,'inputs/source-values.json').open('ab') as f:
                f.write(b' ')
            with self.assertRaisesRegex(ValueError,'INPUT_CHANGED'):
                v.verify_pins(root)

    def test_pin_removed_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            data=v.read('inputs.json')
            data.pop()
            (root/'inputs.json').write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError,'INPUT_LOCK_CHANGED'):
                v.verify_pins(root)


class SchemaAndReviewBoundary(unittest.TestCase):
    def review_copy(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        root=Path(temp.name)
        for name in ('inputs.json','review.schema.json','review-candidates.json'):
            shutil.copy(v.ROOT/name,root/name)
        return root

    def change_candidate(self,root,fn):
        path=root/'review-candidates.json';data=json.loads(path.read_text());fn(data)
        path.write_text(json.dumps(data,ensure_ascii=False))

    def test_both_documents_pass_full_schema(self):
        self.assertEqual(v.validate_schemas()['documents'],2)

    def test_hidden_approval_property_is_rejected(self):
        root=self.review_copy()
        self.change_candidate(root,lambda d:d['comparisonOptions'][1]['newConcepts'][0].update(approved=True))
        with self.assertRaisesRegex(ValueError,'REVIEW_SCHEMA_INVALID'):v.validate_schemas(root)

    def test_missing_nested_hold_is_rejected(self):
        root=self.review_copy()
        self.change_candidate(root,lambda d:d['objectiveCandidate'].pop('expertApproval'))
        with self.assertRaisesRegex(ValueError,'REVIEW_SCHEMA_INVALID'):v.validate_schemas(root)

    def test_unapproved_exact_match_is_rejected(self):
        root=self.review_copy()
        self.change_candidate(root,lambda d:d['comparisonOptions'][1]['newConcepts'][0].update(exactMatch=v.ROWCOUNT))
        with self.assertRaisesRegex(ValueError,'REVIEW_SCHEMA_INVALID'):v.validate_schemas(root)

    def test_external_schema_reference_is_blocked(self):
        root=self.review_copy();path=root/'review.schema.json';data=json.loads(path.read_text())
        data['$defs']['candidates']['$ref']='https://invalid.example/schema.json'
        path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError,'external schema references'):v.validate_schemas(root)

    def test_handoff_matches_current_originals_and_candidates(self):
        self.assertEqual((v.ROOT/'handoff.ko.md').read_text(),v.render_handoff(v.read('selected-originals.json'),v.read('review-candidates.json')))

    def test_full_review_does_not_modify_input_or_candidate_bytes(self):
        names=[v.source_path(v.ROOT,p['local']) for p in v.read('inputs.json')]
        names += list(v.ROOT.glob('*'))
        before={p:p.read_bytes() for p in names if p.is_file()}
        self.assertEqual(v.run()['status'],'PASS')
        self.assertEqual(before,{p:p.read_bytes() for p in before})

    def test_duplicate_json_key_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'duplicate.json').write_text('{"publishable":false,"publishable":true}')
            with self.assertRaises(ValueError):v.read('duplicate.json',root)


class SqlBoundaryRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result=v.sql_observations()
        cls.o=cls.result['observations']

    def test_preserved_six_queries(self):
        self.assertEqual(self.result['preservedDisplayQueries'],6)

    def test_j05_groups(self):
        self.assertEqual(self.o['j05'],[['C1',2,2,1],['C2',1,0,0],['C3',1,0,0]])

    def test_grouped_result_length_differs(self):
        self.assertEqual((self.o['joinInputRows'],self.o['groupedOutputRows']), (4,3))

    def test_null_matched_value_is_not_missing_row(self):
        self.assertEqual(self.o['matchedNullable'],[[1,1,0]])

    def test_empty_input_with_and_without_grouping(self):
        self.assertEqual((self.o['emptyUngrouped'],self.o['emptyGrouped']), ([[0]],[]))

    def test_count_not_distinct_reviewer(self):
        self.assertEqual(self.o['duplicateReviewer'],[[2,1]])

    def test_fanout_overcounts_entity(self):
        self.assertEqual(self.o['fanout'],[[4,2]])

    def test_select_preserves_previous_dml_counter(self):
        self.assertEqual(self.o['previousDmlChanges'],self.o['changesAfterSelect'])
        self.assertTrue(self.result['sourceDataUnchanged'])


if __name__=='__main__':
    unittest.main(verbosity=2)
