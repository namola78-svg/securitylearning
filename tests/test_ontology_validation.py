import copy
import json
import sys
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from ontology_validation import (  # noqa: E402
    content_errors,
    evidence_projection_errors,
    find_credential_version_overlaps,
    group_progress_by_credential,
    is_active,
    mapping_errors,
    publishability_errors,
    relation_direction_errors,
    validate_progress_scope,
    validate_relation_contract,
    validate_dataset,
)


FIXTURE_PATH = ROOT / "ontology" / "fixtures" / "synthetic-concepts.json"


def fixture():
    return json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


class OntologyValidationTests(unittest.TestCase):
    def test_01_valid_synthetic_concepts_and_relations_pass(self):
        self.assertEqual(validate_dataset(fixture()), [])

    def test_02_duplicate_concept_id_is_rejected(self):
        data = fixture()
        data["concepts"].append(copy.deepcopy(data["concepts"][0]))
        self.assertIn("DUPLICATE_CONCEPT_ID", validate_dataset(data))

    def test_03_missing_concept_reference_is_rejected(self):
        data = fixture()
        data["relations"][0]["object"] = "concept:synthetic.missing"
        self.assertIn("DANGLING_CONCEPT_REFERENCE", validate_dataset(data))

    def test_04_reversed_relation_direction_is_rejected(self):
        edge = {"subject": "advanced", "object": "prerequisite"}
        self.assertEqual(relation_direction_errors(edge, "prerequisite", "advanced"), ["RELATION_DIRECTION_REVIEW_REQUIRED"])

    def test_05_approved_prerequisite_cycle_is_rejected(self):
        data = fixture()
        left, right = [item["id"] for item in data["concepts"][:2]]
        data["relations"] = [
            {"subject": left, "object": right, "type": "prerequisiteOf", "state": "EXPERT_APPROVED", "authority": "SYNTHETIC", "source": "fixture:1"},
            {"subject": right, "object": left, "type": "prerequisiteOf", "state": "EXPERT_APPROVED", "authority": "SYNTHETIC", "source": "fixture:2"},
        ]
        self.assertIn("PREREQUISITE_CYCLE", validate_dataset(data))

    def test_06_source_less_published_relation_is_rejected(self):
        data = fixture()
        relation = data["relations"][0]
        relation.update(state="PUBLISHABLE", source=None)
        self.assertIn("PUBLISHABLE_SOURCE_REQUIRED", validate_dataset(data))

    def test_07_unreviewed_automated_mapping_cannot_publish(self):
        self.assertIn("UNREVIEWED_MAPPING_NOT_PUBLISHABLE", mapping_errors({"origin": "automated", "state": "PUBLISHABLE", "source": "fixture:1"}))

    def test_08_rights_hold_content_cannot_publish(self):
        self.assertIn("RIGHTS_NOT_AUTHORIZED", content_errors({"publishable": True, "rights": "PENDING", "rightsEvidence": "fixture:rights"}))

    def test_09_out_of_period_criterion_is_not_current(self):
        version = {"validFrom": "2027-01-01", "validTo": "2030-01-01"}
        self.assertFalse(is_active(version, date(2026, 10, 14)))
        self.assertTrue(is_active(version, date(2027, 1, 1)))

    def test_10_progress_remains_separate_by_credential_version(self):
        grouped = group_progress_by_credential([
            {"credentialVersionId": "cv:security", "score": 0.8},
            {"credentialVersionId": "cv:processing", "score": 0.4},
        ])
        self.assertEqual(set(grouped), {"cv:security", "cv:processing"})
        self.assertEqual(len(grouped["cv:security"]), 1)
        self.assertEqual(len(grouped["cv:processing"]), 1)

    def test_11_publishable_transition_requires_server_verified_expert_approval(self):
        facts = {
            "source": {"reviewState": "SOURCE_VERIFIED", "validFrom": "2026-01-01", "validTo": "2027-01-01"},
            "sourceLocatorId": "loc:1",
            "datasetLane": "OPERATIONAL",
            "domainRangeValid": True,
        }
        errors = publishability_errors("EXPERT_APPROVED", "PUBLISHABLE", facts, date(2026, 10, 14))
        self.assertIn("EXPERT_APPROVAL_REQUIRED", errors)
        self.assertEqual(publishability_errors("PROPOSED", "PUBLISHABLE", facts, date(2026, 10, 14)), ["INVALID_REVIEW_STATE_TRANSITION"])

    def test_12_expired_source_blocks_publishing(self):
        facts = {
            "source": {"reviewState": "SOURCE_VERIFIED", "validFrom": "2024-01-01", "validTo": "2026-01-01"},
            "sourceLocatorId": "loc:1", "datasetLane": "OPERATIONAL", "domainRangeValid": True,
            "reviewerId": "reviewer:1", "approvalRationale": "reviewed",
        }
        self.assertIn("SOURCE_NOT_CURRENT", publishability_errors("EXPERT_APPROVED", "PUBLISHABLE", facts, date(2026, 10, 14)))

    def test_13_expired_rights_attestation_blocks_publishing(self):
        facts = {
            "recordKind": "content", "source": {"reviewState": "SOURCE_VERIFIED"},
            "sourceLocatorId": "loc:1", "datasetLane": "OPERATIONAL", "domainRangeValid": True,
            "reviewerId": "reviewer:1", "approvalRationale": "reviewed",
            "rights": {"state": "AUTHORIZED", "evidenceId": "evidence:1", "reviewerId": "reviewer:2", "effectiveFrom": "2025-01-01", "expiresAt": "2026-01-01"},
        }
        self.assertIn("RIGHTS_NOT_CURRENT", publishability_errors("EXPERT_APPROVED", "PUBLISHABLE", facts, date(2026, 10, 14)))

    def test_14_synthetic_assertion_cannot_be_published_to_operational_lane(self):
        facts = {
            "source": {"reviewState": "SOURCE_VERIFIED"}, "sourceLocatorId": "loc:1",
            "datasetLane": "SYNTHETIC", "domainRangeValid": True,
            "reviewerId": "reviewer:1", "approvalRationale": "reviewed",
        }
        self.assertIn("SYNTHETIC_PUBLICATION_BLOCKED", publishability_errors("EXPERT_APPROVED", "PUBLISHABLE", facts, date(2026, 10, 14)))

    def test_15_wrong_relation_endpoint_type_is_rejected(self):
        relation = {"contractVersion": 1, "contractDigest": "abc", "subjectKind": "content", "objectKind": "concept", "subject": "content:1", "object": "concept:1"}
        contract = {"version": 1, "digest": "abc", "subjectKind": "concept", "objectKind": "concept", "expectedOrientation": {"subject": "concept:1", "object": "concept:2"}}
        self.assertIn("RELATION_ENDPOINT_TYPE_MISMATCH", validate_relation_contract(relation, contract))

    def test_16_relation_contract_direction_change_cannot_revalidate_old_edges(self):
        relation = {"contractVersion": 1, "contractDigest": "old", "subjectKind": "concept", "objectKind": "concept", "subject": "concept:prerequisite", "object": "concept:advanced"}
        changed_contract = {"version": 2, "digest": "new", "subjectKind": "concept", "objectKind": "concept", "expectedOrientation": {"subject": "concept:advanced", "object": "concept:prerequisite"}}
        errors = validate_relation_contract(relation, changed_contract)
        self.assertIn("RELATION_CONTRACT_VERSION_MISMATCH", errors)
        self.assertIn("RELATION_DIRECTION_REVIEW_REQUIRED", errors)

    def test_17_withdrawn_evidence_makes_old_projection_stale(self):
        self.assertEqual(evidence_projection_errors({"inputGeneration": 4, "dirty": False}, current_generation=5), ["STALE_EVIDENCE_PROJECTION"])

    def test_18_progress_from_another_credential_is_rejected(self):
        rows = [{"credentialVersionId": "cv:security"}, {"credentialVersionId": "cv:processing"}]
        self.assertEqual(validate_progress_scope(rows, "cv:security"), ["CREDENTIAL_SCOPE_MISMATCH"])

    def test_19_overlapping_versions_for_one_credential_are_detected(self):
        versions = [
            {"id": "cv:one", "credentialId": "cred:x", "validFrom": "2025-01-01", "validTo": "2027-01-01"},
            {"id": "cv:two", "credentialId": "cred:x", "validFrom": "2026-06-01", "validTo": "2028-01-01"},
            {"id": "cv:other", "credentialId": "cred:y", "validFrom": "2026-06-01", "validTo": "2028-01-01"},
        ]
        self.assertEqual(find_credential_version_overlaps(versions), [("cv:one", "cv:two")])


if __name__ == "__main__":
    unittest.main()
