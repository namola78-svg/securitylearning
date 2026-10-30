"""Offline fail-closed contract tests for proposed V5 source selection."""
from __future__ import annotations
import copy
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "scripts/verify_v5_selection_preflight.py"
spec = importlib.util.spec_from_file_location("v5_gate", SRC)
v5 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v5)
MANIFEST = ROOT / v5.MANIFEST

class V5SelectionTests(unittest.TestCase):
    def setUp(self):
        self.fixture = v5.strict_json(MANIFEST.read_bytes())

    def test_original_selection_manifest_is_review_only(self):
        v5.gate_manifest(self.fixture)
        self.assertEqual(len(self.fixture["reviewCandidates"]), 9)
        self.assertEqual(len(self.fixture["referenceOnly"]), 4)
        self.assertTrue(all(r["carried"] is False for r in self.fixture["reviewCandidates"]))

    def test_authority_escalation_rejected(self):
        self.fixture["authority"]["publishable"] = True
        with self.assertRaisesRegex(ValueError, "AUTHORITY_ESCALATION"):
            v5.gate_manifest(self.fixture)

    def test_source_carry_flag_rejected(self):
        self.fixture["reviewCandidates"][0]["carried"] = True
        with self.assertRaisesRegex(ValueError, "V5_CARRY_OR_FIELDS_INVALID"):
            v5.gate_manifest(self.fixture)

    def test_duplicate_review_path_rejected(self):
        self.fixture["reviewCandidates"][1]["path"] = self.fixture["reviewCandidates"][0]["path"]
        with self.assertRaisesRegex(ValueError, "V5_ROW_SCOPE_OR_DUPLICATE"):
            v5.gate_manifest(self.fixture)

    def test_refonly_contract_not_promoted(self):
        self.fixture["referenceOnly"][0]["decision"] = "MERGE_APPROVED"
        with self.assertRaisesRegex(ValueError, "V5_DECISION_ESCALATION"):
            v5.gate_manifest(self.fixture)

    def test_source_sha_tamper_rejected(self):
        self.fixture["reviewCandidates"][0]["sourceBlobSha"] = "0" * 39
        with self.assertRaisesRegex(ValueError, "V5_BLOB_PIN_INVALID"):
            v5.gate_manifest(self.fixture)

    def test_historical_approval_claim_rejected(self):
        self.fixture["historicalPins"]["verifiedOnIntegratedHead"] = True
        with self.assertRaisesRegex(ValueError, "HISTORY_CLAIM_ESCALATION"):
            v5.gate_manifest(self.fixture)

    def test_unsupported_extra_source_rejected(self):
        self.fixture["reviewCandidates"].append({
            "path": "content/unapproved.json", "sourceBlobSha": "a"*40,
            "targetBlobSha": "b"*40, "decision": "REVIEW_HOLD", "carried": False})
        with self.assertRaisesRegex(ValueError, "V5_ROW_COUNT_DRIFT"):
            v5.gate_manifest(self.fixture)

    def test_evidence_promotion_rejected(self):
        self.fixture["evidence"]["actualCombinedHeadValidation"] = "PASS"
        with self.assertRaisesRegex(ValueError, "EVIDENCE_CLAIM_ESCALATION"):
            v5.gate_manifest(self.fixture)

    def test_strict_json_duplicate_keys_rejected(self):
        with self.assertRaisesRegex(ValueError, "DUPLICATE_JSON_KEY"):
            v5.strict_json(b'{"version":5,"version":6}')

if __name__ == "__main__":
    unittest.main()
