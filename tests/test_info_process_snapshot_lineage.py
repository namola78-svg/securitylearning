"""Synthetic deterministic regression tests for the 12-snapshot audit.

Fixture tests cannot certify the real PR145 source snapshots or Library files.
"""
from __future__ import annotations
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import audit_info_process_snapshot_lineage as a


def make_pair(chapter, version, old_count, new_count):
    lesson_id = f"editorial:lesson:{chapter}-synthetic"
    lesson = {
        "id": lesson_id, "kind": "Lesson",
        "title": chapter, "sourceLessonId": "draft:" + chapter,
        "sourcePayload": {"reviewState": "NOT_REVIEWED"},
        "provenance": {"libraryFileId": "libfile_source",
                       "sourceJsonPointer": "/lessons/0"},
        "scopeLimit": "first", "objectiveIds": [],
    }
    old = [copy.deepcopy(lesson)] + [
        {"id": f"editorial:old:{chapter}:{j}", "kind": "Question"}
        for j in range(old_count - 1)
    ]
    new = copy.deepcopy(old)
    new[0]["scopeLimit"] = "second"
    added = []
    for i in range(new_count - old_count):
        imported = chapter == "c03" and i == 0
        entity_id = (a.EXPECTED_FOREIGN_ID if imported
                     else f"editorial:new:{chapter}:{i}")
        entity = {
            "id": entity_id,
            "kind": "LearningObjective" if imported else "ContentBlock",
            "canonicalId": None, "reviewState": "NOT_REVIEWED",
            "rightsStatus": "UNKNOWN", "publicationDecision": "HOLD",
            "text": f"synthetic item {i}",
        }
        if imported:
            entity["provenance"] = {
                "libraryFileId": "libfile_other", "filename": "Other.html",
                "sourceJsonPointer": "/lessons/1/objectives/2",
                "readTextSha256": "a" * 64,
            }
        else:
            entity["additionKind"] = "ORIGINAL_EDITORIAL_EXPANSION"
            entity["provenance"] = {
                "kind": "ORIGINAL_EDITORIAL_EXPANSION",
                "parentLibraryFileId": "libfile_source",
                "parentBundleSha256": "b" * 64,
                "existingSourceFileModified": False,
                "expansionKey": f"synthetic/{chapter}/{i}",
            }
        added.append(entity)
    new.extend(added)

    def doc(entities, version_id):
        document = {
            "format": "securitylearning.editorial-source-snapshot",
            "formatRevision": 1,
            "canonicalHashEncoding":
                "UTF-8 JSON sort_keys=true ensure_ascii=false separators=comma-colon",
            "entities": entities,
            "entitiesSha256": a.sha(a.canonical(entities)),
            "rightsStatus": "UNKNOWN", "publicationDecision": "HOLD",
            "publishable": False,
            "source": {"libraryFileId": "libfile_source", "filename": "bundle.html",
                       "versionId": str(version_id),
                       "contentRevision": f"draft-v{version_id}",
                       "format": "SecurityLearning.EditorialLearningBundle",
                       "modifiedAt": f"2026-10-24T{version_id:02d}:00:00Z"},
        }
        return document
    old_document = doc(old, 1)
    # Four pinned early source snapshots predate the contentRevision field.
    if chapter in a.LEGACY_REVISION_ABSENT:
        old_document["source"].pop("contentRevision")
    return old_document, doc(new, version)


class LineageTests(unittest.TestCase):
    def setUp(self):
        self.chapter, self.version, self.oldcount, self.newcount = a.CASES[0]
        self.old, self.new = make_pair(self.chapter, self.version,
                                        self.oldcount, self.newcount)

    def recount(self, d):
        d["entitiesSha256"] = a.sha(a.canonical(d["entities"]))

    def inspect(self):
        return a.inspect_pair(self.old, self.new, self.chapter, self.version,
                              self.oldcount, self.newcount)

    def test_valid_lesson_lineage_is_preserved(self):
        r = self.inspect()
        self.assertEqual(r["counts"]["added"], 5)
        self.assertEqual(r["counts"]["removed"], 0)
        self.assertEqual(r["newProvenanceTypes"],
                         {"ORIGINAL_EDITORIAL_EXPANSION": 5})
        self.assertFalse(r["sourceLibraryBytesVerified"])

    def test_tracked_list_hash_mismatch_rejected(self):
        self.new["entities"][1]["kind"] = "Tampered"
        with self.assertRaisesRegex(ValueError, "ENTITY_LIST_HASH_DRIFT"):
            self.inspect()

    def test_early_snapshot_revision_absence_is_recorded_not_invented(self):
        old, new = make_pair("c09-a", 11, 23, 38)
        self.assertNotIn("contentRevision", old["source"])
        result = a.inspect_pair(old, new, "c09-a", 11, 23, 38)
        self.assertEqual(result["contentRevisions"], [None, "draft-v11"])
        self.assertFalse(result["originalContentRevisionPresent"])

    def test_missing_newer_revision_fails_closed(self):
        self.new["source"].pop("contentRevision")
        with self.assertRaisesRegex(ValueError, "LATER_CONTENT_REVISION_MISSING"):
            self.inspect()

    def test_unexpected_old_revision_missing_fails_closed(self):
        self.old["source"].pop("contentRevision")
        with self.assertRaisesRegex(ValueError, "UNEXPECTED_LEGACY_REVISION_ABSENCE"):
            self.inspect()

    def test_legacy_revision_unexpected_presence_fails_closed(self):
        old, new = make_pair("c08", 10, 26, 48)
        old["source"]["contentRevision"] = "injected"
        with self.assertRaisesRegex(ValueError, "LEGACY_CONTENT_REVISION_CONTRACT_DRIFT"):
            a.inspect_pair(old, new, "c08", 10, 26, 48)

    def test_source_version_rollback_rejected(self):
        self.new["source"]["versionId"] = "5"
        with self.assertRaisesRegex(ValueError, "SOURCE_VERSION_LINEAGE_DRIFT"):
            self.inspect()

    def test_foreign_source_library_drift_rejected(self):
        self.new["source"]["libraryFileId"] = "other"
        with self.assertRaisesRegex(ValueError, "SOURCE_VERSION_LINEAGE_DRIFT"):
            self.inspect()

    def test_shared_entity_modification_rejected(self):
        self.new["entities"][1]["kind"] = "Concept"
        self.recount(self.new)
        with self.assertRaisesRegex(ValueError, "SHARED_ENTITY_DRIFT"):
            self.inspect()

    def test_removed_entity_rejected(self):
        self.new["entities"] = [
            e for e in self.new["entities"]
            if e["id"] != self.old["entities"][1]["id"]]
        self.recount(self.new)
        with self.assertRaisesRegex(ValueError,
                                    "SNAPSHOT_COUNTS_DRIFT|REMOVED_SOURCE_ENTITY"):
            self.inspect()

    def test_lesson_provenance_change_rejected(self):
        self.new["entities"][0]["provenance"]["libraryFileId"] = "libfile_tamper"
        self.recount(self.new)
        with self.assertRaisesRegex(ValueError,
                                    "LESSON_ORIGINAL_PROVENANCE_CHANGED"):
            self.inspect()

    def test_lesson_unapproved_change_rejected(self):
        self.new["entities"][0]["title"] = "New approval-like title"
        self.recount(self.new)
        with self.assertRaisesRegex(ValueError,
                                    "LESSON_UNAPPROVED_FIELD_CHANGED"):
            self.inspect()

    def test_expansion_without_parent_hash_rejected(self):
        self.new["entities"][-1]["provenance"].pop("parentBundleSha256")
        self.recount(self.new)
        with self.assertRaisesRegex(ValueError,
                                    "EXPANSION_PROVENANCE_INVALID"):
            self.inspect()

    def test_added_rights_promotion_rejected(self):
        self.new["entities"][-1]["rightsStatus"] = "VERIFIED"
        self.recount(self.new)
        with self.assertRaisesRegex(ValueError,
                                    "ADDED_ENTITY_APPROVAL_ESCALATION"):
            self.inspect()

    def test_snapshot_rights_promotion_rejected(self):
        self.new["publishable"] = True
        with self.assertRaisesRegex(ValueError,
                                    "SNAPSHOT_AUTHORITY_DRIFT"):
            self.inspect()

    def test_duplicate_snapshot_id_rejected(self):
        self.new["entities"][-1]["id"] = self.new["entities"][-2]["id"]
        self.recount(self.new)
        with self.assertRaisesRegex(ValueError,
                                    "DUPLICATE_SNAPSHOT_ID"):
            self.inspect()

    def test_foreign_source_explicitly_separate(self):
        old, new = make_pair("c03", 15, 41, 56)
        r = a.inspect_pair(old, new, "c03", 15, 41, 56)
        self.assertEqual(r["newProvenanceTypes"], {
            "ORIGINAL_EDITORIAL_EXPANSION": 14,
            "CROSS_LIBRARY_SOURCE_REFERENCE": 1})
        item = next(x for x in r["addedEntities"]
                    if x["id"] == a.EXPECTED_FOREIGN_ID)
        self.assertEqual(
            item["provenance"]["origin"],
            "STRUCTURE_VERIFIED_EXTERNAL_LIBRARY_BYTES_NOT_VERIFIED")

    def test_forged_foreign_entity_identity_rejected(self):
        old, new = make_pair("c03", 15, 41, 56)
        imported = next(x for x in new["entities"]
                        if x["id"] == a.EXPECTED_FOREIGN_ID)
        imported["kind"] = "Concept"
        new["entitiesSha256"] = a.sha(a.canonical(new["entities"]))
        with self.assertRaisesRegex(ValueError,
                                    "UNKNOWN_FOREIGN_SOURCE_ENTITY"):
            a.inspect_pair(old, new, "c03", 15, 41, 56)

    def test_full_synthetic_twelve_pair_audit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for chapter, v, old_count, new_count in a.CASES:
                old, new = make_pair(chapter, v, old_count, new_count)
                folder = root / a.ROOT / chapter
                folder.mkdir(parents=True)
                (folder / "source.snapshot.json").write_text(
                    json.dumps(old, ensure_ascii=False), encoding="utf-8")
                (folder / f"source.snapshot.v{v}.json").write_text(
                    json.dumps(new, ensure_ascii=False), encoding="utf-8")
            subprocess.run(["git", "-C", str(root), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(root), "add", "content"], check=True)
            subprocess.run([
                "git", "-C", str(root), "-c", "user.name=AuditFixture",
                "-c", "user.email=audit@example.invalid", "commit", "-qm", "fixture"
            ], check=True)
            commit = subprocess.check_output([
                "git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
            with patch.object(a, "PIN_HEAD", commit):
                r = a.audit(root)
            self.assertEqual(r["counts"], {
                "before": 382, "after": 562, "added": 180,
                "removed": 0, "changedShared": 12})
            self.assertEqual(r["provenanceClasses"], {
                "ORIGINAL_EDITORIAL_EXPANSION": 179,
                "CROSS_LIBRARY_SOURCE_REFERENCE": 1})
            self.assertEqual(len(r["fileReceipts"]), 24)
            self.assertEqual(r["status"],
                             "PASS_SCOPED_LINEAGE_NOT_CANONICAL")


if __name__ == "__main__":
    unittest.main()
