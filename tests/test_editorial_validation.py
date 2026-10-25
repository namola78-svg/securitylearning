"""A valid schema cannot override a tampered required review ledger."""
import hashlib
import importlib.util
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

requires_engine = unittest.skipUnless(importlib.util.find_spec("jsonschema"), "NOT_RUN: pinned full schema engine unavailable")


class EditorialValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        shutil.copytree(ROOT / "content", self.root / "content")
        self.review = self.root / "content/validation/review"

    def change(self, path, callback):
        value = json.loads(path.read_text())
        callback(value)
        path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")

    @requires_engine
    def test_all_four_real_gates_pass_without_writes_network_or_execution(self):
        before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in self.root.rglob("*") if p.is_file()}
        with patch("socket.socket", side_effect=AssertionError("no network")), \
             patch("subprocess.Popen", side_effect=AssertionError("no examples")):
            result = validation.validate_editorial(self.root)
        self.assertEqual(result["status"], "PASS", result)
        self.assertEqual(set(result["gates"]), {"editorial", "fullSchema", "objectiveReview", "securityReview", "inputStability"})
        self.assertTrue(all(g["required"] and g["status"] == "PASS" for g in result["gates"].values()))
        self.assertEqual(result["gates"]["fullSchema"]["documents"], 71)
        self.assertEqual(result["gates"]["editorial"]["moduleAssets"], 843)
        self.assertEqual(result["gates"]["securityReview"]["newRuntimeExecutions"], 0)
        self.assertEqual(result["expertApproval"], "HOLD")
        self.assertEqual(result["rightsStatus"], "UNKNOWN")
        self.assertFalse(result["publishable"])
        self.assertEqual(before, {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in before})

    @requires_engine
    def test_objective_review_tamper_fails_even_when_full_schema_passes(self):
        self.change(self.review / "objective-variants.json",
                    lambda d: d["entries"][0]["humanReview"].update({"decision": "APPROVED"}))
        result = validation.validate_editorial(self.root)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["gates"]["objectiveReview"]["status"], "FAIL")
        self.assertEqual(result["gates"]["fullSchema"]["status"], "PASS")
        self.assertEqual(result["gates"]["securityReview"]["status"], "PASS")

    @requires_engine
    def test_security_review_tamper_fails_even_when_full_schema_passes(self):
        self.change(self.review / "security-annotations.json",
                    lambda d: d["annotations"][0]["humanReview"].update({"decision": "APPROVED"}))
        result = validation.validate_editorial(self.root)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["gates"]["securityReview"]["status"], "FAIL")
        self.assertEqual(result["gates"]["fullSchema"]["status"], "PASS")
        self.assertEqual(result["gates"]["objectiveReview"]["status"], "PASS")

    @requires_engine
    def test_markdown_only_tamper_is_a_required_failure(self):
        path = self.review / "security-annotations.md"
        path.write_text(path.read_text() + "\nUnrecorded approval\n")
        result = validation.validate_editorial(self.root)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["gates"]["securityReview"]["status"], "FAIL")
        self.assertEqual(result["gates"]["fullSchema"]["status"], "PASS")

    @requires_engine
    def test_missing_asset_unknown_rights_blocks_overall_pass(self):
        path = self.root / "content/drafts/info-process-engineer/c02/module.json"
        self.change(path, lambda d: d["assetReviewRecords"][0]["rights"].pop("status"))
        result = validation.validate_editorial(self.root)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["gates"]["editorial"]["status"], "FAIL")
        self.assertEqual(result["gates"]["fullSchema"]["status"], "FAIL")
        self.assertFalse(result["publishable"])

    @requires_engine
    def test_missing_selected_source_is_not_silently_excluded(self):
        (self.review / "security-annotations.source.v18.json").unlink()
        result = validation.validate_editorial(self.root)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["gates"]["securityReview"]["status"], "FAIL")
        self.assertEqual(result["gates"]["fullSchema"]["status"], "PASS")

    def test_unexpected_engine_failure_does_not_skip_remaining_gates(self):
        with patch.object(validation, "validate_full", side_effect=RuntimeError("simulated engine failure")):
            result = validation.validate_editorial(self.root)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["gates"]["fullSchema"], {"required": True, "status": "FAIL", "errorType": "RuntimeError"})
        self.assertEqual(result["gates"]["objectiveReview"]["status"], "PASS")
        self.assertEqual(result["gates"]["securityReview"]["status"], "PASS")

    def test_cli_without_site_packages_reports_not_run_and_nonzero(self):
        run = subprocess.run([sys.executable, "-S", str(ROOT / "scripts/editorial_validation.py"),
                              "--root", str(self.root)], capture_output=True, text=True)
        self.assertEqual(run.returncode, 2, run.stderr)
        result = json.loads(run.stdout)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["gates"]["fullSchema"]["status"], "NOT_RUN")
        self.assertEqual(result["gates"]["editorial"]["status"], "PASS")
        self.assertEqual(result["remoteCI"], "NOT_ASSESSED")
        self.assertFalse(result["publishable"])


if __name__ == "__main__":
    unittest.main()
