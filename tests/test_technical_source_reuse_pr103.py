"""Adversarial checks for a review-only link sidecar, not source approval."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import technical_source_reuse_profiles as review
from content_integrity import semantic_hash


class TechnicalSourceReuseReviewTests(unittest.TestCase):
    # The 38 existing scenarios now explicitly exercise the PR103 profile.
    # The original scenario file is also run unchanged on the PR97 fixture.
    PROFILE = "pr103"
    REVIEW_PATH = review.PR103_REVIEW

    def check(self, *args, **kwargs):
        return review.check(*args, profile=self.PROFILE, **kwargs)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        # Copy the fixed 16-input cohort, not the whole repository's content.
        for relative in sorted(review.INPUTS | {review.REVIEW, self.REVIEW_PATH}):
            destination = self.root / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, destination)
        self.packet_path = self.root / self.REVIEW_PATH
        self.packet = json.loads(self.packet_path.read_text())

    def save(self):
        self.packet_path.write_text(json.dumps(self.packet, ensure_ascii=False, indent=2) + "\n")

    def repin(self, relative):
        raw = (self.root / relative).read_bytes()
        pin = next(p for p in self.packet["inputPins"] if p["path"] == relative)
        pin["sha256"] = hashlib.sha256(raw).hexdigest()
        pin["gitBlobSha"] = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()

    def module(self, row=0):
        rel = self.packet["pairs"][row]["moduleFile"]
        return rel, json.loads((self.root / rel).read_text())

    def write_input(self, relative, data, repin=True):
        (self.root / relative).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        if repin:
            self.repin(relative)

    def reject(self, code):
        self.save()
        result = self.check(self.root)
        self.assertEqual(result["status"], "FAIL", result)
        self.assertIn(code, {e["code"] for e in result["errors"]}, result)
        self.assertFalse(result["publishable"])
        self.assertEqual(result["publicationDecision"], "HOLD")
        return result

    def test_baseline_7_pairs_14_records_7_holds_are_read_only(self):
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        with patch.object(socket, "socket", side_effect=AssertionError("network forbidden")), \
             patch.object(subprocess, "run", side_effect=AssertionError("execution forbidden")):
            result = self.check(self.root)
        self.assertEqual(result["status"], "PASS", result)
        self.assertEqual((result["pairsChecked"], result["inputFilesChecked"], result["existingTechnicalRecordsChecked"],
                          result["existingLocalSnapshotReferences"]), (7, 16, 14, 7))
        self.assertEqual(len(result["historicalCaptureHolds"]), 7)
        self.assertTrue(all(h["status"] == "HOLD" and h["snapshotValidation"] == "NOT_RUN" for h in result["historicalCaptureHolds"]))
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()})

    def test_missing_pair(self):
        self.packet["pairs"].pop()
        self.reject("REVIEW_PAIR_SET_INVALID")

    def test_duplicate_replaces_pair(self):
        self.packet["pairs"][-1] = copy.deepcopy(self.packet["pairs"][0])
        self.reject("REVIEW_PAIR_SET_INVALID")

    def test_unexpected_pair(self):
        self.packet["pairs"][0]["historical"]["localId"] = "N99"
        self.reject("REVIEW_PAIR_SET_INVALID")

    def test_pairs_wrong_type_fails_closed(self):
        self.packet["pairs"] = {}
        self.reject("REVIEW_PAIR_SET_INVALID")

    def test_approvals_cannot_be_promoted(self):
        for key, value in (("applyStatus", "APPLIED"), ("rightsStatus", "CLEARED"),
                ("officialMappingApproval", "APPROVED"), ("expertApproval", "APPROVED"),
                ("publicationDecision", "PUBLISH"), ("publishable", True), ("reviewState", "APPROVED")):
            with self.subTest(field=key):
                original = self.packet[key]
                self.packet[key] = value
                self.reject("REVIEW_STATE_PROMOTION_OR_INVALID")
                self.packet[key] = original

    def test_pair_scope_cannot_be_promoted(self):
        pair = self.packet["pairs"][0]
        for key, value in (("primaryBodyIdentity", "PROVEN"), ("publisherVersionIdentity", "PROVEN"),
                ("relation", "SAME_AS"), ("evidenceScope", "PRIMARY_SOURCE_BODY"),
                ("recordReplacementAllowed", True), ("expertApproval", "APPROVED"),
                ("publicationDecision", "PUBLISH"), ("publishable", True)):
            with self.subTest(field=key):
                original = pair[key]
                pair[key] = value
                self.reject("REVIEW_STATE_PROMOTION_OR_INVALID")
                pair[key] = original

    def test_false_cannot_be_integer_zero(self):
        self.packet["publishable"] = 0
        self.reject("REVIEW_STATE_PROMOTION_OR_INVALID")

    def test_historical_snapshot_cannot_be_promoted(self):
        self.packet["pairs"][0]["historical"]["snapshotValidation"] = "PASS"
        self.reject("REVIEW_STATE_PROMOTION_OR_INVALID")

    def test_unknown_claim_field_rejected(self):
        self.packet["pairs"][0]["freshPrimaryVerification"] = "PASS"
        self.reject("REVIEW_PAIR_FIELDS_INVALID")

    def test_base_commit_change(self):
        self.packet["baseCommit"] = "0" * 40
        self.reject("REVIEW_STATE_PROMOTION_OR_INVALID")

    def test_missing_input_pin(self):
        self.packet["inputPins"].pop()
        self.reject("INPUT_PIN_SET_INVALID")

    def test_duplicate_pin_replaces_required_input(self):
        self.packet["inputPins"][-1] = copy.deepcopy(self.packet["inputPins"][0])
        self.reject("INPUT_PIN_SET_INVALID")

    def test_actual_input_change_cannot_be_hidden(self):
        rel, module = self.module()
        module["titleKo"] += " changed"
        self.write_input(rel, module, repin=False)
        self.reject("REVIEW_INPUT_CHANGED")

    def test_relative_traversal_rejected(self):
        self.packet["pairs"][0]["moduleFile"] = "content/../outside.json"
        self.reject("REVIEW_INPUT_INVALID")

    def test_absolute_path_rejected(self):
        self.packet["pairs"][0]["moduleFile"] = str(self.root / self.packet["pairs"][0]["moduleFile"])
        self.reject("REVIEW_INPUT_INVALID")

    def test_review_path_cannot_escape_review_directory(self):
        result = self.check(self.root, "../outside.json")
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("REVIEW_PATH_INVALID", {e["code"] for e in result["errors"]})

    def test_symlink_rejected_even_with_same_bytes(self):
        rel = self.packet["pairs"][0]["capture"]["snapshotFile"]
        path = self.root / rel
        target = path.with_name("same-bytes.json")
        path.rename(target)
        path.symlink_to(target.name)
        self.reject("REVIEW_INPUT_INVALID")

    def test_missing_historical_source_row_after_input_repin(self):
        rel, module = self.module()
        module["technicalSources"] = [x for x in module["technicalSources"] if x["id"] != "N1"]
        self.write_input(rel, module)
        self.reject("REVIEW_SOURCE_ROW_MISSING_OR_AMBIGUOUS")

    def test_duplicate_local_source_id_after_input_repin(self):
        rel, module = self.module()
        module["technicalSources"].append(copy.deepcopy(module["technicalSources"][0]))
        self.write_input(rel, module)
        self.reject("DUPLICATE_ID")

    def test_legacy_inspection_change_still_rejected_after_all_rehashes(self):
        rel, module = self.module()
        module["technicalSources"][0]["inspectionStatus"] = "RELEVANT_BODY_READ"
        self.write_input(rel, module)
        historical = self.packet["pairs"][0]["historical"]
        historical["semanticSha256"] = semantic_hash(module["technicalSources"][0])
        historical["inspectionStatus"] = "RELEVANT_BODY_READ"
        self.reject("TECHNICAL_SOURCE_CAPTURE_REQUIRED")

    def test_legacy_display_status_cannot_lie(self):
        self.packet["pairs"][0]["historical"]["inspectionStatus"] = "BODY_READ"
        self.reject("HISTORICAL_INSPECTION_REWRITTEN")

    def test_wrong_sync_member_with_valid_other_reference(self):
        self.packet["pairs"][0]["sync"] = copy.deepcopy(self.packet["pairs"][1]["sync"])
        self.reject("REVIEW_SYNC_PAIR_MISMATCH")

    def test_record_pointer_must_be_actual_row(self):
        self.packet["pairs"][0]["historical"]["jsonPointer"] = "/technicalSources/1"
        self.reject("REVIEW_RECORD_POINTER_MISMATCH")

    def test_bundle_pointer_cannot_be_used_as_compact_snapshot_index(self):
        capture = self.packet["pairs"][0]["capture"]
        capture["localJsonPointer"] = capture["bundleJsonPointer"]
        self.reject("REVIEW_INPUT_INVALID")

    def test_wrong_bundle_pointer(self):
        self.packet["pairs"][0]["capture"]["bundleJsonPointer"] = "/entities/486"
        self.reject("REVIEW_BUNDLE_POINTER_MISMATCH")

    def test_wrong_capture_hash(self):
        self.packet["pairs"][0]["capture"]["entitySha256"] = "0" * 64
        self.reject("REVIEW_CAPTURE_HASH_MISMATCH")

    def test_library_version_is_not_interchangeable(self):
        self.packet["pairs"][0]["capture"]["libraryVersionId"] = "9"
        self.reject("REVIEW_CAPTURE_VERSION_MISMATCH")

    def test_library_modified_time_cannot_drift(self):
        self.packet["pairs"][0]["capture"]["libraryModifiedAt"] = "2026-10-25T00:00:00Z"
        self.reject("REVIEW_CAPTURE_VERSION_MISMATCH")

    def test_actual_sync_hash_failure_uses_existing_checker_after_repin(self):
        rel, module = self.module()
        source = next(x for x in module["technicalSources"] if x["id"] == "SYNC-N1")
        source["sourceReference"]["entitySha256"] = "0" * 64
        self.write_input(rel, module)
        self.packet["pairs"][0]["sync"]["semanticSha256"] = semantic_hash(source)
        self.reject("SOURCE_ENTITY_HASH_MISMATCH")

    def test_snapshot_array_hash_failure_after_repin(self):
        rel = self.packet["pairs"][0]["capture"]["snapshotFile"]
        snapshot = json.loads((self.root / rel).read_text())
        snapshot["entitiesSha256"] = "0" * 64
        self.write_input(rel, snapshot)
        self.reject("REVIEW_SNAPSHOT_HASH_MISMATCH")

    def test_snapshot_entity_edit_after_repin_does_not_pass(self):
        rel = self.packet["pairs"][0]["capture"]["snapshotFile"]
        snapshot = json.loads((self.root / rel).read_text())
        entity = next(x for x in snapshot["entities"] if x.get("sourceCode") == "N1")
        entity["title"] += " altered"
        snapshot["entitiesSha256"] = semantic_hash(snapshot["entities"])
        self.write_input(rel, snapshot)
        self.reject("SOURCE_ENTITY_HASH_MISMATCH")

    def test_captured_record_cannot_claim_fresh_web_inspection(self):
        pair = self.packet["pairs"][0]
        rel = pair["capture"]["snapshotFile"]
        snapshot = json.loads((self.root / rel).read_text())
        entity = next(x for x in snapshot["entities"] if x.get("sourceCode") == "N1")
        entity["inspectionInThisCompilation"] = "FRESH_PRIMARY_BODY_VERIFIED"
        digest = semantic_hash(entity)
        snapshot["entitiesSha256"] = semantic_hash(snapshot["entities"])
        self.write_input(rel, snapshot)
        module_rel, module = self.module()
        # C02 SYNC-N1 is the only local reference to this entity. Update every
        # mechanical hash so this probe tests the prohibited scope promotion.
        source = next(x for x in module["technicalSources"] if x["id"] == "SYNC-N1")
        source["sourceReference"]["entitySha256"] = digest
        self.write_input(module_rel, module)
        pair["capture"]["entitySha256"] = digest
        pair["sync"]["semanticSha256"] = semantic_hash(source)
        self.reject("REVIEW_CAPTURE_SCOPE_CHANGED")

    def test_existing_structure_checker_preserves_rights_gate(self):
        rel, module = self.module()
        source = next(x for x in module["technicalSources"] if x["id"] == "SYNC-N1")
        source["rightsStatus"] = "CLEARED"
        self.write_input(rel, module)
        self.packet["pairs"][0]["sync"]["semanticSha256"] = semantic_hash(source)
        self.reject("STRUCTURE_INVALID")

    def test_duplicate_json_member_fails_closed(self):
        self.packet_path.write_text('{"format": "x", "format": "y"}')
        result = self.check(self.root)
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("REVIEW_INPUT_INVALID", {e["code"] for e in result["errors"]})

    def test_input_change_during_check_is_observed(self):
        relative = self.packet["pairs"][0]["moduleFile"]
        original = review.existing.Checker.technical_source
        changed = False
        def observe(checker, *args, **kwargs):
            nonlocal changed
            result = original(checker, *args, **kwargs)
            if not changed:
                path = self.root / relative
                path.write_bytes(path.read_bytes() + b"\n")
                changed = True
            return result
        with patch.object(review.existing.Checker, "technical_source", observe):
            result = self.check(self.root)
        self.assertIn("REVIEW_INPUT_CHANGED_DURING_READ", {e["code"] for e in result["errors"]})

    def test_review_change_during_check_is_observed(self):
        original = review.existing.Checker.technical_source
        changed = False
        def observe(checker, *args, **kwargs):
            nonlocal changed
            result = original(checker, *args, **kwargs)
            if not changed:
                self.packet_path.write_bytes(self.packet_path.read_bytes() + b"\n")
                changed = True
            return result
        with patch.object(review.existing.Checker, "technical_source", observe):
            result = self.check(self.root)
        self.assertIn("REVIEW_PACKET_CHANGED_DURING_READ", {e["code"] for e in result["errors"]})

    def test_cli_success_and_missing_input_exit_codes(self):
        script = ROOT / "scripts/technical_source_reuse_profiles.py"
        command = [sys.executable, str(script), "--root", str(self.root), "--profile", self.PROFILE]
        good = subprocess.run(command, cwd=self.root, capture_output=True, text=True, check=False)
        self.assertEqual(good.returncode, 0, good.stderr)
        self.assertEqual(json.loads(good.stdout)["status"], "PASS")
        self.packet_path.unlink()
        missing = subprocess.run(command, cwd=self.root, capture_output=True, text=True, check=False)
        self.assertEqual(missing.returncode, 1, missing.stderr)
        self.assertEqual(json.loads(missing.stdout)["status"], "FAIL")


if __name__ == "__main__":
    unittest.main()
