"""Regression checks for Windows CP949 defaults and Git raw-byte pinning.

These checks are read-only. They do not approve sources or mutate any authority.
"""
from __future__ import annotations

import ast
import fnmatch
import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = Path("ontology/editorial-rdf-v1/inputs.json")
CATALOG = Path("content/validation/ontology-catalog.json")
TEXT_IO = (
    "tests/test_editorial_definition_integrity.py",
    "tests/test_audit_residual_editorial_json.py",
    "scripts/editorial_rdf.py",
)


def literal_assignment(path: Path, name: str) -> str:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for stmt in tree.body:
        if isinstance(stmt, ast.Assign):
            if any(isinstance(t, ast.Name) and t.id == name for t in stmt.targets):
                return ast.literal_eval(stmt.value)
    raise AssertionError("MISSING_PIN:" + name)


def git_blob(raw: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\\0" + raw).hexdigest()


class WindowsBytePortabilityTests(unittest.TestCase):
    def test_pinned_catalog_raw_sha256(self):
        expected = literal_assignment(ROOT / "scripts/content_integrity.py", "CATALOG_SHA256")
        raw = (ROOT / CATALOG).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), expected,
                         "CATALOG_RAW_BYTES_MISMATCH (check Windows CRLF checkout)")

    def test_manifest_and_all_20_source_pins(self):
        raw = (ROOT / MANIFEST).read_bytes()
        expected = literal_assignment(ROOT / "scripts/editorial_rdf.py", "MANIFEST_SHA256")
        self.assertEqual(hashlib.sha256(raw).hexdigest(), expected,
                         "RDF_MANIFEST_RAW_BYTES_MISMATCH (check Windows CRLF checkout)")
        manifest = json.loads(raw.decode("utf-8"))
        contract = json.loads((ROOT / "ontology/editorial-rdf-v1/contract.json")
                              .read_text(encoding="utf-8"))
        self.assertEqual(manifest["sourceHead"], contract["sourceHead"])
        self.assertEqual(len(manifest["files"]), 20)
        for item in manifest["files"]:
            with self.subTest(path=item["path"]):
                data = (ROOT / item["path"]).read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(), item["sha256"])
                self.assertEqual(git_blob(data), item["gitBlobSha"])

    def test_git_attributes_preserve_all_pinned_raw_bytes(self):
        rows = (ROOT / ".gitattributes").read_text(encoding="utf-8").splitlines()
        patterns = [row.split()[0] for row in rows
                    if row.strip() and not row.lstrip().startswith("#")
                    and row.split()[-1] == "-text"]
        manifest = json.loads((ROOT / MANIFEST).read_text(encoding="utf-8"))
        for path in [CATALOG.as_posix(), MANIFEST.as_posix(),
                     "ontology/editorial-rdf-v1/contract.json",
                     *(item["path"] for item in manifest["files"])]:
            with self.subTest(path=path):
                self.assertTrue(any(fnmatch.fnmatchcase(path, p) for p in patterns),
                                "RAW_BYTE_PIN_NOT_PROTECTED:" + path)

    def test_all_target_file_reads_and_writes_explicitly_use_utf8(self):
        # An omitted encoding silently selects CP949 on affected Windows hosts.
        for filename in TEXT_IO:
            with self.subTest(file=filename):
                tree = ast.parse((ROOT / filename).read_text(encoding="utf-8"))
                count = 0
                for call in ast.walk(tree):
                    if not isinstance(call, ast.Call):
                        continue
                    if not isinstance(call.func, ast.Attribute):
                        continue
                    if call.func.attr not in {"read_text", "write_text"}:
                        continue
                    count += 1
                    kw = next((k.value for k in call.keywords if k.arg == "encoding"), None)
                    self.assertIsInstance(kw, ast.Constant,
                                          f"{filename}:{call.lineno}: missing explicit UTF-8")
                    self.assertEqual(kw.value, "utf-8",
                                     f"{filename}:{call.lineno}: non-UTF-8 encoding")
                self.assertGreater(count, 0)


if __name__ == "__main__":
    unittest.main()
