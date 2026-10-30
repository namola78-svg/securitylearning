"""Pure Windows-path serialization regression without touching source inputs."""
from pathlib import PureWindowsPath
import sys
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import editorial_review_handoff as objective
import security_annotation_review as security


class ReviewPathSerializationTests(unittest.TestCase):
    def test_objective_windows_paths_are_posix(self):
        root = PureWindowsPath(r"C:\repo")
        file = root / "content" / "drafts" / "c02" / "practice.ko.json"
        self.assertEqual(objective.serialized_relative(file, root),
                         "content/drafts/c02/practice.ko.json")
        self.assertEqual(objective.normalized_warning_file(
                         r"content\drafts\c02\practice.ko.json"),
                         "content/drafts/c02/practice.ko.json")

    def test_security_windows_paths_and_hash_keys_are_posix(self):
        root = PureWindowsPath(r"D:\securitylearning")
        file = root / "content" / "validation" / "review" / "source.json"
        self.assertEqual(security.serialized_relative(file, root),
                         "content/validation/review/source.json")
        self.assertEqual(security.normalized_source_keys(
                         {r"content\validation\review\source.json": "pin"}),
                         {"content/validation/review/source.json": "pin"})


if __name__ == "__main__":
    unittest.main()
