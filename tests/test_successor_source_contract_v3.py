"""Fail-closed micro-regressions for v3 source provenance separation.

These tests do not claim full legacy integration or publication approval.
"""
import copy
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import successor_source_contract_v3 as v3


class SuccessorSourceContractV3Tests(unittest.TestCase):
    def test_source_head_and_three_historical_coverage_sets_are_pinned(self):
        self.assertEqual(v3.SOURCE_HEAD,
                         "fb50b59d882680cf81c3bb22d573ab106a94625d")
        self.assertEqual([x[1] for x in v3.HISTORY], [1080, 1179, 1230])

    def test_source_candidates_are_exactly_ten_and_distinct(self):
        self.assertEqual(len(v3.CANDIDATE_BLOBS), 10)
        self.assertTrue(all(len(x) == 40 for x in v3.CANDIDATE_BLOBS.values()))
        self.assertEqual(len(set(v3.CANDIDATE_BLOBS)), 10)
        self.assertTrue(all(v3.safe_path(x) == x for x in v3.CANDIDATE_BLOBS))

    def test_no_historical_pin_is_superseded_or_legacy_pass_claimed(self):
        document = v3.contract_document()
        self.assertFalse(document["supersedesHistoricalPins"])
        self.assertFalse(document["legacyIntegrationGatesBypassed"])
        self.assertFalse(document["legacyIntegrationGatesClaimedPass"])
        self.assertEqual(document["authority"]["publicationDecision"], "HOLD")
        self.assertEqual(document["authority"]["rightsStatus"], "UNKNOWN")
        self.assertFalse(document["authority"]["publishable"])
        self.assertEqual(document["execution"]["canonicalWrites"], 0)

    def test_historical_original_requires_both_sha256_and_blob(self):
        good = b"historical original\n"
        pin = {"sha256": v3.sha256(good), "gitBlobSha": v3.blob_sha(good)}
        v3.verify_pinned(good, pin, "test/file")
        with self.assertRaisesRegex(ValueError, "HISTORICAL_PIN_MISMATCH"):
            v3.verify_pinned(good + b"x", pin, "test/file")
        for key, value in (("sha256", "0" * 64),
                           ("gitBlobSha", "0" * 40)):
            bad = dict(pin)
            bad[key] = value
            with self.assertRaisesRegex(ValueError, "HISTORICAL_PIN_MISMATCH"):
                v3.verify_pinned(good, bad, "test/file")

    def test_unsafe_nonportable_paths_are_not_accepted(self):
        for name in ("../escape", "a/../file", "a/./file", "a//file",
                     "C:/drive", "/absolute", r"a\win", "a/", "a/\0", ""):
            with self.subTest(name=name), self.assertRaises(ValueError):
                v3.safe_path(name)

    def test_strict_json_rejects_duplicate_key_and_nonfinite_values(self):
        with self.assertRaisesRegex(ValueError, "DUPLICATE_JSON_KEY"):
            v3.strict_json(b'{"status":"HOLD","status":"APPROVED"}')
        with self.assertRaisesRegex(ValueError, "NONFINITE_JSON_VALUE"):
            v3.strict_json(b'{"score":NaN}')

    def test_manifest_is_identical_to_compiled_contract(self):
        path = ROOT / v3.CONTRACT
        actual = v3.strict_json(path.read_bytes())
        self.assertEqual(actual, v3.contract_document())
        self.assertEqual(len(actual["candidateChanges"]), 10)

    def test_fake_human_or_rights_approval_must_not_equal_contract(self):
        required = v3.contract_document()
        for key, val in (("publicationDecision", "APPROVED"),
                         ("rightsStatus", "APPROVED"),
                         ("canonicalApproval", "APPROVED")):
            with self.subTest(key=key):
                forged = copy.deepcopy(required)
                forged["authority"][key] = val
                self.assertNotEqual(required, forged)

    def test_unlisted_or_changed_candidate_identity_must_not_equal_contract(self):
        required = v3.contract_document()
        altered = copy.deepcopy(required)
        altered["candidateChanges"][0]["candidateGitBlobSha"] = "0" * 40
        self.assertNotEqual(required, altered)
        appended = copy.deepcopy(required)
        appended["candidateChanges"].append({
            "path": "scripts/forged.py", "candidateGitBlobSha": "0" * 40})
        self.assertNotEqual(required, appended)


if __name__ == "__main__":
    unittest.main()
