"""Regression tests for opt-in bounded historical source discovery."""
import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from unittest.mock import patch

from scripts import find_historical_handbook_archives as finder


def html(payload):
    if isinstance(payload, dict):
        payload = json.dumps(payload)
    return ('<html><script id="editorial-learning-bundle" type="application/json">'
            + payload + '</script></html>').encode("utf-8")


def bundle(version=14):
    return {"format": finder.FORMAT, "contentRevision": f"1.{version}-candidate",
            "status": {"publicationDecision": "HOLD"}}


class ContentSignatureDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_generic_html_requires_opt_in(self):
        (self.root / "v14.html").write_bytes(html(bundle()))
        self.assertEqual(finder.scan([self.root])["observations"], [])
        result = finder.scan([self.root], content_signatures=True)
        self.assertEqual(len(result["observations"]), 1)
        item = result["observations"][0]
        self.assertEqual(item["discoveryMethod"], "CONTENT_SIGNATURE")
        self.assertFalse(item["historicalRawAuthenticated"])
        self.assertEqual(item["publicationDecision"], "HOLD")
        self.assertFalse(result["publishable"])

    def test_named_html_retains_filename_class(self):
        (self.root / "SecurityLearning-v14.html").write_bytes(html(bundle()))
        item = finder.scan([self.root])["observations"][0]
        self.assertEqual(item["discoveryMethod"], "FILENAME")

    def test_generic_zip_entry_requires_opt_in(self):
        with ZipFile(self.root / "sources.zip", "w", ZIP_DEFLATED) as z:
            z.writestr("archive/v14.html", html(bundle()))
        self.assertEqual(finder.scan([self.root])["observations"], [])
        result = finder.scan([self.root], content_signatures=True)
        self.assertEqual(result["observations"][0]["discoveryMethod"], "CONTENT_SIGNATURE")

    def test_malformed_duplicate_and_wrong_format_hold_partial(self):
        cases = ['{"format":', '{"format":"x","format":"x"}',
                 json.dumps({**bundle(), "format": "wrong"}),
                 json.dumps({**bundle(), "status": {}})]
        for idx, source in enumerate(cases):
            with self.subTest(idx=idx):
                path = self.root / "v14.html"
                path.write_bytes(html(source))
                result = finder.scan([self.root], content_signatures=True)
                self.assertEqual(result["status"], "HOLD_PARTIAL")
                self.assertFalse(result["observations"])
                path.unlink()

    def test_known_v47_hash_conflict_not_authenticated(self):
        (self.root / "v47.html").write_bytes(html(bundle(47)))
        result = finder.scan([self.root], content_signatures=True)
        self.assertIn("KNOWN_V47_HASH_CONFLICT", result["issues"])
        self.assertEqual(result["observations"][0]["status"], "V47_HASH_CONFLICT")
        self.assertFalse(result["observations"][0]["historicalRawAuthenticated"])

    def test_zip_member_and_total_limits(self):
        with ZipFile(self.root / "source.zip", "w") as z:
            z.writestr("archive/v14.html", html(bundle()))
            z.writestr("other.txt", b"x" * 100)
        with patch.object(finder, "MAX_ZIP_UNCOMPRESSED", 80):
            result = finder.scan([self.root], content_signatures=True)
        self.assertIn("ZIP_UNCOMPRESSED_LIMIT_EXCEEDED", result["issues"])
        self.assertEqual(result["observations"], [])

    def test_excess_zip_entries_not_examined(self):
        with ZipFile(self.root / "source.zip", "w") as z:
            z.writestr("v14.html", html(bundle()))
            z.writestr("extra.txt", "x")
        with patch.object(finder, "MAX_ENTRIES", 1):
            result = finder.scan([self.root], content_signatures=True)
        self.assertIn("ZIP_ENTRY_LIMIT_EXCEEDED", result["issues"])
        self.assertEqual(result["observations"], [])

    def test_oversize_zip_is_not_opened(self):
        with ZipFile(self.root / "source.zip", "w") as z:
            z.writestr("v14.html", html(bundle()))
        with patch.object(finder, "MAX_ZIP", 1):
            result = finder.scan([self.root], content_signatures=True)
        self.assertIn("OVERSIZE_ZIP_SKIPPED", result["issues"])
        self.assertEqual(result["counts"]["zipInspected"], 0)


if __name__ == "__main__":
    unittest.main()
