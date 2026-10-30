"""Portable persisted pin comparison versus native Windows inventory keys.

PureWindowsPath makes the separator regressions executable on non-Windows CI.
No source, metadata, SHA pin or approval mutation is performed.
"""
import sys
import unittest
from pathlib import Path, PureWindowsPath

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import process_basics_review
import scheduling_basics_review


class WindowsPinInventoryRegression(unittest.TestCase):
    def test_os_companion_pin_paths_use_posix_serialization(self):
        root = PureWindowsPath(r"C:\SecurityLearning")
        path = root / "content" / "drafts" / "info-process-engineer" / "c02" / "module.json"
        expected = "content/drafts/info-process-engineer/c02/module.json"
        self.assertEqual(process_basics_review.portable_pin_path(path, root), expected)
        self.assertEqual(scheduling_basics_review.portable_pin_path(path, root), expected)

    def test_native_inventory_key_is_not_a_persisted_pin_path(self):
        root = PureWindowsPath(r"D:\repo")
        file = root / "content" / "drafts" / "c02" / "lesson.ko.md"
        native = str(file.relative_to(root))
        pinned = file.relative_to(root).as_posix()
        self.assertEqual(native, r"content\drafts\c02\lesson.ko.md")
        self.assertEqual(pinned, "content/drafts/c02/lesson.ko.md")
        self.assertNotEqual(native, pinned)


if __name__ == "__main__":
    unittest.main()
