"""Composition regressions using fabricated memory-only review records.

The assigned name is required by the handoff contract; no test authenticates
that person or records their actual review, attestation, decision, or approval.
"""

from copy import deepcopy
from datetime import date, datetime, timezone
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import qnet_versioned_review as handoff  # noqa: E402
from ontology_validation import publishability_errors  # noqa: E402
from test_review_transition_evidence import test_only_facts  # noqa: E402

DAY = date(2026, 10, 23)
NOW = datetime(2026, 10, 23, tzinfo=timezone.utc)


class VersionedTransitionBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.document = handoff.load_json(ROOT / handoff.WORKSHEET)
        self.before = deepcopy(self.document)
        self.input_bytes = (ROOT / handoff.WORKSHEET).read_bytes()

    def tearDown(self):
        self.assertEqual(self.document, self.before)
        self.assertEqual((ROOT / handoff.WORKSHEET).read_bytes(), self.input_bytes)

    def fictional_submission(self, target='C12', decision='ACCEPT_DEFINITION'):
        submission = deepcopy(self.document)
        row = next(r for r in submission['reviewItems'] if r['subject']['targetId'] == target)
        row['humanReview'] = {
            'reviewerName': '이기영', 'reviewerOrganization': 'SYNTHETIC_TEST_ONLY',
            'reviewerExpertise': 'SYNTHETIC_TEST_ONLY', 'judgmentAuthor': '이기영',
            'method': 'HUMAN_DIRECT', 'reviewedAt': '2026-10-23T01:00:00+09:00',
            'decision': decision, 'rationale': 'SYNTHETIC_TEST_ONLY',
            'evidenceReferences': [{'reference': 'SYNTHETIC_TEST_ONLY',
                                    'pinpoint': 'fictional', 'reviewedScope': 'fictional'}],
            'reviewScope': {'included': 'fictional', 'excluded': 'fictional', 'unresolved': 'fictional'},
            'reviewedSubjectBinding': row['subjectBindingSha256'],
            'personalDirectReviewAttestation': True,
        }
        submission['completionSnapshot']['completedHumanReviews'] = 1
        result = handoff.validate(submission, root=ROOT, allow_recorded=True, now=NOW)
        self.assertEqual(result['completedHumanReviews'], 1)
        self.assertFalse(result['reviewerIdentityVerified'])
        self.assertEqual(result['humanApprovalsCreatedByValidator'], 0)
        return row['humanReview']

    def test_83_unwritten_rows_do_not_create_direct_approval(self):
        result = handoff.validate(self.document, root=ROOT, now=NOW)
        self.assertEqual(result['completedHumanReviews'], 0)
        self.assertEqual(len(self.document['reviewItems']), 83)
        for row in self.document['reviewItems']:
            with self.subTest(review_id=row['reviewId']):
                facts = test_only_facts()
                facts['datasetLane'] = 'OPERATIONAL'
                del facts['humanApproval']
                facts['humanReview'] = deepcopy(row['humanReview'])
                self.assertIn('DIRECT_HUMAN_APPROVAL_REQUIRED', publishability_errors(
                    'SOURCE_VERIFIED', 'EXPERT_APPROVED', facts, DAY))

    def test_complete_fictional_acceptance_record_is_not_an_approval_event(self):
        review = self.fictional_submission()
        facts = test_only_facts()
        facts['datasetLane'] = 'OPERATIONAL'
        facts['humanApproval'] = review
        self.assertIn('DIRECT_HUMAN_APPROVAL_REQUIRED', publishability_errors(
            'SOURCE_VERIFIED', 'EXPERT_APPROVED', facts, DAY))

    def test_complete_record_and_verified_flags_do_not_authenticate_event(self):
        facts = test_only_facts()
        facts['humanReview'] = self.fictional_submission()
        facts['datasetLane'] = 'OPERATIONAL'
        facts['humanApproval']['evidenceOrigin'] = 'REAL_WORLD_CLAIM'
        facts['authenticationStatus'] = 'VERIFIED'
        facts['humanApproval']['authenticationStatus'] = 'VERIFIED'
        self.assertEqual(publishability_errors('SOURCE_VERIFIED', 'EXPERT_APPROVED', facts, DAY),
                         ['HUMAN_APPROVAL_AUTHENTICATION_UNVERIFIED'])

    def test_complete_rights_review_does_not_grant_reuse_or_publication(self):
        facts = test_only_facts()
        facts['humanReview'] = self.fictional_submission('WR01', 'UNKNOWN')
        facts['rights'] = {'state': 'UNKNOWN'}
        errors = publishability_errors('EXPERT_APPROVED', 'PUBLISHABLE', facts, DAY,
                                      allow_synthetic_approval=True)
        self.assertIn('RIGHTS_NOT_CURRENT', errors)
        self.assertIn('SYNTHETIC_PUBLICATION_BLOCKED', errors)
        self.assertIn('SYNTHETIC_APPROVAL_NOT_AUTHORITY', errors)


if __name__ == '__main__':
    unittest.main()
