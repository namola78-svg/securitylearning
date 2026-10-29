"""Synthetic regressions: archive candidates never imply historical authentication."""
from pathlib import Path
from zipfile import ZipFile
import json
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import find_historical_handbook_archives as scan


def make_html(version, *, fmt=scan.FORMAT, held=True):
    payload = {"format": fmt, "contentRevision": f"1.{version}-synthetic",
               "status": {"publicationDecision": "HOLD" if held else "ALLOW"}}
    return ('<html><script id="editorial-learning-bundle" type="application/json">'
            + json.dumps(payload) + '</script></html>').encode()


class ArchiveCandidateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_legacy_candidate_never_authenticated(self):
        r = scan.examine(make_html(7))
        self.assertEqual(r["claimedVersion"], 7)
        self.assertFalse(r["historicalRawAuthenticated"])
        self.assertIn("NOT_AUTHENTICATED", r["status"])

    def test_v14_is_only_an_unpinned_candidate(self):
        r = scan.examine(make_html(14))
        self.assertFalse(r["historicalRawAuthenticated"])

    def test_synthetic_v47_cannot_match_known_hash(self):
        self.assertEqual(scan.examine(make_html(47))["status"], "V47_HASH_CONFLICT")

    def test_historic_named_html_discovered(self):
        (self.root / "SecurityLearning-Handbook-v12.html").write_bytes(make_html(12))
        report = scan.scan([self.root])
        self.assertEqual(report["candidateCountsByVersion"]["12"], 1)
        self.assertEqual(report["historicalRawVersionsVerified"], 0)
        self.assertEqual(report["publicationDecision"], "HOLD")

    def test_zip_entry_discovered_without_extraction(self):
        with ZipFile(self.root / "backup.zip", "w") as z:
            z.writestr("archive/SecurityLearning-Integrated-v15.html", make_html(15))
        report = scan.scan([self.root])
        self.assertEqual(report["candidateCountsByVersion"]["15"], 1)
        self.assertEqual(report["counts"]["zipInspected"], 1)

    def test_non_bundle_html_is_ignored(self):
        (self.root / "SecurityLearning-Course.html").write_text("<html>not the bundle</html>")
        r = scan.scan([self.root])
        self.assertEqual(r["status"], "SCANNED_READ_ONLY")
        self.assertFalse(r["observations"])

    def test_v47_conflicting_html_fails_scan(self):
        (self.root / "SecurityLearning-Handbook-v47.html").write_bytes(make_html(47))
        report = scan.scan([self.root])
        self.assertEqual(report["status"], "HOLD_PARTIAL")
        self.assertIn("KNOWN_V47_HASH_CONFLICT", report["issues"])

    def test_oversized_zip_not_silent(self):
        old_limit = scan.MAX_ZIP
        scan.MAX_ZIP = 5
        try:
            (self.root / "backup.zip").write_bytes(b"largezip")
            report = scan.scan([self.root])
            self.assertEqual(report["status"], "HOLD_PARTIAL")
            self.assertIn("OVERSIZE_ZIP_SKIPPED", report["issues"])
            self.assertEqual(report["skippedArchives"], [{
                "filename": "backup.zip", "compressedBytes": 8,
                "reason": "OVERSIZE_ZIP_SKIPPED"}])
            self.assertEqual(report["historicalRawVersionsVerified"], 0)
        finally:
            scan.MAX_ZIP = old_limit

    def test_nonheld_source_cannot_pass(self):
        with self.assertRaisesRegex(ValueError, "PUBLICATION_HOLD_ABSENT"):
            scan.examine(make_html(9, held=False))

    def test_wrong_format_rejected(self):
        with self.assertRaisesRegex(ValueError, "WRONG_BUNDLE_FORMAT"):
            scan.examine(make_html(8, fmt="NotAnEditorialBundle"))

    def test_duplicate_json_key_rejected(self):
        raw = ('<script id="editorial-learning-bundle" type="application/json">'
               '{"format":"a","format":"b"}</script>').encode()
        with self.assertRaisesRegex(ValueError, "DUPLICATE_JSON_KEY"):
            scan.examine(raw)

    def test_bad_zip_fails_partial_not_pass(self):
        (self.root / "backup.zip").write_bytes(b"not a zip")
        r = scan.scan([self.root])
        self.assertEqual(r["status"], "HOLD_PARTIAL")
        self.assertFalse(r["publishable"])

    def test_empty_folder_not_global_absence_proof(self):
        r = scan.scan([self.root])
        self.assertEqual(r["candidateCountsByVersion"]["14"], 0)
        self.assertFalse(r["noFoundFileMeansGlobalAbsence"])

    def test_missing_root_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "ROOT_MISSING_OR_SYMLINK"):
            scan.scan([self.root / "missing"])


if __name__ == "__main__":
    unittest.main()
