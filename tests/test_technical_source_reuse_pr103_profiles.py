"""Explicit profile selection cannot turn a changed baseline into approval."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import technical_source_reuse_profiles as review


class TechnicalSourceReuseProfileTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in review.INPUTS | {review.REVIEW, review.PR103_REVIEW}:
            p = self.root / name
            p.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, p)
        self.path = self.root / review.PR103_REVIEW
        self.packet = json.loads(self.path.read_text())

    def save(self):
        self.path.write_text(json.dumps(self.packet, ensure_ascii=False, indent=2) + "\n")

    def reject(self, code, **kwargs):
        result = review.check(self.root, **{"profile": "pr103", **kwargs})
        self.assertEqual(result["status"], "FAIL", result)
        self.assertIn(code, {e["code"] for e in result["errors"]}, result)
        self.assertFalse(result["publishable"])
        self.assertEqual(result["rightsStatus"], "UNKNOWN")
        self.assertEqual(result["publicationDecision"], "HOLD")
        return result

    def test_default_profile_never_falls_forward_to_pr103(self):
        result = review.check(self.root)
        self.assertEqual(result["profile"], "pr97")
        self.assertEqual(result["baseCommit"], review.BASE)
        self.assertEqual(result["errors"], [{"code": "REVIEW_INPUT_CHANGED", "at": p} for p in sorted(review.PR103_INPUT_PINS)])
        self.assertEqual(result["status"], "FAIL")

    def test_unknown_profile_fails_closed(self):
        self.reject("REVIEW_PROFILE_INVALID", profile="latest")

    def test_non_string_profile_fails_closed(self):
        self.reject("REVIEW_PROFILE_INVALID", profile=["pr103"])

    def test_pr103_cannot_select_historical_packet(self):
        self.reject("REVIEW_PROFILE_PATH_MISMATCH", review_path=review.REVIEW)

    def test_pr97_cannot_accept_pr103_packet(self):
        self.reject("REVIEW_FIELDS_INVALID", profile="pr97", review_path=review.PR103_REVIEW)

    def test_wrong_target_base_is_not_detected_or_repaired(self):
        self.packet["baseCommit"] = review.BASE
        self.save()
        self.reject("REVIEW_STATE_PROMOTION_OR_INVALID")

    def test_unknown_target_revision_is_rejected(self):
        self.packet["formatRevision"] = 3
        self.save()
        self.reject("REVIEW_STATE_PROMOTION_OR_INVALID")

    def test_original_packet_is_required_byte_for_byte(self):
        p = self.root / review.REVIEW
        p.write_bytes(p.read_bytes() + b"\n")
        self.reject("PRIOR_REVIEW_CHANGED")

    def test_missing_original_packet_does_not_fallback(self):
        (self.root / review.REVIEW).unlink()
        self.reject("REVIEW_INPUT_INVALID")

    def test_original_packet_symlink_is_rejected(self):
        p = self.root / review.REVIEW
        target = p.with_name("same-original.json")
        p.rename(target)
        p.symlink_to(target.name)
        self.reject("REVIEW_INPUT_INVALID")

    def test_prior_binding_cannot_claim_a_new_original(self):
        self.packet["priorReview"]["head"] = "0" * 40
        self.save()
        self.reject("PRIOR_REVIEW_BINDING_INVALID")

    def test_repinning_changed_checker_is_still_rejected(self):
        p = self.root / "scripts/content_integrity.py"
        p.write_bytes(p.read_bytes() + b"\n")
        raw = p.read_bytes()
        pin = next(p for p in self.packet["inputPins"] if p["path"] == "scripts/content_integrity.py")
        pin["sha256"] = hashlib.sha256(raw).hexdigest()
        pin["gitBlobSha"] = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        self.save()
        self.reject("PR103_PIN_BASELINE_CHANGED")

    def test_original_pairs_cannot_be_reinterpreted_by_new_notes(self):
        self.packet["pairs"][0]["scopeNotes"]["publisherVersion"] = "A different interpretation"
        self.save()
        self.reject("PR103_PAIR_BASELINE_CHANGED")

    def test_original_packet_change_during_read_is_observed(self):
        original = review.existing.Checker.technical_source
        changed = False
        def observe(checker, *args, **kwargs):
            nonlocal changed
            value = original(checker, *args, **kwargs)
            if not changed:
                p = self.root / review.REVIEW
                p.write_bytes(p.read_bytes() + b"\n")
                changed = True
            return value
        with patch.object(review.existing.Checker, "technical_source", observe):
            self.reject("PRIOR_REVIEW_CHANGED_DURING_READ")

    def test_cli_requires_explicit_pr103_selection(self):
        cmd = [sys.executable, "-B", str(ROOT / "scripts/technical_source_reuse_profiles.py"), "--root", str(self.root)]
        default = subprocess.run(cmd, capture_output=True, text=True)
        explicit = subprocess.run(cmd + ["--profile", "pr103"], capture_output=True, text=True)
        self.assertEqual(default.returncode, 1)
        self.assertEqual(explicit.returncode, 0, explicit.stderr)
        self.assertEqual(json.loads(default.stdout)["profile"], "pr97")
        self.assertEqual(json.loads(explicit.stdout)["profile"], "pr103")
        self.assertEqual(json.loads(explicit.stdout)["publicationDecision"], "HOLD")

    def test_cli_unknown_profile_is_not_silently_coerced(self):
        cmd = [sys.executable, "-B", str(ROOT / "scripts/technical_source_reuse_profiles.py"), "--profile", "latest"]
        value = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(value.returncode, 2)
        self.assertIn("invalid choice", value.stderr)
        self.assertFalse(value.stdout)

    def rewrite_module(self, change):
        name = "content/drafts/info-process-engineer/c04/module.json"
        path = self.root / name
        value = json.loads(path.read_text())
        change(value)
        path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
        raw = path.read_bytes()
        pin = next(p for p in self.packet["inputPins"] if p["path"] == name)
        pin.update(sha256=hashlib.sha256(raw).hexdigest(),
                   gitBlobSha=hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest())
        self.save()
        return value

    def test_even_harmless_c04_revision_cannot_be_reapproved_by_repin(self):
        self.rewrite_module(lambda m: m.update(revision="draft-5"))
        self.reject("PR103_PIN_BASELINE_CHANGED")

    def test_c04_historical_inspection_change_is_not_a_content_only_change(self):
        self.rewrite_module(lambda m: m["technicalSources"][0].update(inspectionStatus="FRESH_PRIMARY_VERIFIED"))
        self.reject("TECHNICAL_SOURCE_CAPTURE_REQUIRED")

    def test_c04_sync_alias_mutation_reuses_strengthened_source_checker(self):
        self.rewrite_module(lambda m: m["technicalSources"][1]["sourceReference"].update(sourceEntityId="editorial:reference:wrong"))
        self.reject("SOURCE_ID_ALIAS_MISMATCH")

    def test_c04_sync_entity_hash_cannot_be_accepted_by_repin(self):
        self.rewrite_module(lambda m: m["technicalSources"][1]["sourceReference"].update(entitySha256="0" * 64))
        self.reject("SOURCE_ENTITY_HASH_MISMATCH")

    def test_old_c04_pin_is_rejected_by_explicit_pr103(self):
        original = json.loads((self.root / review.REVIEW).read_text())
        name = "content/drafts/info-process-engineer/c04/module.json"
        old_pin = next(p for p in original["inputPins"] if p["path"] == name)
        self.packet["inputPins"] = [old_pin if p["path"] == name else p for p in self.packet["inputPins"]]
        self.save()
        self.reject("PR103_PIN_BASELINE_CHANGED")
        self.reject("REVIEW_INPUT_CHANGED")

    def test_changed_checker_without_repin_still_fails(self):
        path = self.root / "scripts/content_integrity.py"
        path.write_bytes(path.read_bytes() + b"\n")
        self.reject("REVIEW_INPUT_CHANGED")
        self.reject("CHECKER_INPUT_VERSION_MISMATCH")

    def test_c04_official_source_change_also_requires_separate_review(self):
        self.rewrite_module(lambda m: m["officialSourceRecords"].clear())
        self.reject("PR103_PIN_BASELINE_CHANGED")

    def test_legacy_command_remains_byte_preserved_and_rejects_both_changes(self):
        original = ROOT / "scripts/technical_source_reuse_review.py"
        self.assertEqual(hashlib.sha256(original.read_bytes()).hexdigest(),
                         "e98ec3d6f5fd01aa006eeeb2b3184ab2214953fd96b737f37b150861e0f704e7")
        result = subprocess.run([sys.executable, "-B", str(original), "--root", str(self.root)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        errors = json.loads(result.stdout)["errors"]
        self.assertEqual(errors, [{"code": "REVIEW_INPUT_CHANGED", "at": p}
                                  for p in sorted(review.PR103_INPUT_PINS)])


if __name__ == "__main__":
    unittest.main()
