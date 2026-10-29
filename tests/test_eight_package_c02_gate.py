"""Offline negative regressions for the scoped eight-package gate (no network)."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/check_eight_package_c02.py"
SPEC = importlib.util.spec_from_file_location("check_eight_package_c02", SCRIPT)
gate = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gate)


class GateNegativeTests(unittest.TestCase):
    def test_duplicate_ids_are_rejected(self):
        with self.assertRaisesRegex(AssertionError, "duplicate entity ID"):
            gate.ids_of({"entities": [{"id": "e1"}, {"id": "e1"}]})

    def test_distinct_ids_are_preserved(self):
        self.assertEqual(gate.ids_of({"entities": [{"id": "e1"}, {"id": "e2"}]}),
                         ["e1", "e2"])

    def test_false_condition_is_rejected(self):
        with self.assertRaisesRegex(AssertionError, "boundary"):
            gate.require(False, "boundary")

    def test_repository_traversal_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with patch.object(gate, "ROOT", root):
                with self.assertRaisesRegex(AssertionError, "escapes repository"):
                    gate.load(root / ".." / "not-a-repository-file.json")

    def test_valid_scoped_json_load(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            path = root / "data.json"
            path.write_text(json.dumps({"status": "PROPOSED"}), encoding="utf-8")
            with patch.object(gate, "ROOT", root):
                self.assertEqual(gate.load(path), {"status": "PROPOSED"})


if __name__ == "__main__":
    unittest.main()
