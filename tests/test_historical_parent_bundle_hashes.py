"""Synthetic tests: parent hash evidence inventory is never approval."""
from __future__ import annotations
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import audit_historical_parent_bundle_hashes as a


def fixture():
    short = {
        "685": next(k for k in a.PARENTS if k.startswith("685")),
        "8d": next(k for k in a.PARENTS if k.startswith("8d")),
        "8f": next(k for k in a.PARENTS if k.startswith("8f")),
        "928": next(k for k in a.PARENTS if k.startswith("928")),
        "9f": next(k for k in a.PARENTS if k.startswith("9f")),
        "a4": next(k for k in a.PARENTS if k.startswith("a4")),
        "e5": next(k for k in a.PARENTS if k.startswith("e5")),
    }
    shares = [
        {"8d":5},{"8f":18},{"a4":15},{"a4":17},
        {"8f":16},{"8d":10,"9f":1,"e5":1,"928":2},
        {"8d":5},{"685":21},{"8d":5},{"685":22},
        {"8d":4},{"e5":33,"8d":4},
    ]
    chapters = []
    for name, amounts in zip(a.CHAPTERS, shares):
        added = []
        for prefix, count in amounts.items():
            for n in range(count):
                added.append({
                    "id": f"editorial:synthetic:{name}:{prefix}:{n}",
                    "provenance": {
                        "kind": "ORIGINAL_EDITORIAL_EXPANSION",
                        "parentBundleHashDeclaredOnly": short[prefix],
                        "origin": "SHAPE_VERIFIED_EXTERNAL_PARENT_BYTES_NOT_VERIFIED",
                    },
                })
        if name == "c03":
            added.append({"id": a.FOREIGN_ID, "provenance": {
                "kind": "CROSS_LIBRARY_SOURCE_REFERENCE",
                "origin": "STRUCTURE_VERIFIED_EXTERNAL_LIBRARY_BYTES_NOT_VERIFIED",
            }})
        chapters.append({
            "chapter": name, "counts": {"added": len(added)},
            "addedEntities": added,
        })
    return {
        "status": "PASS_SCOPED_LINEAGE_NOT_CANONICAL",
        "sourceHead": a.PIN145,
        "counts": {"before": 382, "after": 562,
                   "added": 180, "removed": 0, "changedShared": 12},
        "provenanceClasses": {
            "ORIGINAL_EDITORIAL_EXPANSION": 179,
            "CROSS_LIBRARY_SOURCE_REFERENCE": 1,
        },
        "chapters": chapters,
        "distinctAddedIds": 180,
        "crossChapterNewIdReuses": {},
    }


class HistoricalParentEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.report = fixture()

    def test_seven_groups_179_expansions_stay_unverified(self):
        r = a.audit(self.report, [])
        self.assertEqual(r["declaredParentGroups"], 7)
        self.assertEqual(r["addedExpansionOccurrences"], 179)
        self.assertEqual(r["historicalParentGroupsVerified"], 0)
        self.assertTrue(all(
            not x["historicalParentBytesVerified"] for x in r["groups"]))
        self.assertFalse(r["publishable"])

    def test_review_metadata_cannot_prove_historical_bytes(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / "new.html"
            p.write_text('<script id="editorial-learning-bundle">'
                         + json.dumps({
                             "contentRevision": "1.47",
                             "audit": {"revision": "1.47",
                                       "previousRevisionAudit": {"revision": "1.10"}},
                             "historicalParentSha": next(iter(a.PARENTS)),
                         }) + "</script>", encoding="utf-8")
            r = a.audit(self.report, [p])
            self.assertEqual(r["observedBundles"][0]["auditHistoryRevisionCount"], 2)
            self.assertEqual(r["historicalParentGroupsVerified"], 0)
            self.assertTrue(all(not x["digestMatchCandidates"] for x in r["groups"]))

    def test_noncanonical_status_rejected(self):
        self.report["status"] = "CANONICAL"
        with self.assertRaisesRegex(ValueError, "LINEAGE_STATUS_OR_PIN_MISMATCH"):
            a.inventory(self.report)

    def test_wrong_source_head_rejected(self):
        self.report["sourceHead"] = "0" * 40
        with self.assertRaisesRegex(ValueError, "LINEAGE_STATUS_OR_PIN_MISMATCH"):
            a.inventory(self.report)

    def test_wrong_total_rejected(self):
        self.report["counts"]["added"] = 179
        with self.assertRaisesRegex(ValueError, "LINEAGE_COUNTS_DRIFT"):
            a.inventory(self.report)

    def test_wrong_chapter_order_rejected(self):
        self.report["chapters"].reverse()
        with self.assertRaisesRegex(ValueError, "CHAPTER_SCOPE_OR_ORDER_DRIFT"):
            a.inventory(self.report)

    def test_local_duplicate_rejected(self):
        rows = self.report["chapters"][0]["addedEntities"]
        rows[1]["id"] = rows[0]["id"]
        with self.assertRaisesRegex(ValueError, "DUPLICATE_ADDED_ID_IN_CHAPTER"):
            a.inventory(self.report)

    def test_cross_chapter_reuse_requires_original_report(self):
        a_id = self.report["chapters"][1]["addedEntities"][0]["id"]
        self.report["chapters"][2]["addedEntities"][0]["id"] = a_id
        self.report["distinctAddedIds"] = 179
        self.report["crossChapterNewIdReuses"] = {
            a_id: ["c13", "c09-a"],
        }
        r = a.audit(self.report, [])
        self.assertEqual(r["addedExpansionOccurrences"], 179)
        self.report["crossChapterNewIdReuses"] = {}
        with self.assertRaisesRegex(ValueError, "CROSS_CHAPTER_REUSE_REPORT_DRIFT"):
            a.inventory(self.report)

    def test_declared_hash_forgery_rejected(self):
        self.report["chapters"][0]["addedEntities"][0]["provenance"][
            "parentBundleHashDeclaredOnly"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "HASH_GROUP_DISTRIBUTION_DRIFT"):
            a.inventory(self.report)

    def test_prior_false_approval_rejected(self):
        self.report["chapters"][0]["addedEntities"][0]["provenance"][
            "origin"] = "VERIFIED"
        with self.assertRaisesRegex(ValueError, "FALSE_PARENT_VERIFICATION_CLAIM"):
            a.inventory(self.report)

    def test_c03_foreign_reference_cannot_be_relabelled(self):
        self.report["chapters"][5]["addedEntities"][-1][
            "provenance"]["kind"] = "ORIGINAL_EDITORIAL_EXPANSION"
        with self.assertRaisesRegex(ValueError, "MALFORMED_PARENT_HASH"):
            a.inventory(self.report)

    def test_html_without_bundle_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / "bad.html"
            p.write_text("<html>missing</html>", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "EMBEDDED_BUNDLE_NOT_UNIQUE"):
                a.inspect_bundle(p)

    def test_duplicate_json_key_rejected(self):
        with self.assertRaisesRegex(ValueError, "DUPLICATE_JSON_KEY"):
            a.strict_json(b'{"x":1,"x":2}')

    def test_nan_json_rejected(self):
        with self.assertRaisesRegex(ValueError, "NON_FINITE_JSON"):
            a.strict_json(b'{"x":NaN}')

    def test_digest_match_without_archive_pin_never_approves(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / "version.html"
            p.write_text('<script id="editorial-learning-bundle">'
                         + json.dumps({"contentRevision": "1.10"}) + "</script>")
            actual = a.inspect_bundle(p)["htmlSha256"]
            with patch.object(a, "PARENTS", dict(a.PARENTS, **{actual: 1})):
                with self.assertRaisesRegex(ValueError, "HASH_GROUP_DISTRIBUTION_DRIFT"):
                    a.audit(self.report, [])

    def test_canonical_serialization_stable(self):
        source = a.canonical_json(self.report)
        self.assertEqual(a.audit(a.strict_json(source), [])["rightsStatus"],
                         "UNKNOWN")


if __name__ == "__main__":
    unittest.main()
