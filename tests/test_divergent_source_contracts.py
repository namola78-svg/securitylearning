"""Offline divergence-gate contract tests, independent of remote source commits."""
import importlib.util
import json
from pathlib import Path
import unittest

PATH = Path(__file__).resolve().parents[1] / "scripts/audit_divergent_source_contracts.py"
spec = importlib.util.spec_from_file_location("divergence_gate", PATH)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class DivergenceContractTests(unittest.TestCase):
    def fixture_index(self):
        rows = []
        for i in range(17):
            f = {}
            for role in ("metadata", "lesson", "practice", "answers"):
                raw = f"module-{i}-{role}\n".encode()
                f[role] = {"path": f"drafts/c{i:02d}/{role}.txt", "blobSha": m.blob(raw)}
            rows.append({"files": f})
        return {"modules": rows}

    def fixture_v3(self):
        a, b, c = b"v2\n", b"verifier\n", b"* -text\n"
        obj = {"version": 3, "historicalPins": {
                "count": 1179, "modifiedHistoricalPinEntries": 0, "supersedesV2": False},
               "sourceContractV2": {"sha256": m.sha(a), "gitBlobSha": m.blob(a)},
               "verifier": {"sha256": m.sha(b), "gitBlobSha": m.blob(b)},
               "newFileHashes": {".gitattributes": {"gitBlobSha": m.blob(c)}},
               "authority": {"semanticApproval": "HOLD", "officialMappingApproval": "HOLD",
                             "rightsStatus": "UNKNOWN", "publicationDecision": "HOLD",
                             "publishable": False, "canonicalWrites": 0,
                             "learnerEvidenceWrites": 0}}
        return obj, a, b, c

    def test_classification_does_not_imply_merge(self):
        self.assertEqual(m.classify({"a","both"}, {"b","both"}),
                         {"both":["both"], "only170":["a"], "only176":["b"]})

    def test_no_same_path_is_not_semantic_approval(self):
        self.assertEqual(m.classify({"a"}, {"b"})["both"], [])

    def test_unsafe_paths_rejected(self):
        for path in ("", "../bad", "x/../y", "x//y", "C:/bad", "/tmp", "a\\b", "a/./b"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                m.safe_path(path)

    def test_duplicate_json_key_rejected(self):
        with self.assertRaisesRegex(ValueError, "DUPLICATE_JSON_KEY"):
            m.strict_json(b'{"x":1,"x":2}')

    def test_exact_68_module_files(self):
        obj = self.fixture_index()
        self.assertEqual(len(m.pinned_index(json.dumps(obj).encode())), 68)

    def test_duplicate_pinned_file_path_rejected(self):
        obj = self.fixture_index()
        obj["modules"][1]["files"]["lesson"]["path"] = obj["modules"][0]["files"]["lesson"]["path"]
        with self.assertRaisesRegex(ValueError, "DUPLICATE_PINNED_PATH"):
            m.pinned_index(json.dumps(obj).encode())

    def test_malformed_blob_sha_rejected(self):
        obj = self.fixture_index()
        obj["modules"][1]["files"]["metadata"]["blobSha"] = "0"*39
        with self.assertRaisesRegex(ValueError, "INVALID_GIT_BLOB_PIN"):
            m.pinned_index(json.dumps(obj).encode())

    def test_v3_bound_manifest_accepted(self):
        obj, a, b, c = self.fixture_v3()
        m.validate_v3(json.dumps(obj).encode(), a, b, c)

    def test_authority_promotion_rejected(self):
        obj, a, b, c = self.fixture_v3()
        obj["authority"]["publishable"] = True
        with self.assertRaisesRegex(ValueError, "AUTHORITY_PROMOTION"):
            m.validate_v3(json.dumps(obj).encode(), a, b, c)

    def test_v3_verifier_hash_drift_rejected(self):
        obj, a, b, c = self.fixture_v3()
        with self.assertRaisesRegex(ValueError, "V3_VERIFIER_BINDING_DRIFT"):
            m.validate_v3(json.dumps(obj).encode(), a, b"tamper", c)

if __name__ == "__main__":
    unittest.main()
