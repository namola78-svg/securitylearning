"""Pending review evidence remains complete, current and explicitly unapproved."""

import copy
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
from editorial_review_handoff import build_packet, check_packet, render_markdown  # noqa: E402
from content_integrity import strict_json  # noqa: E402


class EditorialReviewHandoffTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.expected = build_packet(ROOT)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        shutil.copytree(ROOT / "content", self.root / "content", ignore=shutil.ignore_patterns("validation"))
        self.packet_path = self.root / "packet.json"
        self.md_path = self.root / "review.md"
        self.packet = copy.deepcopy(self.expected)
        self.write_packet()
        self.md_path.write_text(render_markdown(self.packet), encoding='utf-8')

    def write_packet(self):
        self.packet_path.write_text(json.dumps(self.packet, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def check(self):
        return check_packet(self.root, self.packet_path, self.md_path)

    def reject_packet(self):
        self.write_packet()
        result = self.check()
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("REVIEW_PACKET_CONTENT_OR_INPUT_MISMATCH", result["errors"])

    def change_json(self, path, callback):
        value = strict_json(path)
        callback(value)
        path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def test_normal_nine_pending_rows_are_complete_and_unapproved(self):
        result = self.check()
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["reviewEntries"], 9)
        self.assertEqual(result["humanDecisionsRecorded"], 0)
        self.assertEqual({c: sum(e["candidateId"] == c for e in self.packet["entries"]) for c in ["C02", "C03"]},
                         {"C02": 4, "C03": 5})
        for row in self.packet["entries"]:
            self.assertTrue(all(v is None for v in row["humanReview"].values()))
            self.assertEqual(row["reviewState"], "REVIEW_HOLD")
            self.assertEqual(row["rightsStatus"], "UNKNOWN")
            self.assertIsNone(row["canonicalApproval"])
            self.assertFalse(row["publishable"])

    def test_generation_is_read_only_without_network_or_example_execution(self):
        paths = [self.root / p for p in self.packet["relevantInputSha256"]]
        before = {p: p.read_bytes() for p in paths}
        with patch("socket.socket", side_effect=AssertionError("no network")), \
             patch("subprocess.Popen", side_effect=AssertionError("no execution")):
            packet = build_packet(self.root)
        self.assertEqual(packet, self.expected)
        self.assertEqual(before, {p: p.read_bytes() for p in paths})

    def test_source_and_repository_answer_field_names_are_explicit(self):
        row = self.packet["entries"][0]
        self.assertEqual(row["fieldNameCorrespondence"]["modelAnswer"], "answer")
        self.assertEqual(row["fieldNameCorrespondence"]["rationale"], "explanation")
        self.assertTrue(row["capturedSourceQuestion"]["answer"])
        self.assertTrue(row["capturedSourceQuestion"]["explanation"])

    def test_json_and_markdown_generation_are_deterministic(self):
        self.assertEqual(build_packet(self.root), self.expected)
        self.assertEqual(render_markdown(self.expected), render_markdown(copy.deepcopy(self.expected)))
        for row in self.packet["entries"]:
            self.assertIn("## " + row["reviewId"], self.md_path.read_text(encoding='utf-8'))

    def test_all_twelve_relevant_source_files_are_bound(self):
        inputs = self.packet["relevantInputSha256"]
        self.assertEqual(len(inputs), 12)
        self.assertTrue(all("/c02/" in p or "/c03/" in p for p in inputs))
        self.assertTrue(all(len(v) == 64 for v in inputs.values()))

    def test_editorial_prompt_change_blocks_export_when_guide_is_stale(self):
        path = self.root / self.packet["entries"][0]["practiceFile"]
        self.change_json(path, lambda d: d["questions"][0].update({"prompt": "changed editorial prompt"}))
        with self.assertRaisesRegex(ValueError, "integrity must pass"):
            self.check()

    def test_local_objective_wording_change_stales_handoff(self):
        path = self.root / self.packet["entries"][0]["moduleFile"]
        self.change_json(path, lambda d: d["learningObjectives"][0].update({"text": "changed wording"}))
        with self.assertRaisesRegex(ValueError, "integrity must pass"):
            self.check()

    def test_rubric_text_change_stales_handoff(self):
        path = self.root / self.packet["entries"][0]["practiceFile"]
        self.change_json(path, lambda d: d["questions"][0]["rubric"]["criteria"][0].update({"text": "changed criterion"}))
        # Keep index bytes valid so this still exercises handoff freshness.
        index_path = self.root / "content/CANDIDATE_MODULE_INDEX.json"
        index = strict_json(index_path)
        row = next(r for r in index["modules"] if self.root / "content" / r["files"]["practice"]["path"] == path)
        raw = path.read_bytes()
        row["files"]["practice"]["blobSha"] = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        index_path.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding='utf-8')
        self.assertEqual(self.check()["status"], "FAIL")

    def test_alignment_change_cannot_silently_remove_pending_row(self):
        path = self.root / self.packet["entries"][0]["practiceFile"]
        self.change_json(path, lambda d: d["questions"][0].update({"objectiveIds": ["LO1"]}))
        with self.assertRaisesRegex(ValueError, "integrity must pass"):
            self.check()

    def test_reconciliation_hash_mismatch_blocks_export(self):
        path = self.root / self.packet["entries"][0]["reconciliationFile"]
        def mutate(d):
            next(v for v in d["preservedVariants"] if v.get("repositoryId") == "Q1")["sourceEntitySha256"] = "0" * 64
        self.change_json(path, mutate)
        with self.assertRaisesRegex(ValueError, "reconciliation"):
            self.check()

    def test_existing_integrity_failure_blocks_review_export(self):
        path = self.root / self.packet["entries"][0]["moduleFile"]
        self.change_json(path, lambda d: d["authorityBoundary"].update({"publishable": True}))
        with self.assertRaisesRegex(ValueError, "integrity must pass"):
            build_packet(self.root)

    def test_missing_entry_is_rejected(self):
        self.packet["entries"].pop()
        self.reject_packet()

    def test_duplicated_entry_is_rejected(self):
        self.packet["entries"].append(copy.deepcopy(self.packet["entries"][0]))
        self.reject_packet()

    def test_wrong_review_id_is_rejected(self):
        self.packet["entries"][0]["reviewId"] = "OV-FAKE"
        self.reject_packet()

    def test_fabricated_human_reviewer_is_rejected(self):
        self.packet["entries"][0]["humanReview"]["reviewer"] = "fabricated reviewer"
        self.reject_packet()

    def test_fabricated_human_approval_is_rejected(self):
        self.packet["entries"][0]["humanReview"]["decision"] = "APPROVED"
        self.reject_packet()

    def test_publication_or_rights_promotion_is_rejected(self):
        self.packet["publishable"] = True
        self.packet["rightsStatus"] = "APPROVED"
        self.reject_packet()

    def test_missing_unknown_rights_is_rejected(self):
        self.packet["entries"][0].pop("rightsStatus")
        self.reject_packet()

    def test_input_hash_tamper_is_rejected(self):
        key = next(iter(self.packet["relevantInputSha256"]))
        self.packet["relevantInputSha256"][key] = "0" * 64
        self.reject_packet()

    def test_baseline_anchor_tamper_is_rejected(self):
        self.packet["baselineContentHead"] = "0" * 40
        self.reject_packet()

    def test_source_entity_hash_tamper_is_rejected(self):
        self.packet["entries"][0]["sourceEntitySha256"] = "0" * 64
        self.reject_packet()

    def test_markdown_only_tamper_is_rejected(self):
        self.md_path.write_text(self.md_path.read_text(encoding='utf-8') + "\nAPPROVED\n", encoding='utf-8')
        self.assertEqual(self.check()["errors"], ["REVIEW_MARKDOWN_MISMATCH"])

    def test_cli_missing_packet_is_nonzero_and_does_not_create_files(self):
        target = self.root / "missing-packet.json"
        result = subprocess.run([sys.executable, str(ROOT / "scripts/editorial_review_handoff.py"), "--check",
                                 "--root", str(self.root), "--packet", str(target), "--markdown", str(self.md_path)],
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stdout)["status"], "FAIL")
        self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()
