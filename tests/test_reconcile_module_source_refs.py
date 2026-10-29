"""Source snapshot ID + semantic SHA reconciliation regressions."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import reconcile_module_source_refs as audit

MODULE = "content/drafts/info-process-engineer/x/module.json"
SHOT = "content/drafts/info-process-engineer/x/source.snapshot.json"
CURRENT = "content/drafts/info-process-engineer/x/source.snapshot.v9.json"
PACKAGE = "content/drafts/info-process-engineer/x/learning-package.json"
ID = "editorial:objective:test-1"


class SourceBindingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.value = {"id": ID, "kind": "Objective", "text": "sample"}
        self.source_hash = audit.digest(self.value)
        self.tracked = set()
        self.put(SHOT, self.snapshot([self.value]))
        self.put(MODULE, self.module())

    def put(self, path, value):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
        self.tracked.add(path)

    def read(self, path):
        return json.loads((self.root / path).read_text(encoding="utf-8"))

    def snapshot(self, entities):
        return {"entities": entities, "entitiesSha256": audit.digest(entities),
                "publishable": False, "publicationDecision": "HOLD",
                "rightsStatus": "UNKNOWN"}

    def module(self):
        return {"moduleId": "editorial:module:test-1",
                "learningObjectives": [{"sourceEntityId": ID,
                    "sourceReference": {"entityId": ID, "entitySha256": self.source_hash,
                                        "snapshotFile": "source.snapshot.json",
                                        "jsonPointer": "/entities/0"}}],
                "contentBlocks": []}

    def run_audit(self):
        return audit.reconcile(self.root, self.tracked, enforce_baseline=False)

    def test_matched_external_reference(self):
        report = self.run_audit()
        self.assertEqual(report["status"], "PASS_SCOPED")
        self.assertEqual(report["matchedExternalRepositorySnapshots"], 1)
        self.assertEqual(report["boundaries"]["sourceOriginalLibraryRawBytes"], "NOT_VERIFIED")

    def test_library_pointer_is_not_snapshot_offset(self):
        doc = self.module()
        doc["learningObjectives"][0]["sourceReference"]["jsonPointer"] = "/entities/700"
        self.put(MODULE, doc)
        result = self.run_audit()
        self.assertEqual(result["status"], "PASS_SCOPED")
        self.assertEqual(result["exactSnapshotPointerMatches"], 0)

    def test_pinned_current_version(self):
        self.put(CURRENT, self.snapshot([self.value]))
        doc = self.module()
        doc["learningObjectives"][0]["currentSourceReference"] = {
            "entityId": ID, "entitySha256": self.source_hash,
            "snapshotFile": "source.snapshot.v9.json", "jsonPointer": "/entities/0",
        }
        self.put(MODULE, doc)
        result = self.run_audit()
        self.assertEqual(result["currentSnapshotPinsMatched"], 1)
        self.assertEqual(result["status"], "PASS_SCOPED")

    def test_current_version_hash_mismatch_not_waived_by_legacy(self):
        self.put(CURRENT, self.snapshot([self.value]))
        doc = self.module()
        doc["learningObjectives"][0]["currentSourceReference"] = {
            "entityId": ID, "entitySha256": "0"*64,
            "snapshotFile": "source.snapshot.v9.json",
        }
        self.put(MODULE, doc)
        result = self.run_audit()
        self.assertEqual(result["status"], "HOLD_UNRESOLVED")
        self.assertEqual(result["sourceBindingsByStatus"]["CURRENT_SNAPSHOT_PIN_CONFLICT"], 1)

    def test_source_reference_hash_drift(self):
        doc = self.module()
        doc["learningObjectives"][0]["sourceReference"]["entitySha256"] = "0"*64
        self.put(MODULE, doc)
        result = self.run_audit()
        self.assertEqual(result["sourceBindingsByStatus"]["LEGACY_SNAPSHOT_PIN_CONFLICT"], 1)

    def test_legacy_hash_in_wrong_version_cannot_pass(self):
        # Before this fix, a hash match in v9 wrongly validated a claim
        # explicitly pinned to source.snapshot.json.
        newer = dict(self.value, text="changed in v9")
        self.put(CURRENT, self.snapshot([newer]))
        doc = self.module()
        doc["learningObjectives"][0]["sourceReference"]["entitySha256"] = audit.digest(newer)
        self.put(MODULE, doc)
        result = self.run_audit()
        self.assertEqual(result["status"], "HOLD_UNRESOLVED")
        self.assertEqual(result["sourceBindingsByStatus"]["LEGACY_SNAPSHOT_PIN_CONFLICT"], 1)

    def test_missing_current_hash_cannot_fallback_to_legacy(self):
        self.put(CURRENT, self.snapshot([self.value]))
        doc = self.module()
        doc["learningObjectives"][0]["currentSourceReference"] = {
            "entityId": ID, "snapshotFile": "source.snapshot.v9.json",
        }
        self.put(MODULE, doc)
        with self.assertRaisesRegex(ValueError, "CURRENT_SOURCE_PIN_REQUIRED"):
            self.run_audit()

    def test_missing_pinned_legacy_hash_cannot_fallback_to_current(self):
        self.put(CURRENT, self.snapshot([self.value]))
        doc = self.module()
        del doc["learningObjectives"][0]["sourceReference"]["entitySha256"]
        doc["learningObjectives"][0]["currentSourceReference"] = {
            "entityId": ID, "entitySha256": self.source_hash,
            "snapshotFile": "source.snapshot.v9.json",
        }
        self.put(MODULE, doc)
        with self.assertRaisesRegex(ValueError, "PINNED_SOURCE_HASH_MISSING"):
            self.run_audit()

    def test_two_different_versions_each_valid_under_own_pin(self):
        updated = dict(self.value, text="updated in v9")
        self.put(CURRENT, self.snapshot([updated]))
        doc = self.module()
        doc["learningObjectives"][0]["currentSourceReference"] = {
            "entityId": ID, "entitySha256": audit.digest(updated),
            "snapshotFile": "source.snapshot.v9.json",
            "jsonPointer": "/entities/0",
        }
        self.put(MODULE, doc)
        result = self.run_audit()
        self.assertEqual(result["status"], "PASS_SCOPED")
        self.assertEqual(result["currentSnapshotPinsMatched"], 1)

    def test_missing_snapshot_id_is_not_approved(self):
        self.put(SHOT, self.snapshot([{"id": "editorial:objective:other"}]))
        result = self.run_audit()
        self.assertEqual(result["status"], "HOLD_UNRESOLVED")
        self.assertEqual(result["sourceBindingsByStatus"]["MISSING_SNAPSHOT_ID"], 1)

    def test_missing_hash_claim_is_rejected(self):
        doc = self.module()
        del doc["learningObjectives"][0]["sourceReference"]["entitySha256"]
        self.put(MODULE, doc)
        # A pinned snapshot must fail at its stricter field-level guard.
        with self.assertRaisesRegex(ValueError, "PINNED_SOURCE_HASH_MISSING"):
            self.run_audit()

    def test_reference_identity_conflict_rejected(self):
        doc = self.module()
        doc["learningObjectives"][0]["sourceReference"]["entityId"] = "editorial:objective:other"
        self.put(MODULE, doc)
        with self.assertRaisesRegex(ValueError, "SOURCE_REFERENCE_ID_CONFLICT"):
            self.run_audit()

    def test_snapshot_collection_hash_mutation_rejected(self):
        doc = self.snapshot([self.value])
        doc["entitiesSha256"] = "0"*64
        self.put(SHOT, doc)
        with self.assertRaisesRegex(ValueError, "SNAPSHOT_COLLECTION_HASH_MISMATCH"):
            self.run_audit()

    def test_duplicate_snapshot_id_rejected(self):
        self.put(SHOT, self.snapshot([self.value, self.value]))
        with self.assertRaisesRegex(ValueError, "SNAPSHOT_DUPLICATE_ID"):
            self.run_audit()

    def test_untracked_current_snapshot_rejected(self):
        doc = self.module()
        doc["learningObjectives"][0]["currentSourceReference"] = {
            "entityId": ID, "entitySha256": self.source_hash,
            "snapshotFile": "source.snapshot.v99.json",
        }
        self.put(MODULE, doc)
        with self.assertRaisesRegex(ValueError, "CLAIMED_SNAPSHOT_NOT_TRACKED"):
            self.run_audit()

    def test_path_escape_rejected(self):
        doc = self.module()
        doc["learningObjectives"][0]["sourceReference"]["snapshotFile"] = "../outside.json"
        self.put(MODULE, doc)
        with self.assertRaisesRegex(ValueError, "SOURCE_REFERENCE_SNAPSHOT_PATH_INVALID"):
            self.run_audit()

    def test_local_package_id_reuse_not_new_definition(self):
        self.put(PACKAGE, {"entities": [{"id": ID}]})
        result = self.run_audit()
        self.assertEqual(result["localPackageIdReuses"], 1)
        self.assertEqual(result["externallyScopedReferences"], 0)

    def test_missing_snapshot_fails_closed(self):
        self.tracked.remove(SHOT)
        with self.assertRaisesRegex(ValueError, "NO_TRACKED_SOURCE_SNAPSHOT"):
            self.run_audit()


if __name__ == "__main__":
    unittest.main(verbosity=2)
