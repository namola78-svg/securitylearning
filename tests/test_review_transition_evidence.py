"""All approvals here are invented test events, never expert attestations.

No real person's name, approval, authentication, or publication right is created.
"""

import copy
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from ontology_validation import publishability_errors  # noqa: E402

TODAY = date(2026, 10, 23)


def test_only_facts():
    binding = {"recordId": "test:assertion", "recordVersion": "test-v1",
               "recordDigest": "a" * 64}
    return {
        **binding, "datasetLane": "SYNTHETIC", "recordKind": "content",
        "automationOrigin": True, "domainRangeValid": True,
        "sourceLocatorId": "test:locator",
        "source": {"id": "test:source", "kind": "OFFICIAL", "publisher": "Test publisher",
                   "url": "https://example.invalid/test-source", "sha256": "b" * 64,
                   "reviewState": "SOURCE_VERIFIED", "validFrom": "2026-01-01",
                   "validTo": "2027-01-01", "recheckDue": "2026-12-01"},
        "sourceLocator": {"id": "test:locator", "sourceId": "test:source",
                          "sourceDigest": "b" * 64, "pinpoint": "test page 1, section 2"},
        "sourceEvidence": {**binding, "evidenceId": "test:source-evidence",
                           "kind": "SOURCE_ASSERTION_VERIFICATION", "method": "DOCUMENT_INSPECTION",
                           "verifiedOn": "2026-10-22", "inspectedScope": "Test assertion at locator",
                           "sourceId": "test:source", "sourceDigest": "b" * 64,
                           "sourceLocatorId": "test:locator"},
        "humanApprovalId": "test:approval", "reviewerId": "test:invented-human",
        "approvalRationale": "Test-only semantic decision",
        "humanApproval": {**binding, "approvalId": "test:approval", "reviewerId": "test:invented-human",
                          "rationale": "Test-only semantic decision", "evidenceId": "test:direct-event",
                          "kind": "HUMAN_DIRECT_APPROVAL", "actorType": "HUMAN", "method": "HUMAN_DIRECT",
                          "decision": "APPROVE", "scope": "SEMANTIC_ASSERTION", "approvedOn": "2026-10-23",
                          "evidenceOrigin": "SYNTHETIC_TEST_ONLY", "sourceEvidenceId": "test:source-evidence",
                          "sourceDigest": "b" * 64, "sourceLocatorId": "test:locator"},
        "rights": {"state": "UNKNOWN"},
    }


def transition(facts, target="EXPERT_APPROVED", *, allow_test=False, day=TODAY):
    current = {"SOURCE_VERIFIED": "PROPOSED", "EXPERT_APPROVED": "SOURCE_VERIFIED",
               "PUBLISHABLE": "EXPERT_APPROVED"}[target]
    return publishability_errors(current, target, facts, day, allow_synthetic_approval=allow_test)


class ReviewTransitionEvidenceTests(unittest.TestCase):
    def test_01_empty_facts_reject_both_intermediate_transitions(self):
        for target in ("SOURCE_VERIFIED", "EXPERT_APPROVED"):
            self.assertIn("SOURCE_EVIDENCE_REQUIRED", transition({}, target))

    def test_02_bound_source_evidence_passes_without_expert_or_rights_approval(self):
        facts = test_only_facts()
        for key in ("humanApproval", "humanApprovalId", "reviewerId", "approvalRationale"):
            del facts[key]
        self.assertEqual(transition(facts, "SOURCE_VERIFIED"), [])
        self.assertEqual(facts["rights"], {"state": "UNKNOWN"})
        self.assertIn("DIRECT_HUMAN_APPROVAL_REQUIRED", transition(facts))

    def test_03_document_status_is_not_assertion_evidence(self):
        for status in ("CATALOGUE_VERIFIED", "SOURCE_DOCUMENT_VERIFIED", "PROPOSED"):
            facts = test_only_facts()
            facts["source"]["reviewState"] = status
            self.assertIn("SOURCE_NOT_CURRENT", transition(facts, "SOURCE_VERIFIED"))

    def test_04_source_identity_fields_cannot_be_missing_or_malformed(self):
        for key in ("id", "sha256", "kind", "publisher", "url"):
            for value in (None, "", " ", True, [], {}):
                with self.subTest(key=key, value=value):
                    facts = test_only_facts()
                    facts["source"][key] = value
                    self.assertIn("SOURCE_IDENTITY_REQUIRED", transition(facts, "SOURCE_VERIFIED"))

    def test_05_catalogue_and_unsafe_source_identity_rejected(self):
        for value in ("http://example.invalid", "file:///test", "https://user:password@example.invalid",
                      "https://", "https://[bad", "catalogue-only"):
            facts = test_only_facts()
            facts["source"]["url"] = value
            self.assertIn("SOURCE_IDENTITY_REQUIRED", transition(facts, "SOURCE_VERIFIED"))
        facts["source"]["url"] = "https://example.invalid"
        facts["source"]["kind"] = "CATALOGUE"
        self.assertIn("SOURCE_IDENTITY_REQUIRED", transition(facts, "SOURCE_VERIFIED"))

    def test_06_locator_must_bind_exact_source_and_digest(self):
        for key in ("id", "sourceId", "sourceDigest", "pinpoint"):
            facts = test_only_facts()
            facts["sourceLocator"][key] = "" if key == "pinpoint" else "test:other"
            self.assertIn("SOURCE_LOCATOR_BINDING_REQUIRED", transition(facts, "SOURCE_VERIFIED"))

    def test_07_inspection_must_bind_assertion_version_and_document(self):
        for key in ("evidenceId", "kind", "method", "inspectedScope", "verifiedOn", "sourceId",
                    "sourceDigest", "sourceLocatorId", "recordId", "recordVersion", "recordDigest"):
            with self.subTest(key=key):
                facts = test_only_facts()
                del facts["sourceEvidence"][key]
                self.assertIn("SOURCE_ASSERTION_EVIDENCE_REQUIRED", transition(facts, "SOURCE_VERIFIED"))
                facts = test_only_facts()
                facts["sourceEvidence"][key] = "test:other" if key not in ("evidenceId", "inspectedScope") else " "
                self.assertIn("SOURCE_ASSERTION_EVIDENCE_REQUIRED", transition(facts, "SOURCE_VERIFIED"))

    def test_08_source_date_boundaries_are_half_open(self):
        for key, value in (("validFrom", "2026-10-24"), ("validTo", "2026-10-23"),
                           ("recheckDue", "2026-10-23"), ("validFrom", "bad"),
                           ("validTo", 42), ("recheckDue", [])):
            facts = test_only_facts()
            facts["source"][key] = value
            # An empty optional date follows the existing open-ended contract.
            if value == []:
                facts["source"][key] = ["bad"]
            self.assertIn("SOURCE_NOT_CURRENT", transition(facts, "SOURCE_VERIFIED"))
        self.assertEqual(transition(test_only_facts(), "SOURCE_VERIFIED", day=date(2026, 10, 23)), [])

    def test_09_source_inspection_date_must_be_valid_and_not_future(self):
        for value in (None, "", "2026-10-24", "2026-02-30", "20261022", True, {}, []):
            facts = test_only_facts()
            facts["sourceEvidence"]["verifiedOn"] = value
            self.assertIn("SOURCE_ASSERTION_EVIDENCE_REQUIRED", transition(facts, "SOURCE_VERIFIED"))

    def test_10_document_inspection_cannot_serve_as_direct_approval(self):
        facts = test_only_facts()
        facts["humanApproval"] = copy.deepcopy(facts["sourceEvidence"])
        self.assertIn("DIRECT_HUMAN_APPROVAL_REQUIRED", transition(facts, allow_test=True))

    def test_11_reviewer_name_and_legacy_ids_do_not_create_direct_event(self):
        facts = test_only_facts()
        del facts["humanApproval"]
        facts.update(reviewerName="Test-only named reviewer", authenticationStatus="VERIFIED",
                     humanReview=True, expertApproved=True)
        self.assertIn("DIRECT_HUMAN_APPROVAL_REQUIRED", transition(facts, allow_test=True))

    def test_12_ai_delegated_assessment_is_not_human_direct_approval(self):
        for method in ("AI_DELEGATED_BY_NAMED_REVIEWER", "AI", "DOCUMENT_INSPECTION"):
            facts = test_only_facts()
            facts["humanApproval"]["method"] = method
            self.assertIn("DIRECT_HUMAN_APPROVAL_REQUIRED", transition(facts, allow_test=True))
        facts = test_only_facts()
        del facts["humanApproval"]
        facts["delegatedAssessment"] = {"reviewerName": "Test reviewer", "decision": "APPROVE"}
        self.assertIn("DIRECT_HUMAN_APPROVAL_REQUIRED", transition(facts, allow_test=True))

    def test_13_all_direct_event_fields_are_required(self):
        for key in test_only_facts()["humanApproval"]:
            with self.subTest(key=key):
                facts = test_only_facts()
                del facts["humanApproval"][key]
                self.assertTrue(transition(facts, allow_test=True))

    def test_14_wrong_actor_decision_or_scope_rejected(self):
        for key, value in (("actorType", "AI"), ("decision", "HOLD"), ("decision", "REJECT"),
                           ("scope", "DOCUMENT_VERIFICATION"), ("kind", "AI_ASSESSMENT")):
            facts = test_only_facts()
            facts["humanApproval"][key] = value
            self.assertIn("DIRECT_HUMAN_APPROVAL_REQUIRED", transition(facts, allow_test=True))

    def test_15_direct_event_is_bound_to_exact_record_version(self):
        for key in ("recordId", "recordVersion", "recordDigest", "sourceEvidenceId", "sourceDigest", "sourceLocatorId"):
            facts = test_only_facts()
            facts["humanApproval"][key] = "other"
            self.assertIn("DIRECT_HUMAN_APPROVAL_REQUIRED", transition(facts, allow_test=True))

    def test_16_approval_cannot_predate_inspection_or_be_future(self):
        for value in ("2026-10-21", "2026-10-24", "bad", "20261023", True, None, []):
            facts = test_only_facts()
            facts["humanApproval"]["approvedOn"] = value
            self.assertIn("DIRECT_HUMAN_APPROVAL_REQUIRED", transition(facts, allow_test=True))

    def test_17_legacy_fields_cannot_disagree_with_direct_event(self):
        for key in ("humanApprovalId", "reviewerId", "approvalRationale"):
            facts = test_only_facts()
            facts[key] = "other"
            self.assertIn("DIRECT_HUMAN_APPROVAL_REQUIRED", transition(facts, allow_test=True))

    def test_18_synthetic_approval_requires_explicit_test_option(self):
        self.assertEqual(transition(test_only_facts()), ["SYNTHETIC_APPROVAL_NOT_AUTHORITY"])
        self.assertEqual(transition(test_only_facts(), allow_test=True), [])

    def test_19_test_option_cannot_approve_operational_record(self):
        facts = test_only_facts()
        facts["datasetLane"] = "OPERATIONAL"
        self.assertEqual(transition(facts, allow_test=True), ["SYNTHETIC_APPROVAL_NOT_AUTHORITY"])

    def test_20_real_world_claim_remains_unauthenticated(self):
        facts = test_only_facts()
        facts["datasetLane"] = "OPERATIONAL"
        facts["humanApproval"]["evidenceOrigin"] = "REAL_WORLD_CLAIM"
        for value in (None, "VERIFIED", True, {"verified": True}):
            facts["authenticationStatus"] = value
            facts["humanApproval"]["authenticationStatus"] = value
            self.assertEqual(transition(facts, allow_test=True), ["HUMAN_APPROVAL_AUTHENTICATION_UNVERIFIED"])

    def test_21_unknown_approval_origin_does_not_gain_authority(self):
        facts = test_only_facts()
        facts["humanApproval"]["evidenceOrigin"] = "UNKNOWN"
        self.assertIn("HUMAN_APPROVAL_AUTHENTICATION_UNVERIFIED", transition(facts, allow_test=True))

    def test_22_source_is_rechecked_at_expert_and_publication_stages(self):
        for target in ("EXPERT_APPROVED", "PUBLISHABLE"):
            facts = test_only_facts()
            facts["source"]["validTo"] = TODAY.isoformat()
            self.assertIn("SOURCE_NOT_CURRENT", transition(facts, target, allow_test=True))
            del facts["sourceEvidence"]
            self.assertIn("SOURCE_EVIDENCE_REQUIRED", transition(facts, target, allow_test=True))

    def test_23_test_approval_never_authorizes_publication(self):
        errors = transition(test_only_facts(), "PUBLISHABLE", allow_test=True)
        for code in ("SYNTHETIC_APPROVAL_NOT_AUTHORITY", "SYNTHETIC_PUBLICATION_BLOCKED", "RIGHTS_NOT_CURRENT"):
            self.assertIn(code, errors)

    def test_24_all_original_publication_guards_still_report_denials(self):
        facts = test_only_facts()
        facts.update(sourceLocatorId=None, domainRangeValid=False, reviewerId=None,
                     approvalRationale=None, humanApprovalId=None)
        facts["source"]["validTo"] = TODAY.isoformat()
        errors = transition(facts, "PUBLISHABLE")
        for code in ("SOURCE_NOT_CURRENT", "PUBLISHABLE_SOURCE_REQUIRED", "SYNTHETIC_PUBLICATION_BLOCKED",
                     "UNREVIEWED_MAPPING_NOT_PUBLISHABLE", "RELATION_ENDPOINT_TYPE_MISMATCH",
                     "RIGHTS_NOT_CURRENT", "EXPERT_APPROVAL_REQUIRED"):
            self.assertIn(code, errors)

    def test_25_each_rights_denial_survives_complete_test_event(self):
        for state in ("UNKNOWN", "PENDING", "DENIED", "RESTRICTED", "EXPIRED"):
            facts = test_only_facts()
            facts["rights"].update(state=state, evidenceId="test:rights", reviewerId="test:rights-reviewer")
            self.assertIn("RIGHTS_NOT_CURRENT", transition(facts, "PUBLISHABLE", allow_test=True))

    def test_26_expired_future_missing_and_malformed_rights_still_fail(self):
        for rights in (None, [], {"state": "AUTHORIZED"},
                       {"state": "AUTHORIZED", "evidenceId": "test:r", "reviewerId": "test:h", "expiresAt": "2026-10-23"},
                       {"state": "AUTHORIZED", "evidenceId": "test:r", "reviewerId": "test:h", "effectiveFrom": "2026-10-24"},
                       {"state": "AUTHORIZED", "evidenceId": "test:r", "reviewerId": "test:h", "expiresAt": "bad"}):
            facts = test_only_facts()
            facts["rights"] = rights
            self.assertIn("RIGHTS_NOT_CURRENT", transition(facts, "PUBLISHABLE"))

    def test_27_test_rights_positive_control_does_not_remove_other_guards(self):
        facts = test_only_facts()
        facts["rights"] = {"state": "AUTHORIZED", "evidenceId": "test:rights", "reviewerId": "test:rights-human"}
        errors = transition(facts, "PUBLISHABLE", allow_test=True)
        self.assertNotIn("RIGHTS_NOT_CURRENT", errors)
        self.assertIn("SYNTHETIC_PUBLICATION_BLOCKED", errors)
        self.assertIn("SYNTHETIC_APPROVAL_NOT_AUTHORITY", errors)

    def test_28_skips_reverse_terminal_and_same_state_are_invalid(self):
        for current, target in (("PROPOSED", "EXPERT_APPROVED"), ("PROPOSED", "PUBLISHABLE"),
                                ("SOURCE_VERIFIED", "PUBLISHABLE"), ("SOURCE_VERIFIED", "PROPOSED"),
                                ("REJECTED", "SOURCE_VERIFIED"), ("SUPERSEDED", "PUBLISHABLE"),
                                ("EXPERT_APPROVED", "EXPERT_APPROVED"), ("UNKNOWN", "SOURCE_VERIFIED")):
            self.assertEqual(publishability_errors(current, target, test_only_facts(), TODAY),
                             ["INVALID_REVIEW_STATE_TRANSITION"])

    def test_29_malformed_nested_evidence_fails_without_exception(self):
        for target in ("SOURCE_VERIFIED", "EXPERT_APPROVED", "PUBLISHABLE"):
            for key in ("source", "sourceLocator", "sourceEvidence", "humanApproval"):
                for value in (None, True, [], "test", 5):
                    facts = test_only_facts()
                    facts[key] = value
                    if key == "humanApproval" and target == "SOURCE_VERIFIED":
                        self.assertEqual(transition(facts, target), [])
                    else:
                        self.assertTrue(transition(facts, target))
        self.assertEqual(transition(None, "SOURCE_VERIFIED"), ["SERVER_FACTS_REQUIRED"])

    def test_30_failed_and_successful_checks_never_mutate_state_or_facts(self):
        for target in ("SOURCE_VERIFIED", "EXPERT_APPROVED", "PUBLISHABLE"):
            facts = test_only_facts()
            facts.update(reviewState="PROPOSED", publicationStatus="HOLD")
            before = copy.deepcopy(facts)
            transition(facts, target, allow_test=True)
            self.assertEqual(facts, before)
        facts = test_only_facts()
        del facts["sourceEvidence"]
        before = copy.deepcopy(facts)
        transition(facts, "SOURCE_VERIFIED")
        self.assertEqual(facts, before)

    def test_31_truthy_values_cannot_enable_test_approval(self):
        for value in ("true", 1, [True], {"enabled": True}):
            self.assertEqual(transition(test_only_facts(), allow_test=value),
                             ["SYNTHETIC_APPROVAL_NOT_AUTHORITY"])

    def test_32_ai_history_needs_a_separate_direct_event(self):
        facts = test_only_facts()
        facts["assessmentMethod"] = "AI_DELEGATED_BY_NAMED_REVIEWER"
        facts["delegatedAssessment"] = {"decision": "APPROVE", "actorType": "AI"}
        self.assertEqual(transition(facts, allow_test=True), [])
        del facts["humanApproval"]
        self.assertIn("DIRECT_HUMAN_APPROVAL_REQUIRED", transition(facts, allow_test=True))


if __name__ == "__main__":
    unittest.main()
