"""Historical source snapshot integrity is not historical raw HTML verification."""
from pathlib import Path
import json
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import audit_historical_handbook_evidence as audit

SNAP = "content/drafts/info-process-engineer/c01/source.snapshot.json"
SNAP_V15 = "content/drafts/info-process-engineer/c02/source.snapshot.v15.json"
MANIFEST = audit.MANIFEST


def fixture(version=7, eid="editorial:lesson:sample"):
    entities = [{"id": eid, "kind": "Lesson", "title": "TEST"}]
    return {
        "format": "securitylearning.editorial-source-snapshot",
        "rightsStatus": "UNKNOWN", "publicationDecision": "HOLD",
        "publishable": False,
        "source": {"libraryFileId": audit.SOURCE_LIBRARY_ID,
                   "versionId": str(version),
                   "entityPointers": {eid: "/entities/201"}},
        "entities": entities, "entitiesSha256": audit.canonical(entities)
    }


class HistoricalHandbookEvidenceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.put(SNAP, fixture())
        self.put(MANIFEST, {
            "sources": [{
                "libraryFileId": audit.SOURCE_LIBRARY_ID,
                "contentRevision": "1.47-example",
                "rawSha256": "a" * 64,
            }],
        })

    def put(self, path, contents):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(contents), encoding="utf-8")

    def load(self, path=SNAP):
        return json.loads((self.root / path).read_text(encoding="utf-8"))

    def check(self, paths=None):
        return audit.audit(self.root, paths if paths is not None else [SNAP],
                           min_expected_snapshots=1)

    def test_valid_snapshot_does_not_grant_raw_verification(self):
        r = self.check()
        self.assertEqual(r["trackedSnapshotsValidated"], 1)
        self.assertEqual(r["historicalRawVersionsVerified"], 0)
        self.assertEqual(r["requestedRawVersions"][0]["rawSha256"], None)
        self.assertEqual(r["boundaries"]["canonicalAuthority"], "HOLD")

    def test_v15_is_reported_without_raw_bytes(self):
        self.put(SNAP_V15, fixture(version=15, eid="editorial:objective:v15"))
        r = self.check([SNAP, SNAP_V15])
        self.assertEqual(r["reportedHistoricalVersions"], [7, 15])
        self.assertEqual(r["requestedRawVersions"][-1]["snapshotJsonIntegrity"],
                         "PASS_SCOPED")
        self.assertEqual(r["requestedRawVersions"][-1]["historicalRawHtmlByteVerification"],
                         "NOT_VERIFIED")

    def test_unrepresented_v14_remains_unverified(self):
        r = self.check()
        v14 = next(x for x in r["requestedRawVersions"] if x["version"] == 14)
        self.assertEqual(v14["snapshotJsonIntegrity"], "NO_TRACKED_SNAPSHOT")
        self.assertIsNone(v14["rawSha256"])

    def test_modified_entity_hash_fails(self):
        x = self.load()
        x["entities"][0]["title"] = "TAMPERED"
        self.put(SNAP, x)
        with self.assertRaisesRegex(ValueError, "SNAPSHOT_ENTITY_COLLECTION_HASH_DRIFT"):
            self.check()

    def test_missing_entity_pointer_fails(self):
        x = self.load()
        x["source"]["entityPointers"] = {}
        self.put(SNAP, x)
        with self.assertRaisesRegex(ValueError, "SNAPSHOT_ORIGIN_POINTER_ID_DRIFT"):
            self.check()

    def test_duplicate_entity_id_fails(self):
        x = self.load()
        x["entities"].append(x["entities"][0])
        x["entitiesSha256"] = audit.canonical(x["entities"])
        self.put(SNAP, x)
        with self.assertRaisesRegex(ValueError, "SNAPSHOT_DUPLICATE_ENTITY_ID"):
            self.check()

    def test_wrong_source_library_id_fails(self):
        x = self.load()
        x["source"]["libraryFileId"] = "libfile_unrelated"
        self.put(SNAP, x)
        with self.assertRaisesRegex(ValueError, "HISTORICAL_LIBRARY_ID_DRIFT"):
            self.check()

    def test_versioned_file_mismatch_fails(self):
        self.put(SNAP_V15, fixture(version=13, eid="editorial:objective:wrong"))
        with self.assertRaisesRegex(ValueError, "SNAPSHOT_FILENAME_VERSION_DRIFT"):
            self.check([SNAP, SNAP_V15])

    def test_snapshot_publication_escalation_fails(self):
        x = self.load()
        x["publishable"] = True
        self.put(SNAP, x)
        with self.assertRaisesRegex(ValueError, "SNAPSHOT_PUBLICATION_ESCALATION"):
            self.check()

    def test_missing_origin_version_fails(self):
        x = self.load()
        del x["source"]["versionId"]
        self.put(SNAP, x)
        with self.assertRaisesRegex(ValueError, "SNAPSHOT_VERSION_MISSING"):
            self.check()

    def test_manifest_cannot_claim_wrong_v47_pin(self):
        x = self.load(MANIFEST)
        x["sources"][0]["contentRevision"] = "1.15-snapshot"
        self.put(MANIFEST, x)
        with self.assertRaisesRegex(ValueError, "FIXED_V47_ORIGIN_PIN_CHANGED"):
            self.check()

    def test_decrease_in_discovered_snapshots_fails(self):
        with self.assertRaisesRegex(ValueError, "HISTORICAL_SNAPSHOT_DISCOVERY_SHRANK"):
            self.check(paths=[])


if __name__ == "__main__":
    unittest.main(verbosity=2)
