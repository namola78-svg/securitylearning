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
    def test_collision_free_packages_do_not_raise(self):
        gate.require_no_cross_package_collision({"entity:new"}, {"entity:old"})
        gate.require_no_cross_package_collision({"entity:new"}, set())

    def test_cross_package_collision_is_rejected(self):
        with self.assertRaisesRegex(AssertionError, "cross-package duplicate editorial ID"):
            gate.require_no_cross_package_collision({"entity:dup"}, {"entity:dup"})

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

    def test_git_blob_matches_known_git_hash(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "fixture.txt"
            path.write_bytes(bytes([104, 101, 108, 108, 111, 10]))
            self.assertEqual(gate.git_blob_sha(path),
                             "ce013625030ba8dba906f756967f9e9ca394464a")

    def test_git_blob_detects_byte_mutation(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "fixture.txt"
            path.write_bytes(bytes([104, 101, 108, 108, 111, 10]))
            original = gate.git_blob_sha(path)
            path.write_bytes(b"hello")
            self.assertNotEqual(gate.git_blob_sha(path), original)

    def test_pinned_committed_source_allows_crlf_checkout(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "fixture.txt"
            committed = b"first\nsecond\n"
            path.write_bytes(b"first\r\nsecond\r\n")
            pin = gate.git_blob_sha_from_bytes(committed)
            gate.verify_pinned_checkout(path, pin, committed)

    def test_pinned_source_rejects_content_drift(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "fixture.txt"
            committed = b"first\nsecond\n"
            path.write_bytes(b"first\r\nchanged\r\n")
            pin = gate.git_blob_sha_from_bytes(committed)
            with self.assertRaisesRegex(AssertionError, "differs from pinned"):
                gate.verify_pinned_checkout(path, pin, committed)

    def test_pinned_source_rejects_pin_not_matching_head_blob(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "fixture.txt"
            committed = b"first\n"
            path.write_bytes(committed)
            with self.assertRaisesRegex(AssertionError, "committed Git blob"):
                gate.verify_pinned_checkout(path, "0" * 40, committed)

    def test_relative_source_path_cannot_escape_root(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with patch.object(gate, "ROOT", root):
                with self.assertRaisesRegex(AssertionError, "escapes repository"):
                    gate.resolve_in_root("../outside.json")

    def test_absolute_source_path_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with patch.object(gate, "ROOT", root):
                with self.assertRaisesRegex(AssertionError, "absolute repository path"):
                    gate.resolve_in_root(root / "inside.json")

    def test_safe_relative_source_path(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with patch.object(gate, "ROOT", root):
                self.assertEqual(gate.resolve_in_root("content/index.json"),
                                 (root / "content/index.json").resolve())

    def test_valid_scoped_json_load(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            path = root / "data.json"
            path.write_text(json.dumps({"status": "PROPOSED"}), encoding="utf-8")
            with patch.object(gate, "ROOT", root):
                self.assertEqual(gate.load(path), {"status": "PROPOSED"})


if __name__ == "__main__":
    unittest.main()
