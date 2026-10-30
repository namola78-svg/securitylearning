"""Offline synthetic tests for scoped/global Git byte-preservation policies.

These tests exercise source-byte checks; they do not substitute for the two actual
SecurityLearning immutable commits, original 1179 pins, or full V3 verification.
"""
import importlib.util
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/audit_cross_branch_source_bytes.py"
spec = importlib.util.spec_from_file_location("cross_branch_bytes", SCRIPT)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def git(root, *args):
    result = subprocess.run(["git", "-C", str(root), *args], capture_output=True,
                            text=True, encoding="utf-8", check=True)
    return result.stdout.strip()


def put(root, rel, raw):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)


class CrossBranchSourceByteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "fixture"
        self.root.mkdir()
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "fixture@example.invalid")
        git(self.root, "config", "user.name", "Fixture")
        git(self.root, "config", "core.autocrlf", "false")
        rows = []
        for i in range(17):
            fields = {}
            for role, name in (("lesson", "lesson.ko.md"), ("practice", "practice.ko.json"),
                               ("answers", "answers.ko.md"), ("metadata", "module.json")):
                rel = f"drafts/info-process-engineer/c{i+1:02d}/{name}"
                raw = f"한글 content {i+1} {role}\nA\nB\n".encode("utf-8")
                put(self.root, "content/" + rel, raw)
                fields[role] = {"path": rel, "blobSha": audit.git_blob(raw)}
            rows.append({"files": fields})
        self.catalog = b'{"catalog":"original"}\n'
        put(self.root, audit.PATH_CATALOG, self.catalog)
        put(self.root, audit.PATH_INDEX, (json.dumps({"modules": rows}, ensure_ascii=False) + "\n").encode("utf-8"))
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "base")
        self.base = git(self.root, "rev-parse", "HEAD")
        git(self.root, "checkout", "-q", "-b", "scoped")
        put(self.root, ".gitattributes", ("# scoped\n" + audit.POLICY_167 + "\n").encode())
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "scoped")
        self.pr167 = git(self.root, "rev-parse", "HEAD")
        git(self.root, "checkout", "-q", "-b", "global", self.base)
        attr170 = ("# global\n" + audit.POLICY_170 + "\n").encode()
        put(self.root, ".gitattributes", attr170)
        v3 = {"version": 3,
              "historicalPins": {"count": 1179, "modifiedHistoricalPinEntries": 0, "supersedesV2": False},
              "newFileHashes": {".gitattributes": {"gitBlobSha": audit.git_blob(attr170)}},
              "authority": {"semanticApproval": "HOLD", "officialMappingApproval": "HOLD",
                            "rightsStatus": "UNKNOWN", "publicationDecision": "HOLD",
                            "publishable": False, "canonicalWrites": 0, "learnerEvidenceWrites": 0}}
        put(self.root, audit.PATH_V3, (json.dumps(v3) + "\n").encode())
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "global")
        self.pr170 = git(self.root, "rev-parse", "HEAD")

    def test_valid_68_sources_preserved_across_167_and_170(self):
        result = audit.audit(self.root, self.pr167, self.pr170,
                             expected_catalog_sha=audit.sha256(self.catalog))
        self.assertEqual(result["status"], "PASS_SCOPED_CROSS_BRANCH_SOURCE_BYTES")
        self.assertEqual(result["indexedFiles"], 68)
        self.assertEqual(result["authority"]["canonical"], "HOLD")

    def test_changed_source_in_170_is_rejected(self):
        put(self.root, "content/drafts/info-process-engineer/c01/lesson.ko.md", b"tampered\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "tamper")
        changed = git(self.root, "rev-parse", "HEAD")
        with self.assertRaisesRegex(ValueError, "PR170_SOURCE_PIN_DRIFT"):
            audit.audit(self.root, self.pr167, changed, expected_catalog_sha=audit.sha256(self.catalog))

    def test_global_policy_promotion_is_rejected(self):
        put(self.root, ".gitattributes", b"* text\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "unsafe")
        changed = git(self.root, "rev-parse", "HEAD")
        with self.assertRaisesRegex(ValueError, "GITATTRIBUTES_POLICY_DRIFT"):
            audit.audit(self.root, self.pr167, changed, expected_catalog_sha=audit.sha256(self.catalog))

    def test_catalog_drift_is_rejected(self):
        put(self.root, audit.PATH_CATALOG, b'{"catalog":"changed"}\n')
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "catalog")
        changed = git(self.root, "rev-parse", "HEAD")
        with self.assertRaisesRegex(ValueError, "CATALOG_RAW_BYTES_DIVERGED"):
            audit.audit(self.root, self.pr167, changed, expected_catalog_sha=audit.sha256(self.catalog))

    def test_index_duplicate_file_path_is_rejected(self):
        data = json.loads((self.root / audit.PATH_INDEX).read_text(encoding="utf-8"))
        data["modules"][1]["files"]["lesson"]["path"] = data["modules"][0]["files"]["lesson"]["path"]
        with self.assertRaisesRegex(ValueError, "DUPLICATE_INDEX_PATH"):
            audit.index_pins((json.dumps(data)+"\n").encode())

    def test_unsafe_and_noncanonical_paths_rejected(self):
        for x in ("../bad", "x/../bad", "x//bad", "C:/bad", "x\\bad", "/etc/passwd"):
            with self.subTest(path=x), self.assertRaises(ValueError):
                audit.valid_path(x)

    def test_duplicate_json_keys_rejected(self):
        with self.assertRaisesRegex(ValueError, "DUPLICATE_JSON_KEY"):
            audit.strict_json(b'{"x":1,"x":2}')


if __name__ == "__main__":
    unittest.main()
