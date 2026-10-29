"""Regression checks for the C02 editorial package candidate."""
import copy
import sys
import tempfile
import shutil
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import validate_c02_learning_package as target

class C02LearningPackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.package = target.load(ROOT / "content/drafts/info-process-engineer/c02/learning-package.json")

    def test_source_aligned_package_passes(self):
        result = target.validate(ROOT, self.package)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["entities"], 53)
        self.assertEqual(result["objectiveRoutes"], 4)

    def test_source_hash_pins_match_and_detect_real_byte_mutation(self):
        base = ROOT / "content/drafts/info-process-engineer/c02"
        audit = target.source_hash_audit(base, self.package)
        self.assertTrue(all(row["matches"] for row in audit))
        with tempfile.TemporaryDirectory() as temp:
            copied = Path(temp)
            for row in self.package["files"]:
                shutil.copyfile(base / row["path"], copied / row["path"])
            path = copied / "module.json"
            path.write_bytes(path.read_bytes() + b" ")
            changed = target.source_hash_audit(copied, self.package)
            self.assertFalse(next(row for row in changed if row["path"] == "module.json")["matches"])

    def test_source_hash_normalizes_only_crlf(self):
        self.assertEqual(target.source_sha(b"a\nb\n"), target.source_sha(b"a\r\nb\r\n"))
        self.assertNotEqual(target.source_sha(b"a\nb\n"), target.source_sha(b"a\rb\n"))

    def test_duplicate_editorial_id_is_rejected(self):
        package = copy.deepcopy(self.package)
        package["entities"][1]["id"] = package["entities"][0]["id"]
        with self.assertRaisesRegex(AssertionError, "duplicate entity ID"):
            target.validate(ROOT, package)

    def test_dangling_relation_is_rejected(self):
        package = copy.deepcopy(self.package)
        package["relations"][0]["target"] = "editorial:objective:missing"
        with self.assertRaisesRegex(AssertionError, "dangling relation endpoint"):
            target.validate(ROOT, package)

    def test_wrong_relation_direction_is_rejected(self):
        package = copy.deepcopy(self.package)
        package["relations"][0]["source"] = package["concepts"][0]["id"]
        with self.assertRaisesRegex(AssertionError, "domain/range or direction"):
            target.validate(ROOT, package)

    def test_duplicate_relation_is_rejected(self):
        package = copy.deepcopy(self.package)
        package["relations"].append(copy.deepcopy(package["relations"][0]))
        with self.assertRaisesRegex(AssertionError, "duplicate relation"):
            target.validate(ROOT, package)

    def test_official_mapping_promotion_is_rejected(self):
        package = copy.deepcopy(self.package)
        package["relations"][0]["officialMapping"] = True
        with self.assertRaises(AssertionError):
            target.validate(ROOT, package)

    def test_rights_promotion_is_rejected(self):
        package = copy.deepcopy(self.package)
        package["assetReviewRecords"][0]["allowedActions"]["redistribute"] = "YES"
        with self.assertRaises(AssertionError):
            target.validate(ROOT, package)

    def test_q6_boundary_cannot_be_promoted(self):
        package = copy.deepcopy(self.package)
        package["sourceProvenance"]["scopeBoundaryQuestionIds"].remove("Q6")
        with self.assertRaises(AssertionError):
            target.validate(ROOT, package)

if __name__ == "__main__":
    unittest.main()
