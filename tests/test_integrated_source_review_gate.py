"""Negative and scoped positive checks for the independent HOLD integration gate.

No network access, worktree mutation, or pretense of a legacy direct PASS.
"""
from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import integrated_source_review_gate as gate
import successor_source_contract_v3 as v3


def provenance():
    return {
        "status": "PASS_SCOPED_HISTORY_AND_SUCCESSOR_IDENTITY",
        "sourceHead": v3.SOURCE_HEAD, "verifiedHead": gate.V3_HEAD,
        "uniqueHistoricalPaths": 1230, "uniqueSuccessorPaths": 10,
        "historicalManifests": [
            {"historicalPinsVerified": n} for n in (1080, 1179, 1230)
        ],
        "legacyIntegrationGatesBypassed": False,
        "legacyIntegrationGatesClaimedPass": False,
        "supersedesHistoricalPins": False,
        "canonicalApproval": "HOLD", "expertApproval": "HOLD",
        "officialMappingApproval": "HOLD", "rightsStatus": "UNKNOWN",
        "publicationDecision": "HOLD", "publishable": False,
        "canonicalWrites": 0, "learnerEvidenceWrites": 0,
    }


def editorial():
    return {"status": "PASS", "exitCode": 0,
            "gates": {name: "PASS" for name in gate.EDITORIAL_REQUIRED},
            "publishable": False}


def blocked():
    return {name: gate.classify_legacy(
        name, 1, {"status": "FAIL", "error": values[1]}
    ) for name, values in gate.LEGACY_ERRORS.items()}


class IntegratedSourceReviewGateTests(unittest.TestCase):
    def result(self, provenance_override=None, editorial_override=None,
               legacy_override=None):
        return gate.compose(
            gate.V3_HEAD, "candidate-sha",
            provenance_override if provenance_override is not None else provenance(),
            editorial_override if editorial_override is not None else editorial(),
            legacy_override if legacy_override is not None else blocked(),
        )

    def test_valid_scoped_history_plus_editorial_is_hold_not_pass(self):
        result = self.result()
        self.assertEqual(result["status"], "HOLD_LEGACY_DIRECT_VALIDATION")
        self.assertEqual(result["historicalAndSuccessor"]["status"], "PASS")
        self.assertEqual(result["candidateEditorial"]["status"], "PASS")
        self.assertFalse(result["legacyDirectAllPass"])
        self.assertFalse(result["legacyGatesBypassed"])
        self.assertFalse(result["publishable"])
        self.assertEqual(result["canonicalApproval"], "HOLD")

    def test_original_legacy_pin_rejections_are_blocked_not_pass(self):
        for name, (_, error) in gate.LEGACY_ERRORS.items():
            result = gate.classify_legacy(name, 1, {"status": "FAIL", "error": error})
            self.assertEqual(result["status"], "BLOCKED_HISTORICAL_PIN")
            self.assertFalse(result["legacyDirectPass"])
            self.assertFalse(result["historicalOverride"])

    def test_legacy_success_is_not_silently_accepted(self):
        for name in gate.LEGACY_ERRORS:
            self.assertEqual(gate.classify_legacy(
                name, 0, {"status": "PASS"}
            )["status"], "UNEXPECTED_LEGACY_PASS")
            modified = blocked()
            modified[name] = gate.classify_legacy(name, 0, {"status": "PASS"})
            self.assertEqual(self.result(legacy_override=modified)["status"], "FAIL_CLOSED")

    def test_wrong_legacy_failure_cannot_be_relabelled_as_expected(self):
        for name in gate.LEGACY_ERRORS:
            wrong = blocked()
            wrong[name] = gate.classify_legacy(
                name, 1, {"status": "FAIL", "error": "SOURCE_CHANGED:other.py"})
            self.assertEqual(wrong[name]["status"], "FAIL_UNEXPECTED_LEGACY_RESULT")
            self.assertEqual(self.result(legacy_override=wrong)["status"], "FAIL_CLOSED")

    def test_missing_legacy_result_is_a_failure(self):
        partial = blocked()
        partial.pop("sevenPackageCompanions")
        self.assertEqual(self.result(legacy_override=partial)["status"], "FAIL_CLOSED")

    def test_history_pin_counts_and_identity_are_not_optional(self):
        for key, value in (("uniqueHistoricalPaths", 1229),
                           ("uniqueSuccessorPaths", 9),
                           ("verifiedHead", "other")):
            changed = provenance()
            changed[key] = value
            self.assertEqual(self.result(provenance_override=changed)["status"], "FAIL_CLOSED")
        changed = provenance()
        changed["historicalManifests"][1]["historicalPinsVerified"] = 1178
        self.assertEqual(self.result(provenance_override=changed)["status"], "FAIL_CLOSED")

    def test_no_historical_override_waiver_or_forged_approval(self):
        for key, value in (("supersedesHistoricalPins", True),
                           ("legacyIntegrationGatesBypassed", True),
                           ("legacyIntegrationGatesClaimedPass", True),
                           ("canonicalApproval", "APPROVED"),
                           ("expertApproval", "APPROVED"),
                           ("officialMappingApproval", "APPROVED"),
                           ("publicationDecision", "APPROVED"),
                           ("rightsStatus", "APPROVED"),
                           ("publishable", True),
                           ("canonicalWrites", 1),
                           ("learnerEvidenceWrites", 1)):
            with self.subTest(key=key):
                bad = provenance()
                bad[key] = value
                self.assertEqual(self.result(provenance_override=bad)["status"],
                                 "FAIL_CLOSED")

    def test_editorial_requires_five_real_passes_and_unknown_rights(self):
        valid = {
            "status": "PASS", "gates": {k: {"status": "PASS", "required": True}
                                      for k in gate.EDITORIAL_REQUIRED},
            "rightsStatus": "UNKNOWN", "publicationDecision": "HOLD",
            "publishable": False,
        }
        self.assertEqual(gate.classify_editorial(0, valid)["status"], "PASS")
        for replacement in ({"status": "FAIL"}, {"required": False}, {}):
            wrong = copy.deepcopy(valid)
            wrong["gates"]["securityReview"] = replacement
            self.assertEqual(gate.classify_editorial(0, wrong)["status"], "FAIL")
        promoted = copy.deepcopy(valid)
        promoted["publicationDecision"] = "APPROVED"
        self.assertEqual(gate.classify_editorial(0, promoted)["status"], "FAIL")
        self.assertEqual(gate.classify_editorial(1, valid)["status"], "FAIL")

    def test_no_candidate_editorial_evidence_means_no_scoped_hold(self):
        wrong = editorial()
        wrong["status"] = "FAIL"
        self.assertEqual(self.result(editorial_override=wrong)["status"], "FAIL_CLOSED")

    def test_unexpected_new_source_file_is_outside_whitelist(self):
        self.assertEqual(gate.EXTRA_PATHS, {
            "scripts/integrated_source_review_gate.py",
            "tests/test_integrated_source_review_gate.py"})
        self.assertEqual(gate.V3_HEAD,
                         "90c436937a76c5b93b1d87211b1330558eb3e489")
        self.assertEqual(len(gate.LEGACY_ERRORS), 3)


if __name__ == "__main__":
    unittest.main()
