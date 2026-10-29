"""The C02 overlay must fail closed when pinned external inputs are absent or redirected."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/validate_c02_navigation_overlay.py"
OVERLAY = ROOT / "content/integrations/c02-navigation-overlay-20261029/index.json"


class C02NavigationOverlayTests(unittest.TestCase):
    def isolated_root(self, root):
        overlay_path = root / "content/integrations/c02-navigation-overlay-20261029/index.json"
        overlay_path.parent.mkdir(parents=True)
        shutil.copy2(OVERLAY, overlay_path)
        base_path = root / "content/integrations/scheduling-navigation-20261027/index.json"
        base_path.parent.mkdir(parents=True)
        shutil.copy2(ROOT / "content/integrations/scheduling-navigation-20261027/index.json", base_path)

    def test_missing_pinned_c02_source_is_not_reported_as_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.isolated_root(root)
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 1)
            report = json.loads(result.stdout)
            self.assertEqual(report["status"], "FAIL")
            self.assertIn("learning-package.json", report["reason"])

    def test_overlay_source_path_cannot_escape_checkout(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.isolated_root(root)
            overlay = json.loads(OVERLAY.read_text(encoding="utf-8"))
            overlay["baseIndexPath"] = "../../outside.json"
            overlay_path = root / "content/integrations/c02-navigation-overlay-20261029/index.json"
            overlay_path.write_text(json.dumps(overlay), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 1)
            report = json.loads(result.stdout)
            self.assertEqual(report["status"], "FAIL")
            self.assertIn("source path escapes repository root", report["reason"])


    def test_c02_source_ref_drift(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.isolated_root(root)

            relative = "content/drafts/info-process-engineer/c02/learning-package.json"
            source = root / relative
            source.parent.mkdir(parents=True)
            shutil.copy2(ROOT / relative, source)

            overlay_path = root / "content/integrations/c02-navigation-overlay-20261029/index.json"
            overlay = json.loads(overlay_path.read_text(encoding="utf-8"))
            overlay["c02SourceRef"] = "0" * 40
            overlay_path.write_text(json.dumps(overlay), encoding="utf-8")

            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root)],
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 1)
            report = json.loads(result.stdout)
            self.assertEqual(report["status"], "FAIL")
            self.assertIn("SOURCE_REF_DRIFT", report["issues"])


if __name__ == "__main__":
    unittest.main()
