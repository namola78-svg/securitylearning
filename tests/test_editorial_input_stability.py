"""Bind all observed reads to a stable, bounded content/validator inventory."""
import importlib.util
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import editorial_validation as validation
from content_schema_validation import EngineUnavailable
from editorial_input_stability import VALIDATOR_FILES, capture_inputs, compare_inputs

requires_engine = unittest.skipUnless(importlib.util.find_spec("jsonschema"), "NOT_RUN: pinned engine unavailable")


class EditorialInputStabilityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        shutil.copytree(ROOT / "content", self.root / "content")
        self.target = self.root / "content/drafts/info-process-engineer/c02/lesson.ko.md"

    def snapshot(self):
        return capture_inputs(self.root)

    def test_normal_inventory_is_deterministic_and_read_only(self):
        before = self.target.read_bytes()
        a, b = self.snapshot(), self.snapshot()
        self.assertEqual(a, b)
        self.assertEqual(len(a["validators"]), 14)
        self.assertGreaterEqual(len(a["inputs"]), 200)
        name = "content/drafts/info-process-engineer/c02/lesson.ko.md"
        result = compare_inputs(a, b, [("editorial", {name: a["inputs"][name]["sha256"]})])
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(before, self.target.read_bytes())

    def test_content_byte_change_is_rejected(self):
        a = self.snapshot()
        self.target.write_bytes(self.target.read_bytes() + b"\nchanged\n")
        result = compare_inputs(a, self.snapshot(), [])
        self.assertIn("CONTENT_INPUT_CHANGED", result["errorCodes"])

    def test_new_input_file_is_rejected(self):
        a = self.snapshot()
        (self.target.parent / "new-source.json").write_text("{}")
        self.assertEqual(compare_inputs(a, self.snapshot(), [])["status"], "FAIL")

    def test_removed_input_file_is_rejected(self):
        a = self.snapshot()
        self.target.unlink()
        self.assertEqual(compare_inputs(a, self.snapshot(), [])["status"], "FAIL")

    def test_new_module_file_is_rejected(self):
        a = self.snapshot()
        p = self.target.parent.parent / "new-module/module.json"
        p.parent.mkdir()
        p.write_text("{}")
        self.assertIn("CONTENT_INPUT_CHANGED", compare_inputs(a, self.snapshot(), [])["errorCodes"])

    def test_review_packet_change_is_rejected(self):
        a = self.snapshot()
        p = self.root / "content/validation/review/objective-variants.json"
        p.write_bytes(p.read_bytes() + b" ")
        self.assertEqual(compare_inputs(a, self.snapshot(), [])["status"], "FAIL")

    def test_same_bytes_symlink_retarget_is_rejected(self):
        a_file, b_file, link = [self.target.parent / n for n in ("a.txt", "b.txt", "alias.txt")]
        a_file.write_text("identical")
        b_file.write_text("identical")
        link.symlink_to(a_file.name)
        a = self.snapshot()
        link.unlink()
        link.symlink_to(b_file.name)
        self.assertEqual(compare_inputs(a, self.snapshot(), [])["status"], "FAIL")

    def test_broken_symlink_is_not_ignored(self):
        (self.target.parent / "broken.json").symlink_to("missing.json")
        with self.assertRaises(FileNotFoundError):
            self.snapshot()

    def test_escape_symlink_is_rejected_before_reading_outside_file(self):
        outside = self.root / "outside.txt"
        outside.write_text("sentinel")
        self.target.unlink()
        self.target.symlink_to(outside)
        original = Path.read_bytes
        def safe_read(path):
            if path.resolve() == outside:
                raise AssertionError("outside bytes read")
            return original(path)
        with patch.object(Path, "read_bytes", safe_read), self.assertRaises(ValueError):
            self.snapshot()

    def test_directory_symlink_is_rejected_before_traversing(self):
        directory = self.root / "content/validation/review"
        shutil.rmtree(directory)
        outside = self.root / "outside"
        outside.mkdir()
        directory.symlink_to(outside, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.snapshot()

    def test_observed_hash_cannot_disagree_with_initial_bytes(self):
        a = self.snapshot()
        name = "content/drafts/info-process-engineer/c02/lesson.ko.md"
        result = compare_inputs(a, a, [("gate", {name: "0" * 64})])
        self.assertIn("GATE_INPUT_HASH_MISMATCH", result["errorCodes"])

    def test_observed_input_outside_inventory_is_not_silently_accepted(self):
        a = self.snapshot()
        result = compare_inputs(a, a, [("gate", {"content/evidence/new-input.json": "0" * 64})])
        self.assertIn("INPUT_COVERAGE_GAP", result["errorCodes"])

    def test_generated_evidence_is_not_a_self_referential_input(self):
        a = self.snapshot()
        for name in ("content/evidence/new-result.json", "content/validation/evidence/new-result.json"):
            (self.root / name).write_text('{"status":"PASS"}')
        self.assertEqual(a, self.snapshot())

    def trusted_copy(self):
        trusted = self.root / "validator-copy"
        for name in VALIDATOR_FILES:
            path = trusted / name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, path)
        return trusted

    def test_validator_source_byte_change_is_rejected(self):
        trusted = self.trusted_copy()
        a = capture_inputs(self.root, trusted)
        p = trusted / "scripts/editorial_validation.py"
        p.write_bytes(p.read_bytes() + b"\n# altered validator\n")
        result = compare_inputs(a, capture_inputs(self.root, trusted), [])
        self.assertIn("VALIDATOR_INPUT_CHANGED", result["errorCodes"])

    def test_schema_and_lock_byte_change_is_rejected(self):
        for name in ("schema-engine-linux-cp312.lock", "editorial-integrity.schema.json"):
            with self.subTest(name=name):
                trusted = self.trusted_copy()
                a = capture_inputs(self.root, trusted)
                p = trusted / "content/validation" / name
                p.write_bytes(p.read_bytes() + b"\n")
                self.assertIn("VALIDATOR_INPUT_CHANGED", compare_inputs(a, capture_inputs(self.root, trusted), [])["errorCodes"])

    def test_fingerprint_does_not_depend_on_absolute_target_location(self):
        other = self.root / "other-copy"
        shutil.copytree(self.root / "content", other / "content")
        self.assertEqual(self.snapshot(), capture_inputs(other))

    @requires_engine
    def test_change_after_final_gate_cannot_leave_an_overall_pass(self):
        original = validation.check_security_review
        def mutate(root):
            result = original(root)
            self.target.write_bytes(self.target.read_bytes() + b"\nchanged after read\n")
            return result
        with patch.object(validation, "check_security_review", side_effect=mutate):
            result = validation.validate_editorial(self.root)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(all(result["gates"][key]["status"] == "PASS" for key in
                            ("editorial", "fullSchema", "objectiveReview", "securityReview")))
        self.assertIn("CONTENT_INPUT_CHANGED", result["gates"]["inputStability"]["errorCodes"])

    @requires_engine
    def test_new_actual_reference_in_excluded_evidence_requires_coverage_review(self):
        p = self.root / "content/evidence/uncovered-input.json"
        p.write_text('{"note":"test input, not runtime evidence"}')
        module_path = self.root / "content/drafts/info-process-engineer/c12/module.json"
        value = json.loads(module_path.read_text())
        value["files"]["uncoveredInput"] = "../../../evidence/uncovered-input.json"
        module_path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
        # Keep this an otherwise valid edit under the index's new byte binding.
        index_path = self.root / "content/CANDIDATE_MODULE_INDEX.json"
        index = json.loads(index_path.read_text())
        row = next(r for r in index["modules"] if r["candidateId"] == "C12")
        raw = module_path.read_bytes()
        row["files"]["metadata"]["blobSha"] = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        index_path.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n")
        result = validation.validate_editorial(self.root)
        self.assertEqual(result["gates"]["editorial"]["status"], "PASS", result)
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("INPUT_COVERAGE_GAP", result["gates"]["inputStability"]["errorCodes"])

    def test_invalid_initial_inventory_never_invokes_content_gates(self):
        self.target.unlink()
        self.target.symlink_to(self.root / "nonexistent")
        with patch.object(validation, "validate_repository", side_effect=AssertionError("must not run")), \
             patch.object(validation, "validate_full", side_effect=AssertionError("must not run")), \
             patch.object(validation, "check_packet", side_effect=AssertionError("must not run")), \
             patch.object(validation, "check_security_review", side_effect=AssertionError("must not run")):
            result = validation.validate_editorial(self.root)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["gates"]["inputStability"]["status"], "FAIL")
        self.assertTrue(all(result["gates"][k]["status"] == "NOT_RUN" for k in
                            ("editorial", "fullSchema", "objectiveReview", "securityReview")))

    def test_missing_engine_does_not_bypass_stability_check(self):
        with patch.object(validation, "validate_full", side_effect=EngineUnavailable("test engine unavailable")):
            result = validation.validate_editorial(self.root)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["gates"]["fullSchema"]["status"], "NOT_RUN")
        self.assertEqual(result["gates"]["inputStability"]["status"], "PASS")

    def test_cli_bad_inventory_is_failure_without_claiming_a_run(self):
        self.target.unlink()
        self.target.symlink_to(self.root / "nonexistent")
        run = subprocess.run([sys.executable, str(ROOT / "scripts/editorial_validation.py"),
                              "--root", str(self.root)], capture_output=True, text=True)
        self.assertEqual(run.returncode, 1, run.stderr)
        result = json.loads(run.stdout)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["gates"]["editorial"]["status"], "NOT_RUN")


if __name__ == "__main__":
    unittest.main()
