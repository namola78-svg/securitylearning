"""Focused negative/positive tests for the isolated input-stability successor slice.

No network, no source writes, no canonical/rights/publication promotion.
"""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from editorial_input_stability import compare_inputs  # noqa: E402

PATH = "content/drafts/info-process-engineer/c02/lesson.ko.md"
SHA = "a" * 64


def fixture():
    item = {"sha256": SHA, "kind": "file", "resolvedPath": "drafts/info-process-engineer/c02/lesson.ko.md"}
    return {
        "inputs": {PATH: item},
        "validators": {"scripts/editorial_input_stability.py": {"sha256": "b" * 64}},
        "contentFingerprintSha256": "c" * 64,
        "validatorFingerprintSha256": "d" * 64,
    }


class InputStabilitySuccessorTests(unittest.TestCase):
    def result(self, records):
        before = fixture()
        return compare_inputs(before, copy.deepcopy(before), records)

    def test_canonical_observation_passes(self):
        result = self.result([("gate", {PATH: SHA})])
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["errorCodes"], [])

    def test_windows_backslashes_are_normalized(self):
        result = self.result([("gate", {PATH.replace("/", "\\"): SHA})])
        self.assertEqual(result["status"], "PASS", result)

    def test_same_file_aliases_with_same_hash_pass(self):
        result = self.result([("first", {PATH: SHA}),
                              ("second", {PATH.replace("/", "\\"): SHA})])
        self.assertEqual(result["status"], "PASS", result)

    def test_same_file_aliases_with_different_hash_fail_closed(self):
        result = self.result([("first", {PATH: SHA}),
                              ("second", {PATH.replace("/", "\\"): "0" * 64})])
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("OBSERVED_INPUT_ALIAS_HASH_CONFLICT", result["errorCodes"])
        self.assertIn("GATE_INPUT_HASH_MISMATCH", result["errorCodes"])

    def test_invalid_paths_are_not_accepted_as_evidence(self):
        names = ("", "../secret.json", "content/../secret.json",
                 "content//drafts/file.json", "content/./file.json",
                 "/content/drafts/file.json", r"C:\secret.json",
                 r"\content\drafts\file.json", "content/drafts/\x00file.json",
                 "content/drafts/file.json/", r"content\drafts\..\secret.json")
        for name in names:
            with self.subTest(name=name):
                result = self.result([("gate", {name: SHA})])
                self.assertEqual(result["status"], "FAIL")
                self.assertIn("INVALID_OBSERVED_INPUT_PATH", result["errorCodes"])

    def test_nonstring_observation_key_is_rejected(self):
        result = self.result([("gate", {123: SHA})])
        self.assertIn("INVALID_OBSERVED_INPUT_PATH", result["errorCodes"])

    def test_unknown_but_well_formed_observed_path_fails_coverage(self):
        result = self.result([("gate", {"content/evidence/outside.json": SHA})])
        self.assertIn("INPUT_COVERAGE_GAP", result["errorCodes"])

    def test_wrong_hash_for_known_input_fails(self):
        result = self.result([("gate", {PATH: "0" * 64})])
        self.assertIn("GATE_INPUT_HASH_MISMATCH", result["errorCodes"])

    def test_change_after_snapshot_fails(self):
        before = fixture()
        after = copy.deepcopy(before)
        after["inputs"][PATH]["sha256"] = "0" * 64
        result = compare_inputs(before, after, [])
        self.assertIn("CONTENT_INPUT_CHANGED", result["errorCodes"])

    def test_validator_change_fails(self):
        before = fixture()
        after = copy.deepcopy(before)
        after["validators"]["scripts/editorial_input_stability.py"]["sha256"] = "0" * 64
        result = compare_inputs(before, after, [])
        self.assertIn("VALIDATOR_INPUT_CHANGED", result["errorCodes"])

    def test_observations_and_inventory_are_not_mutated(self):
        before = fixture()
        after = copy.deepcopy(before)
        observations = [("first", {PATH.replace("/", "\\"): SHA})]
        original = copy.deepcopy((before, after, observations))
        compare_inputs(before, after, observations)
        self.assertEqual((before, after, observations), original)

    def test_all_errors_remain_fail_closed(self):
        before = fixture()
        after = copy.deepcopy(before)
        after["inputs"][PATH]["sha256"] = "0" * 64
        result = compare_inputs(before, after, [
            ("one", {PATH: SHA}), ("two", {PATH.replace("/", "\\"): "0" * 64}),
            ("three", {"../escape.json": SHA})
        ])
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue({"CONTENT_INPUT_CHANGED", "OBSERVED_INPUT_ALIAS_HASH_CONFLICT",
                         "INVALID_OBSERVED_INPUT_PATH"}.issubset(set(result["errorCodes"])))


if __name__ == "__main__":
    unittest.main()
