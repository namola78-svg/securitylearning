"""Offline regressions for the C02 validator's relation classification."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

VALIDATOR = Path(__file__).resolve().parents[1] / "scripts/validate_c02_navigation_overlay.py"
SPEC = importlib.util.spec_from_file_location("validate_c02_navigation_overlay", VALIDATOR)
validator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validator)


class C02RelationClassificationTests(unittest.TestCase):
    def setUp(self):
        self.nodes = {"q": {"kind": "question"}, "e": {"kind": "explanation"},
                      "o": {"kind": "objective"}}

    def test_valid_question_explanation(self):
        self.assertEqual(validator.classify_relation("q", "hasExplanation", "e", self.nodes), [])

    def test_dangling_is_not_misclassified_as_unsupported(self):
        self.assertEqual(validator.classify_relation("q", "hasExplanation", "missing", self.nodes), ["DANGLING"])

    def test_unrecognized_predicate_is_rejected(self):
        self.assertEqual(validator.classify_relation("q", "inventedPredicate", "e", self.nodes), ["UNSUPPORTED_RELATION"])

    def test_wrong_direction_is_rejected(self):
        self.assertEqual(validator.classify_relation("e", "hasExplanation", "q", self.nodes), ["WRONG_DIRECTION"])

    def test_git_blob_hash_uses_canonical_lf_for_windows_checkouts(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "source.json"
            path.write_bytes(b"{\r\n  \"ok\": true\r\n}\r\n")
            self.assertEqual(validator.git_blob_sha(path),
                             "0287aedde69eac0ebadeb22c989068e377b4aa61")


if __name__ == "__main__":
    unittest.main()
