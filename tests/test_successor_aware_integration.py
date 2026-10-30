"""Fail-closed successor-aware provenance and semantic authority regressions."""
import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import successor_source_contract_v3 as v3
import successor_aware_integration as gate


def preflight_fixture():
    return {
        "status": "PASS_SCOPED_SUCCESSOR_GIT_PREFLIGHT",
        "sourceV3Head": gate.V3_HEAD,
        "sourceHead": v3.SOURCE_HEAD,
        "candidateHead": "a" * 40,
        "candidateVerifierBlob": "b" * 40,
        "historicalPathsChecked": 1230,
        "successorChangesChecked": 10,
        "manifestCounts": [1080, 1179, 1230],
        "historicalPinsRewritten": False,
        "legacyValidatorsModified": False,
        "legacyDirectPass": False,
        "rightsStatus": "UNKNOWN",
        "publicationDecision": "HOLD",
        "publishable": False,
        "canonicalWrites": 0,
        "learnerEvidenceWrites": 0,
    }


def model():
    return {
        "rightsStatus": "UNKNOWN", "publicationDecision": "HOLD",
        "publishable": False, "canonicalWrites": 0,
        "learnerEvidenceWrites": 0, "officialMappings": [],
        "reviewer": None, "decision": None,
        "semanticEquivalenceApproved": False,
        "expertApproval": "HOLD", "officialMappingApproval": "HOLD",
        "canonicalApproval": "HOLD",
    }


class SuccessorAwareIntegrationTests(unittest.TestCase):
    def test_parent_and_v3_heads_are_exact_and_files_are_additive_only(self):
        self.assertEqual(gate.PARENT_HEAD,
                         "f19076434df49a63cdfd1b7d8a0a14b35cdcc691")
        self.assertEqual(gate.V3_HEAD,
                         "90c436937a76c5b93b1d87211b1330558eb3e489")
        self.assertEqual(gate.ALLOWED_DIFF, {gate.SELF, gate.TEST})
        self.assertEqual(len(gate.LEGACY), 3)

    def test_historical_source_identity_uses_existing_v3_pins(self):
        self.assertEqual([x[1] for x in v3.HISTORY], [1080, 1179, 1230])
        self.assertEqual(len(v3.CANDIDATE_BLOBS), 10)
        self.assertTrue(gate.ALLOWED_DIFF.isdisjoint(v3.CANDIDATE_BLOBS))

    def test_successor_blob_applies_only_to_explicitly_pinned_changes(self):
        original = {"gitBlobSha": "c" * 40, "sha256": "d" * 64}
        self.assertEqual(gate.expected_blob("content/untouched.json", original),
                         "c" * 40)
        name = "scripts/editorial_review_handoff.py"
        self.assertEqual(gate.expected_blob(name, original),
                         v3.CANDIDATE_BLOBS[name])

    def test_held_model_unchanged_is_allowed(self):
        gate.check_held_model(model())
        for field in ("expertApproval", "officialMappingApproval",
                      "canonicalApproval"):
            changed = model()
            changed.pop(field)
            gate.check_held_model(changed)

    def test_approval_rights_publication_and_evidence_escalation_rejected(self):
        for name, changed_value in (
            ("rightsStatus", "APPROVED"),
            ("publicationDecision", "APPROVED"),
            ("publishable", True),
            ("canonicalWrites", 1),
            ("learnerEvidenceWrites", 1),
            ("officialMappings", [{"id": "forged"}]),
            ("expertApproval", "APPROVED"),
            ("officialMappingApproval", "APPROVED"),
            ("canonicalApproval", "APPROVED"),
            ("reviewer", "forged"),
            ("decision", "APPROVED"),
            ("semanticEquivalenceApproved", True),
        ):
            with self.subTest(field=name):
                bad = model()
                bad[name] = changed_value
                with self.assertRaisesRegex(ValueError,
                                            "MODEL_APPROVAL_ESCALATION|MODEL_REVIEW_OR_SEMANTIC_ESCALATION"):
                    gate.check_held_model(bad)

    def test_malformed_non_object_model_rejected(self):
        for bad in (None, [], "APPROVED", 3):
            with self.subTest(value=bad), self.assertRaises(ValueError):
                gate.check_held_model(bad)

    def test_native_rejects_preflight_that_is_not_pass(self):
        p = preflight_fixture()
        p["status"] = "NOT_RUN"
        with self.assertRaisesRegex(ValueError, "PREFLIGHT_MISSING_OR_FAILED"):
            gate.verify_native_archive(ROOT, p)

    def test_native_rejects_pin_count_and_manifest_regression(self):
        for name, value in (("historicalPathsChecked", 1229),
                            ("successorChangesChecked", 9),
                            ("manifestCounts", [1080, 1178, 1230])):
            with self.subTest(field=name):
                p = preflight_fixture()
                p[name] = value
                with self.assertRaisesRegex(ValueError, "PREFLIGHT_INTEGRITY"):
                    gate.verify_native_archive(ROOT, p)

    def test_native_rejects_fake_waivers_and_approvals(self):
        for name, value in (("historicalPinsRewritten", True),
                            ("legacyValidatorsModified", True),
                            ("legacyDirectPass", True),
                            ("rightsStatus", "APPROVED"),
                            ("publicationDecision", "APPROVED"),
                            ("publishable", True),
                            ("canonicalWrites", 1),
                            ("learnerEvidenceWrites", 1)):
            with self.subTest(field=name):
                p = preflight_fixture()
                p[name] = value
                with self.assertRaisesRegex(ValueError, "PREFLIGHT_INTEGRITY"):
                    gate.verify_native_archive(ROOT, p)

    def test_native_rejects_invalid_candidate_head(self):
        for bad in ("invalid", "A" * 40, "z" * 40, None):
            with self.subTest(head=bad):
                p = preflight_fixture()
                p["candidateHead"] = bad
                with self.assertRaisesRegex(ValueError, "BAD_CANDIDATE_HEAD"):
                    gate.verify_native_archive(ROOT, p)

    def test_native_rejects_changed_verifier_source_bytes(self):
        p = preflight_fixture()
        with self.assertRaisesRegex(ValueError, "NATIVE_VERIFIER_BYTES_CHANGED"):
            gate.verify_native_archive(ROOT, p)

    def test_native_rejects_missing_full_committed_git_tree(self):
        p = preflight_fixture()
        p["candidateVerifierBlob"] = v3.blob_sha(
            (ROOT / gate.SELF).read_bytes()
        )
        p["committedFiles"] = []
        p["committedFileCount"] = 0
        with self.assertRaisesRegex(
            ValueError, "INCOMPLETE_COMMITTED_FILE_INVENTORY"
        ):
            gate.verify_native_archive(ROOT, p)

    def test_native_gate_requires_full_tree_not_only_1230_pins(self):
        script = (ROOT / gate.SELF).read_text(encoding="utf-8")
        self.assertIn("NATIVE_COMMITTED_TREE_BLOB_CHANGED:", script)
        self.assertIn("NATIVE_COMMITTED_TREE_MODE_CHANGED:", script)
        self.assertIn("NATIVE_UNEXPECTED_OR_MISSING_FILES", script)
        self.assertIn("UNPINNED_CANDIDATE_TREE_DRIFT:", script)

    def test_schema_and_render_are_never_waived_by_preflight_only(self):
        src = Path(__file__).read_text(encoding="utf-8")
        self.assertIn("SUCCESSOR_INDEX_DRIFT:", Path(ROOT / gate.SELF).read_text(encoding="utf-8"))
        self.assertIn("SUCCESSOR_SCHEMA_INVALID:", Path(ROOT / gate.SELF).read_text(encoding="utf-8"))
        self.assertIn("SUCCESSOR_READER_DRIFT:", Path(ROOT / gate.SELF).read_text(encoding="utf-8"))
        self.assertIn("SUCCESSOR_LINKS_INVALID:", Path(ROOT / gate.SELF).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
