"""Reject type confusion even when capture hashes have been synchronized."""

import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from content_integrity import Checker, semantic_hash, strict_json, validate_repository, walk


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def synchronize_capture_hashes(base, entity_id, new_kind, new_id=None):
    """Simulate coordinated metadata edits, not a stale-checksum-only defect."""
    replacements = {}
    for path in base.glob("source.snapshot*.json"):
        data = strict_json(path)
        prior_hashes = [semantic_hash(e) for e in data["entities"]]
        if new_id:
            data = json.loads(json.dumps(data, ensure_ascii=False).replace(entity_id, new_id))
        for entity in data["entities"]:
            if entity["id"] == (new_id or entity_id):
                entity["kind"] = new_kind
        for old, entity in zip(prior_hashes, data["entities"]):
            replacements[old] = semantic_hash(entity)
        old = data["entitiesSha256"]
        data["entitiesSha256"] = semantic_hash(data["entities"])
        replacements[old] = data["entitiesSha256"]
        write(path, data)
    for path in base.glob("*.json"):
        if path.name.startswith("source.snapshot"):
            continue
        data = strict_json(path)
        if new_id:
            data = json.loads(json.dumps(data, ensure_ascii=False).replace(entity_id, new_id))
        for _, node in walk(data):
            for key, value in list(node.items()):
                if isinstance(value, str) and value in replacements:
                    node[key] = replacements[value]
        write(path, data)


class SourceKindIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.base = self.root / "content/drafts/info-process-engineer/c12"
        shutil.copytree(ROOT / "content/drafts/info-process-engineer/c12", self.base)
        sibling = self.base.parent / "c13"
        sibling.mkdir()
        shutil.copyfile(ROOT / "content/drafts/info-process-engineer/c13/lesson.ko.md", sibling / "lesson.ko.md")

    def codes(self, result):
        return {e["code"] for e in result["errors"]}

    def test_current_module_shared_and_review_inputs_remain_read_only(self):
        paths = list((ROOT / "content/drafts").rglob("*"))
        before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths if p.is_file()}
        with patch("socket.socket", side_effect=AssertionError("no network")), \
             patch("subprocess.Popen", side_effect=AssertionError("no examples")):
            result = validate_repository(ROOT)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(len(result["warnings"]), 9)
        self.assertEqual(result["modulesChecked"], 17)
        self.assertEqual(result["sharedCasesChecked"], 1)
        self.assertEqual(before, {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in before})

    def test_all_seven_existing_namespace_kind_pairs_are_supported(self):
        pairs = (("lesson", "Lesson"), ("objective", "LearningObjective"), ("block", "ContentBlock"),
                 ("question", "Question"), ("flashcard", "Flashcard"), ("practice", "PracticalExercise"),
                 ("reference", "TechnicalReference"))
        checker = Checker(self.root)
        for namespace, kind in pairs:
            checker.source_kind({"id": "editorial:" + namespace + ":stable", "kind": kind},
                                self.base / "module.json", kind, kind)
        self.assertEqual(checker.errors, [])

    def test_missing_unknown_or_nonstring_kind_is_rejected(self):
        for kind in (None, "Other", 1, True, "question"):
            with self.subTest(kind=kind):
                checker = Checker(self.root)
                checker.source_kind({"id": "editorial:question:stable", "kind": kind},
                                    self.base / "module.json", "Q1")
                self.assertIn("SOURCE_ENTITY_KIND_MISMATCH", self.codes({"errors": checker.errors}))

    def test_malformed_or_unknown_namespace_is_rejected(self):
        for eid in (None, 1, "question:stable", "editorial:other:stable", "editorial:question:",
                    "editorial:question:stable:extra"):
            with self.subTest(eid=eid):
                checker = Checker(self.root)
                checker.source_kind({"id": eid, "kind": "Question"}, self.base / "module.json", "Q1")
                self.assertTrue(checker.errors)

    def test_each_collection_rejects_a_valid_capture_of_another_role(self):
        module = strict_json(self.base / "module.json")
        snapshot = strict_json(self.base / "source.snapshot.json")
        source = snapshot["source"]
        expected = ("Lesson", "LearningObjective", "ContentBlock", "Question", "Flashcard",
                    "PracticalExercise", "TechnicalReference")
        for role in expected:
            with self.subTest(role=role):
                entity = next(e for e in snapshot["entities"] if e["kind"] != role)
                node = {"sourceEntityId": entity["id"], "sourceReference": {
                    "snapshotFile": "source.snapshot.json", "entityId": entity["id"],
                    "jsonPointer": source["entityPointers"][entity["id"]], "entitySha256": semantic_hash(entity)}}
                checker = Checker(self.root)
                checker.source_ref(node, module, self.base, self.base / "module.json", role, role)
                self.assertEqual(self.codes({"errors": checker.errors}), {"SOURCE_ROLE_KIND_MISMATCH"})

    def test_objective_retyped_to_question_with_all_hashes_updated_is_rejected(self):
        module = strict_json(self.base / "module.json")
        synchronize_capture_hashes(self.base, module["learningObjectives"][0]["sourceEntityId"], "Question")
        result = validate_repository(self.root)
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("SOURCE_ENTITY_KIND_MISMATCH", self.codes(result))
        self.assertIn("SOURCE_ROLE_KIND_MISMATCH", self.codes(result))
        self.assertFalse(any("HASH_MISMATCH" in c for c in self.codes(result)), result["errors"])

    def test_unknown_kind_with_all_hashes_updated_is_rejected(self):
        snapshot = strict_json(self.base / "source.snapshot.json")
        synchronize_capture_hashes(self.base, snapshot["entities"][0]["id"], "Other")
        result = validate_repository(self.root)
        self.assertIn("SOURCE_ENTITY_KIND_MISMATCH", self.codes(result))
        self.assertFalse(any("HASH_MISMATCH" in c for c in self.codes(result)))

    def test_consistently_renamed_objective_and_capture_still_cannot_become_question(self):
        module = strict_json(self.base / "module.json")
        old_id = module["learningObjectives"][0]["sourceEntityId"]
        new_id = "editorial:question:objective-rebound-as-question"
        # Rename every occurrence, including entityPointers keys and objective
        # references, so ID/hash/pointer agreement alone cannot detect the role.
        synchronize_capture_hashes(self.base, old_id, "Question", new_id)
        result = validate_repository(self.root)
        self.assertEqual(self.codes(result), {"SOURCE_ROLE_KIND_MISMATCH"}, result["errors"])

    def test_unreferenced_capture_is_checked_too(self):
        path = self.base / "source.snapshot.json"
        snapshot = strict_json(path)
        snapshot["entities"].append({"id": "editorial:objective:unreferenced", "kind": "Question",
                                     "rightsStatus": "UNKNOWN", "publicationDecision": "HOLD"})
        snapshot["source"]["entityPointers"]["editorial:objective:unreferenced"] = "/entities/9999"
        old = snapshot["entitiesSha256"]
        snapshot["entitiesSha256"] = semantic_hash(snapshot["entities"])
        write(path, snapshot)
        for other in self.base.glob("*.json"):
            if other == path:
                continue
            data = strict_json(other)
            for _, node in walk(data):
                for key, value in list(node.items()):
                    if value == old:
                        node[key] = snapshot["entitiesSha256"]
            write(other, data)
        result = validate_repository(self.root)
        self.assertIn("SOURCE_ENTITY_KIND_MISMATCH", self.codes(result))
        self.assertFalse(any("HASH_MISMATCH" in c for c in self.codes(result)))

    def test_shared_capture_uses_the_same_namespace_rule(self):
        shutil.rmtree(self.root / "content")
        shutil.copytree(ROOT / "content", self.root / "content", ignore=shutil.ignore_patterns("validation"))
        base = self.root / "content/drafts/info-process-engineer/document-read-case"
        snapshot = strict_json(base / "source.snapshot.v12.json")
        synchronize_capture_hashes(base, snapshot["entities"][0]["id"], "Other")
        result = validate_repository(self.root)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any(e["code"] == "SOURCE_ENTITY_KIND_MISMATCH" and "document-read-case" in e["file"]
                            for e in result["errors"]))


if __name__ == "__main__":
    unittest.main()
