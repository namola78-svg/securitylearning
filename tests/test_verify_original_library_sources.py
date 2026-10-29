"""Synthetic original HTML source-byte gates; no user library files needed in CI."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from verify_original_library_sources import audit, audit_one, check_repository_claim


class OriginalSourceByteTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.dir = self.root / "sources"
        self.dir.mkdir()
        self.entries = []
        for i in range(4):
            entry = self.add_origin(i)
            self.entries.append(entry)
        self.manifest = {"format": "securitylearning.original-source-byte-manifest.v1",
                         "sources": self.entries}

    def add_origin(self, i):
        name = f"original-{i}.html"
        label = "editorial-learning-bundle" if i == 0 else "lesson-data"
        doc = {"format": "TestFormat", "status": {"publicationDecision": "HOLD"}}
        if i == 0:
            doc["contentRevision"] = "1.47-seven-track-domain-content-draft"
        else:
            doc["lessons"] = [{"lessonId": f"editorial:lesson:{i}"}]
        raw = ('<html><script type="application/json" id="' + label + '">' +
               json.dumps(doc) + '</script></html>').encode()
        (self.dir / name).write_bytes(raw)
        out = {"name": name, "libraryFileId": f"libfile_test_{i}",
               "rawSha256": hashlib.sha256(raw).hexdigest(),
               "byteLength": len(raw), "scriptId": label,
               "jsonFormat": "TestFormat"}
        if i == 0:
            out["contentRevision"] = doc["contentRevision"]
        else:
            out["lessonId"] = doc["lessons"][0]["lessonId"]
        return out

    def test_four_raw_sources_only_hold(self):
        result = audit(self.root, self.dir, self.manifest, raw_only=True)
        self.assertEqual(result["rawSha256Matches"], 4)
        self.assertEqual(result["repositoryProvenanceChecked"], 0)
        self.assertEqual(result["boundaries"]["canonicalAuthority"], "HOLD")
        self.assertFalse(result["boundaries"]["publishable"])

    def test_single_source_sha_pass(self):
        self.assertEqual(audit_one(self.entries[0], self.dir)["bytes"],
                         self.entries[0]["byteLength"])

    def test_mutated_original_fails(self):
        (self.dir / self.entries[0]["name"]).write_bytes(b"corrupted html")
        with self.assertRaisesRegex(ValueError, "RAW_LENGTH_MISMATCH"):
            audit_one(self.entries[0], self.dir)

    def test_hash_check_when_same_byte_length(self):
        target = self.dir / self.entries[0]["name"]
        raw = target.read_bytes().replace(b"TestFormat", b"FakeFormat")
        target.write_bytes(raw)
        with self.assertRaisesRegex(ValueError, "ORIGINAL_RAW_SHA_MISMATCH"):
            audit_one(self.entries[0], self.dir)

    def test_wrong_embedded_revision_rejected(self):
        entry = dict(self.entries[0])
        entry["contentRevision"] = "invented"
        with self.assertRaisesRegex(ValueError, "INTEGRATED_CONTENT_REVISION_MISMATCH"):
            audit_one(entry, self.dir)

    def test_wrong_lesson_id_rejected(self):
        entry = dict(self.entries[1])
        entry["lessonId"] = "not-existing"
        with self.assertRaisesRegex(ValueError, "ORIGINAL_LESSON_ID_MISSING"):
            audit_one(entry, self.dir)

    def test_integrated_repo_claim_verification(self):
        entry = dict(self.entries[0])
        entry["integratedRef"] = "content/reused/source-values.json"
        path = self.root / entry["integratedRef"]
        path.parent.mkdir(parents=True)
        source = {"libraryFileId": entry["libraryFileId"],
                  "versionId": "47", "contentRevision": entry["contentRevision"],
                  "fixedRawFileSha256": entry["rawSha256"]}
        path.write_text(json.dumps({"source": source}), encoding="utf-8")
        self.assertEqual(check_repository_claim(self.root, entry, entry["rawSha256"]),
                         "FIXED_V47_RAW_BYTES_AND_REPOSITORY_RECORD_MATCH")
        source["versionId"] = "15"
        path.write_text(json.dumps({"source": source}), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "INTEGRATED_SOURCE_VERSION_MISMATCH"):
            check_repository_claim(self.root, entry, entry["rawSha256"])

    def test_snapshot_repository_provenance(self):
        entry = dict(self.entries[1])
        entry["provenanceSnapshot"] = "content/drafts/source.snapshot.json"
        source = {"libraryFileId": entry["libraryFileId"],
                  "filename": entry["name"], "sourceAssetId": entry["lessonId"],
                  "sourceJsonPointer": "/lessons/0",
                  "readTextSha256": entry["rawSha256"]}
        path = self.root / entry["provenanceSnapshot"]
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"entities": [{"provenance": source}]}), encoding="utf-8")
        self.assertIn("SNAPSHOT_PROVENANCE",
                      check_repository_claim(self.root, entry, entry["rawSha256"]))
        source["sourceJsonPointer"] = "/lessons/9"
        path.write_text(json.dumps({"entities": [{"provenance": source}]}), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "SOURCE_PROVENANCE_RAW_SHA_DRIFT"):
            check_repository_claim(self.root, entry, entry["rawSha256"])

    def test_manifest_requires_four_sources(self):
        manifest = dict(self.manifest)
        manifest["sources"] = manifest["sources"][:3]
        with self.assertRaisesRegex(ValueError, "EXPECTED_FOUR_DISTINCT_ORIGINALS"):
            audit(self.root, self.dir, manifest, raw_only=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
