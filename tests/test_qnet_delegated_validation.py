"""AI-authored recommendations must never become personal or canonical approval."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from qnet_review_validation import load_json
from qnet_worksheet_validation import DEFAULT_WORKSHEET, validate_worksheet
from qnet_delegated_validation import FIELDS, pending_view, validate_delegated


class QnetDelegatedTests(unittest.TestCase):
    def setUp(self):
        self.original = load_json(DEFAULT_WORKSHEET)
        self.data = copy.deepcopy(self.original)

    def deny(self, fragment=None):
        errors = validate_delegated(self.data)
        self.assertTrue(errors, 'Invalid delegated record passed')
        if fragment:
            self.assertTrue(any(fragment in error for error in errors), errors)

    def test_actual_source_is_valid_without_mutation_or_personal_attestation(self):
        before = DEFAULT_WORKSHEET.read_bytes()
        self.assertEqual(validate_delegated(self.data), [])
        self.assertEqual(self.data, self.original)
        self.assertEqual(DEFAULT_WORKSHEET.read_bytes(), before)
        for field in FIELDS:
            for row in self.data[field]:
                self.assertIsNone(row['humanReview']['decision'])
                self.assertFalse(row['delegatedAssessment']['isHumanPersonalAttestation'])

    def test_empty_gate_remains_strict_and_projection_is_still_pending(self):
        self.assertTrue(validate_worksheet(self.data))
        self.assertEqual(validate_worksheet(pending_view(self.data)), [])

    def test_assignment_does_not_let_named_reviewer_impersonate_ai_author(self):
        for key, value in (('assignedReviewerName', '다른 사람'), ('judgmentAuthor', '이기영'),
                           ('judgmentMethod', 'HUMAN_EXPERT_REVIEW'), ('nameBasis', 'VERIFIED_IDENTITY'),
                           ('personalHumanAttestation', 'ATTESTED'), ('delegationInstructionVerbatim', 'claimed approval')):
            with self.subTest(key=key):
                self.data = copy.deepcopy(self.original)
                self.data['reviewAssignment'][key] = value
                self.deny(':const')

    def test_each_category_requires_every_delegated_assessment(self):
        for field in FIELDS:
            with self.subTest(field=field):
                self.data = copy.deepcopy(self.original)
                del self.data[field][0]['delegatedAssessment']
                self.deny(':required')

    def test_each_category_rejects_wrong_author_method_name_and_date(self):
        for field in FIELDS:
            for key, value in (('judgmentAuthor', '이기영'), ('namedReviewer', 'Unknown'),
                               ('method', 'HUMAN_APPROVED'), ('recordedOn', '2026-10-21')):
                with self.subTest(field=field, key=key):
                    self.data = copy.deepcopy(self.original)
                    self.data[field][0]['delegatedAssessment'][key] = value
                    self.deny(':const')

    def test_approval_flags_fail_for_every_one_of_the_82_assessments(self):
        for field in FIELDS:
            for index in range(len(self.original[field])):
                for key in ('isHumanPersonalAttestation', 'isCanonicalApproval'):
                    with self.subTest(field=field, index=index, key=key):
                        self.data = copy.deepcopy(self.original)
                        self.data[field][index]['delegatedAssessment'][key] = True
                        self.deny(':const')

    def test_direct_human_fields_cannot_bypass_annotation_validation(self):
        for field in FIELDS:
            with self.subTest(field=field):
                self.data = copy.deepcopy(self.original)
                self.data[field][0]['humanReview'].update(reviewerName='이기영', decision='APPROVED')
                self.deny(':type')

    def test_rights_recommendation_cannot_grant_permission_or_legal_verification(self):
        for key, value in (('assessmentDecision', 'AUTHORIZED'), ('permissionGranted', True),
                           ('legalBasisAssessmentPerformed', True), ('recommendedPublicationDecision', 'PUBLISHABLE')):
            with self.subTest(key=key):
                self.data = copy.deepcopy(self.original)
                self.data['rightsReviewItems'][0]['delegatedAssessment'][key] = value
                self.deny(':const')

    def test_reference_roles_and_row_binding_are_checked(self):
        changes = (
            ('conceptReviewItems', [{'basisId': 'B99'}]),
            ('conceptReviewItems', [{'basisId': 'qnet-info-process-engineer-2026'}]),
            ('mappingReviewItems', [{'mappingCandidateRef': 'M02', 'sourceId': 'qnet-info-process-engineer-2026', 'pinpointOrigin': 'BASELINE_LOCATOR'}]),
            ('relationReviewItems', [{'relationCandidateRef': 'R02'}]),
            ('relationReviewItems', [{}]),
            ('boundaryReviewItems', [{'editorialPreparationRef': 'BR99-unknown'}]),
            ('rightsReviewItems', [{'rightsSubjectRef': 'B18', 'url': 'https://example.com/'}]),
        )
        for field, value in changes:
            with self.subTest(field=field, value=value):
                self.data = copy.deepcopy(self.original)
                self.data[field][0]['delegatedAssessment']['evidenceReferences'] = value
                self.deny('DELEGATED_EVIDENCE_REFERENCE_INVALID')

    def test_editorial_preparation_cannot_claim_human_approval_or_change_scope(self):
        for change in ('adopt', 'human', 'scope', 'boolean_alias'):
            with self.subTest(change=change):
                self.data = copy.deepcopy(self.original)
                p = self.data['editorialPreparations'][0]
                if change == 'adopt': p['adopted'] = True
                elif change == 'human': p['humanDecision']['reviewerName'] = '이기영'
                elif change == 'scope': p['preparedOptions'][1]['definitionKo'] += ' 처리량 전체.'
                else: p['adopted'] = 0
                self.deny('DELEGATED_EDITORIAL_PREPARATION_CHANGED')

    def test_preparation_ids_and_three_record_bindings_are_preserved(self):
        self.data['editorialPreparations'][0]['preparationId'] = []
        self.deny('DELEGATED_PREPARATION_IDS_CHANGED')
        for field, index in (('conceptReviewItems', 8), ('mappingReviewItems', 8), ('boundaryReviewItems', 0)):
            with self.subTest(field=field):
                self.data = copy.deepcopy(self.original)
                del self.data[field][index]['editorialPreparationRef']
                self.deny('DELEGATED_PREPARATION_BINDINGS_CHANGED')
        self.data = copy.deepcopy(self.original)
        self.data['conceptReviewItems'][0]['editorialPreparationRef'] = 'BR01-split-draft-2'
        self.deny('DELEGATED_PREPARATION_BINDINGS_CHANGED')

    def test_mapping_recommendation_and_unresolved_decision_cannot_contradict(self):
        self.data['mappingReviewItems'][0]['delegatedAssessment']['assessmentDecision'] = 'RECOMMEND_MAPPING'
        self.deny('DELEGATED_MAPPING_RECOMMENDATION_INCONSISTENT')
        self.data = copy.deepcopy(self.original)
        self.data['mappingReviewItems'][3]['delegatedAssessment']['recommendedMatchKind'] = 'UNRESOLVED'
        self.deny('DELEGATED_MAPPING_RECOMMENDATION_INCONSISTENT')

    def test_relation_direction_and_type_findings_match_core_relation(self):
        for key, value in (('recommendedRelationType', 'related'), ('structuralDirectionFinding', 'GENERAL_TO_SPECIFIC')):
            with self.subTest(key=key):
                self.data = copy.deepcopy(self.original)
                self.data['relationReviewItems'][0]['delegatedAssessment'][key] = value
                self.deny('DELEGATED_RELATION_CONTRACT_CHANGED')

    def test_option_references_are_local_disjoint_and_consistent_with_recommendation(self):
        for change in ('unknown', 'overlap', 'empty', 'wrong_decision'):
            with self.subTest(change=change):
                self.data = copy.deepcopy(self.original)
                a = self.data['boundaryReviewItems'][0]['delegatedAssessment']
                if change == 'unknown': a['recommendedOptionRefs'] = ['BR03-A']
                elif change == 'overlap': a['deferredOptionRefs'] = ['BR01-A']
                elif change == 'empty': a['recommendedOptionRefs'] = []
                else: a['assessmentDecision'] = 'REQUEST_REVISION'
                self.deny('DELEGATED_OPTION_')

    def test_summary_cannot_count_recommendations_as_human_canonical_or_rights_approval(self):
        for key, value in (('completedPersonalHumanAttestations', 82), ('canonicalApprovals', 62),
                           ('mappingPromotions', 38), ('reuseAuthorizations', 20),
                           ('completedMeaningAssessments', 63), ('completedRightsAssessments', 21)):
            with self.subTest(key=key):
                self.data = copy.deepcopy(self.original)
                self.data['delegatedAssessmentSummary'][key] = value
                self.deny(':const')

    def test_rationale_and_evidence_are_required_in_all_categories(self):
        for field in FIELDS:
            for key, value in (('rationale', ''), ('evidenceReferences', [])):
                with self.subTest(field=field, key=key):
                    self.data = copy.deepcopy(self.original)
                    self.data[field][0]['delegatedAssessment'][key] = value
                    self.deny()

    def test_unknown_fields_are_rejected_before_projection(self):
        for change in ('root', 'row', 'annotation'):
            with self.subTest(change=change):
                self.data = copy.deepcopy(self.original)
                if change == 'root': target = self.data
                elif change == 'row': target = self.data['conceptReviewItems'][0]
                else: target = self.data['conceptReviewItems'][0]['delegatedAssessment']
                target['humanApprovalId'] = 'claimed:approval'
                self.deny(':additionalProperties')

    def test_missing_assignment_and_summary_never_fall_back_to_an_empty_gate(self):
        for key in ('reviewAssignment', 'delegatedAssessmentSummary', 'editorialPreparations'):
            with self.subTest(key=key):
                self.data = copy.deepcopy(self.original)
                del self.data[key]
                self.deny(':required')

    def test_editorial_rationale_can_change_and_reordering_preserves_identity(self):
        self.data['conceptReviewItems'][0]['delegatedAssessment']['rationale'] = '추가 편집 검토 이유.'
        for field in FIELDS:
            self.data[field].reverse()
        self.assertEqual(validate_delegated(self.data), [])

    def test_cli_defaults_to_delegated_and_never_drops_annotations_silently(self):
        script = str(ROOT / 'scripts/qnet_worksheet_validation.py')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'worksheet.json'
            path.write_text(json.dumps(self.original), encoding='utf-8')
            result = subprocess.run([sys.executable, script, str(path)], capture_output=True, text=True, cwd=directory)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('QNET_DELEGATED_WORKSHEET_VALID', result.stdout)
            result = subprocess.run([sys.executable, script, str(path), '--mode', 'empty'], capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            path.write_text(json.dumps(pending_view(self.original)), encoding='utf-8')
            result = subprocess.run([sys.executable, script, str(path)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            path.write_text('{"x":0,"x":1}', encoding='utf-8')
            result = subprocess.run([sys.executable, script, str(path)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)


if __name__ == '__main__':
    unittest.main()
