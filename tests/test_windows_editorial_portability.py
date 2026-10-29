"""Negative regressions for strict path-only editorial equivalence validation."""
import importlib.util
import unittest
from pathlib import Path

FILE = Path(__file__).resolve().parents[1] / "scripts/validate_windows_editorial_portability.py"
SPEC = importlib.util.spec_from_file_location("windows_editorial_portability", FILE)
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


class WindowsEditorialPathContract(unittest.TestCase):
    def test_exact_json_no_differences(self):
        saved = {"path": "content/a/b.json", "publishable": False}
        actual, changes, problems = mod.canonicalize_and_compare(saved, saved)
        self.assertEqual(actual, saved)
        self.assertEqual((changes, problems), ([], []))

    def test_path_only_changes_accepted(self):
        saved = {"entries": [{"moduleFile": "content/drafts/c02/module.json"}]}
        actual = {"entries": [{"moduleFile": r"content\drafts\c02\module.json"}]}
        normalized, changes, problems = mod.canonicalize_and_compare(actual, saved)
        self.assertEqual(normalized, saved)
        self.assertEqual(len(changes), 1)
        self.assertEqual(problems, [])

    def test_unrelated_content_change_fails(self):
        expected = {"title": "Expected content"}
        _, _, issues = mod.canonicalize_and_compare({"title": "Unexpected content"}, expected)
        self.assertTrue(issues)

    def test_publishable_escalation_fails(self):
        expected = {"publishable": False, "canonicalWrites": 0}
        _, _, issues = mod.canonicalize_and_compare({"publishable": True, "canonicalWrites": 1}, expected)
        self.assertEqual(len(issues), 2)

    def test_unknown_path_cannot_be_normalized(self):
        expected = {"x": "some/prefix/file"}
        actual = {"x": r"some\prefix\file"}
        _, changes, issues = mod.canonicalize_and_compare(actual, expected)
        self.assertEqual(changes, [])
        self.assertTrue(issues)

    def test_restricted_seven_paths(self):
        allowed = {"workbook": {"readerPath": "content/docs/x.md"}}
        changed = {"workbook": {"readerPath": r"content\docs\x.md"}}
        normalized, changes, issues = mod.canonicalize_and_compare(changed, allowed, gate="sevenPackage")
        self.assertEqual(normalized, allowed)
        self.assertEqual(len(changes), 1)
        self.assertEqual(issues, [])
        bad = {"workbook": {"otherPath": "content/docs/x.md"}}
        _, changes, issues = mod.canonicalize_and_compare(
            {"workbook": {"otherPath": r"content\docs\x.md"}}, bad, gate="sevenPackage")
        self.assertFalse(changes)
        self.assertTrue(issues)

    def test_parent_directory_escape_rejected(self):
        for stored in ("../secret", "content/../secret", "content/../../secret",
                       "content/./secret", "content//secret"):
            with self.subTest(stored=stored):
                _, changes, issues = mod.canonicalize_and_compare(
                    {"file": stored.replace("/", "\\")}, {"file": stored})
                self.assertEqual(changes, [])
                self.assertTrue(issues)

    def test_allowed_roots_still_work(self):
        for stored in ("content/a.json", "scripts/validate.py", "ontology/spec.md",
                       "web/lib/a.ts", ".github/workflows/pr.yml"):
            with self.subTest(stored=stored):
                normalized, changes, issues = mod.canonicalize_and_compare(
                    {"path": stored.replace("/", "\\")}, {"path": stored})
                self.assertEqual(normalized, {"path": stored})
                self.assertEqual(len(changes), 1)
                self.assertEqual(issues, [])

    def test_missing_key_and_list_length_fail(self):
        _, _, issues = mod.canonicalize_and_compare({"v": [1]}, {"v": [1, 2], "publicationDecision": "HOLD"})
        self.assertGreaterEqual(len(issues), 2)

    def test_path_as_key_can_be_normalized(self):
        saved = {"relevantInputSha256": {"content/drafts/a.json": "abcd"}}
        actual = {"relevantInputSha256": {r"content\drafts\a.json": "abcd"}}
        normalized, changes, issues = mod.canonicalize_and_compare(actual, saved)
        self.assertEqual(normalized, saved)
        self.assertEqual(len(changes), 1)
        self.assertEqual(issues, [])


if __name__ == "__main__":
    unittest.main()
