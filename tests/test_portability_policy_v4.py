"""Fail-closed synthetic regressions for isolated PR167/PR170 V4 policy gate."""
import importlib.util
import json
from pathlib import Path
import unittest

FILE = Path(__file__).resolve().parents[1] / "scripts/verify_portability_policy_v4.py"
spec = importlib.util.spec_from_file_location("portability_v4", FILE)
v4 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v4)

class PolicyV4Tests(unittest.TestCase):
    def test_pinned_transition_passes(self):
        v4.policy(b"# source\ncontent/** -text\n", b"* -text\n", b"* -text\n")

    def test_candidate_policy_must_match_exact_pinned_pr170_bytes(self):
        for bad in (b"* text\n", b"content/** -text\n", b"* -text\n*.json text\n"):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "V4_POLICY_NOT_PINNED_PR170"):
                v4.policy(b"content/** -text\n", b"* -text\n", bad)

    def test_source_policy_change_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "PR167_POLICY_DRIFT"):
            v4.policy(b"*.json -text\n", b"* -text\n", b"* -text\n")

    def test_exact_test_assertion_substitution(self):
        old = b'self.assertIn("content/** -text", attrs)\nx = f.read_text(encoding="utf-8")\n'
        new = old.replace(b'content/** -text', b'* -text')
        v4.test_contract(old, new)
        with self.assertRaisesRegex(ValueError, "UNEXPECTED_TEST_CONTRACT_DIFF"):
            v4.test_contract(old, new + b"# unexpected\n")

    def test_encoding_regression_is_rejected(self):
        old = b'self.assertIn("content/** -text", attrs)\nx = f.read_text()\n'
        new = old.replace(b'content/** -text', b'* -text')
        with self.assertRaisesRegex(ValueError, "IMPLICIT_ENCODING_REINTRODUCED"):
            v4.test_contract(old, new)

    def test_manifest_counts_and_duplicate_path_blocked(self):
        modules = []
        for i in range(17):
            files = {}
            for role in ("lesson", "practice", "answers", "metadata"):
                raw = f"source {i} {role}\n".encode()
                files[role] = {"path":f"drafts/c{i:02d}/{role}.txt",
                               "blobSha":v4.blob(raw)}
            modules.append({"files": files})
        value = {"modules":modules}
        self.assertEqual(len(v4.pins(json.dumps(value).encode())), 68)
        value["modules"][1]["files"]["lesson"]["path"] = value["modules"][0]["files"]["lesson"]["path"]
        with self.assertRaisesRegex(ValueError, "DUPLICATE_INDEX_PATH"):
            v4.pins(json.dumps(value).encode())

    def test_v3_authority_escalation_and_duplicate_json_blocked(self):
        attr = b"* -text\n"
        v3 = {"version":3,
              "historicalPins":{"count":1179,"modifiedHistoricalPinEntries":0,"supersedesV2":False},
              "newFileHashes":{".gitattributes":{"gitBlobSha":v4.blob(attr)}},
              "authority":{"semanticApproval":"HOLD","officialMappingApproval":"HOLD",
                           "rightsStatus":"UNKNOWN","publicationDecision":"HOLD",
                           "publishable":False,"canonicalWrites":0,"learnerEvidenceWrites":0}}
        v4.check_v3(json.dumps(v3).encode(), attr)
        v3["authority"]["publishable"] = True
        with self.assertRaisesRegex(ValueError, "AUTHORITY_ESCALATION"):
            v4.check_v3(json.dumps(v3).encode(), attr)
        with self.assertRaisesRegex(ValueError, "DUPLICATE_JSON_KEY"):
            v4.strict_json(b'{"x":1,"x":2}')

if __name__ == "__main__":
    unittest.main()
