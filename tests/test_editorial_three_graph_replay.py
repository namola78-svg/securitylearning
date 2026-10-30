"""Offline fail-closed contract tests; not a substitute for pinned RDF replay."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/replay_editorial_three_graph_independent.py"
spec = importlib.util.spec_from_file_location("independent_replay", SCRIPT)
replay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)


class ReplayGateTests(unittest.TestCase):
    def test_pins_are_full_immutable_shas(self):
        self.assertEqual(len(replay.P141), 40)
        self.assertEqual(len(replay.P145), 40)
        self.assertNotEqual(replay.P141, replay.P145)

    def test_missing_package_fails_closed(self):
        with patch.object(replay.sys, "version_info", (3, 12, 0)):
            with patch.object(replay.shutil, "which", return_value="/bin/git"):
                with patch.object(replay, "version", side_effect=replay.PackageNotFoundError("rdflib")):
                    with self.assertRaisesRegex(RuntimeError, "DEPENDENCY_MISSING"):
                        replay.check_environment()

    def test_wrong_engine_version_fails_closed(self):
        with patch.object(replay.sys, "version_info", (3, 12, 0)):
            with patch.object(replay.shutil, "which", return_value="/bin/git"):
                with patch.object(replay, "version", return_value="999.0"):
                    with self.assertRaisesRegex(RuntimeError, "ENGINE_VERSION_DRIFT"):
                        replay.check_environment()

    def test_wrong_head_fails_closed(self):
        with patch.object(replay, "run", side_effect=[None, None, None, None, "0" * 40 + "\n"]):
            with self.assertRaisesRegex(RuntimeError, "PINNED_HEAD_MISMATCH"):
                replay.checkout(Path("/virtual/repo"), replay.P141)

    def test_missing_generated_evidence_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(RuntimeError, "EVIDENCE_MISSING"):
                replay.evidence_check(Path(tmp), "result.json", {})

    def test_prior_hold_cannot_be_laundered_to_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "result.json"
            path.write_text('{"status":"HOLD","exitCode":0}', encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "GENERATOR_NOT_PASS"):
                replay.evidence_check(Path(tmp), "result.json", {})


if __name__ == "__main__":
    unittest.main()
