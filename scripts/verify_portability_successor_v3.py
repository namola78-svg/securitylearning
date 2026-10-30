#!/usr/bin/env python3
"""Verify the separate byte-preservation/UTF-8 successor, without source approval."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
BASE = "99f6fb463fcca3e2d8a115a7309a7a8700f4c617"
MANIFEST = "ontology/successor-source-contract-v3/manifest.json"
SELF = "scripts/verify_portability_successor_v3.py"
TEST = "tests/test_editorial_review_handoff.py"
ATTR = ".gitattributes"
V2 = "ontology/successor-source-contract-v2/manifest.json"
EXPECTED = {ATTR, TEST, SELF, MANIFEST}
HISTORICAL_TEST_BLOB = "d58570b4d2ffd1c716269e8e7d8d39ce7c4020fe"
EXPECTED_ATTR = (
    "# Preserve tracked Git blob bytes across Windows/Linux checkout and check-in.\n"
    "# Historical SHA-256 and Git Blob pins are raw-byte contracts; no CRLF conversion.\n"
    "# This does not alter any historical source file or authorize a new source version.\n"
    "* -text\n"
).encode("utf-8")
AUTHORITY = {
    "semanticApproval": "HOLD", "officialMappingApproval": "HOLD",
    "rightsStatus": "UNKNOWN", "publicationDecision": "HOLD",
    "publishable": False, "canonicalWrites": 0, "learnerEvidenceWrites": 0
}

def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)

def git(*args: str, checked: bool = True) -> bytes:
    proc = subprocess.run(["git", "-C", str(ROOT), *args],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if checked and proc.returncode:
        raise RuntimeError(f"git {args[0]} failed: {proc.stderr.decode('utf-8', errors='replace')}")
    return proc.stdout

def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def blob(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\\0" + data).hexdigest()

def json_strict(data: bytes):
    def pairs(rows):
        value = {}
        for key, item in rows:
            require(key not in value, "DUPLICATE_JSON_KEY")
            value[key] = item
        return value
    return json.loads(data.decode("utf-8"), object_pairs_hook=pairs)

def file_bytes(rel: str) -> bytes:
    require("\\" not in rel and ".." not in rel.split("/") and not rel.startswith("/"), "UNSAFE_PATH")
    path = ROOT.joinpath(*rel.split("/"))
    require(not path.is_symlink(), f"SYMLINK_BLOCKED:{rel}")
    resolved = path.resolve(strict=True)
    resolved.relative_to(ROOT.resolve())
    require(resolved.is_file(), f"NOT_FILE:{rel}")
    raw = resolved.read_bytes()
    require(raw == git("show", "HEAD:" + rel), f"CHECKOUT_BYTE_DRIFT:{rel}")
    return raw

def validate_manifest(data: dict, measured: dict) -> None:
    require(data == measured, "V3_MANIFEST_MISMATCH_OR_AUTHORITY_ESCALATION")

def verify() -> None:
    require(git("rev-parse", "--is-inside-work-tree").strip() == b"true", "NOT_GIT_WORKTREE")
    require(subprocess.run(["git", "-C", str(ROOT), "merge-base", "--is-ancestor", BASE, "HEAD"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0,
            "BASE_161_NOT_ANCESTOR")
    require(git("status", "--porcelain", "-z", "--untracked-files=no") == b"", "TRACKED_WORKTREE_DIRTY")
    changed = {x.decode("utf-8") for x in git("diff", "--name-only", "-z", BASE, "HEAD", "--").split(b"\\0") if x}
    require(changed == EXPECTED, f"UNEXPECTED_SUCCESSOR_CHANGE_SCOPE:{sorted(changed)}")
    require(git("rev-parse", BASE + ":" + TEST).decode().strip() == HISTORICAL_TEST_BLOB,
            "HISTORICAL_TEST_BLOB_CHANGED")
    for path in (ATTR, TEST, SELF, MANIFEST, V2):
        file_bytes(path)
    require(file_bytes(ATTR) == EXPECTED_ATTR, "GITATTRIBUTES_NOT_BYTE_PRESERVING")
    attr_status = git("check-attr", "text", "--", "content/validation/ontology-catalog.json",
                      "scripts/editorial_review_handoff.py", TEST).decode("utf-8")
    require(len(attr_status.splitlines()) == 3 and all(x.endswith(": text: unset")
             for x in attr_status.splitlines()), "GIT_ATTRIBUTES_NOT_UNSET")
    raw_test = file_bytes(TEST)
    source = ast.parse(raw_test.decode("utf-8"))
    calls = [node for node in ast.walk(source) if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Attribute)
             and node.func.attr in {"read_text", "write_text"}]
    require(len(calls) == 7, f"UNEXPECTED_TEST_IO_CALL_COUNT:{len(calls)}")
    require(all(any(kw.arg == "encoding" and isinstance(kw.value, ast.Constant)
                    and kw.value.value == "utf-8" for kw in call.keywords)
                for call in calls), "TEST_ENCODING_NOT_EXPLICIT_UTF8")
    hashes = {rel: {"sha256": sha(file_bytes(rel)), "gitBlobSha": blob(file_bytes(rel))}
              for rel in (ATTR, TEST)}
    hashes[TEST]["baselineGitBlobSha"] = HISTORICAL_TEST_BLOB
    measured = {
        "format": "securitylearning.byte-preserving-checkout-and-utf8-successor",
        "version": 3,
        "baseHead": BASE,
        "scope": "WINDOWS_PORTABILITY_RAW_BYTE_CHECKOUT_AND_EXPLICIT_UTF8",
        "historicalPins": {
            "count": 1179, "source": "ORIGINAL_PR137_ONLY",
            "modifiedHistoricalPinEntries": 0, "supersedesV2": False
        },
        "sourceContractV2": {"path": V2, "sha256": sha(file_bytes(V2)),
                             "gitBlobSha": blob(file_bytes(V2))},
        "modifiedPaths": sorted([ATTR, TEST]),
        "addedContractPaths": sorted([MANIFEST, SELF]),
        "newFileHashes": hashes,
        "verifier": {"path": SELF, "sha256": sha(file_bytes(SELF)),
                     "gitBlobSha": blob(file_bytes(SELF))},
        "authority": AUTHORITY,
        "execution": {"windowsFreshCheckout": "NOT_VERIFIED",
                      "reviewHandoffWithoutPythonUtf8": "NOT_VERIFIED",
                      "remoteCI": "NOT_VERIFIED"}
    }
    validate_manifest(json_strict(file_bytes(MANIFEST)), measured)
    print("PASS_SCOPED_V3_BYTE_PROVENANCE_NOT_CANONICAL")
    print("Baseline PR161 preserved; 1179 historical pins unchanged; V2 contract unchanged.")
    print("Separate Windows fresh-checkout and 23-test execution still required.")

def selftest() -> None:
    good = {"authority": AUTHORITY, "status": "HOLD"}
    validate_manifest(good, good.copy())
    for mutation in ({"authority": {**AUTHORITY, "publishable": True}, "status": "HOLD"},
                     {"authority": AUTHORITY, "status": "APPROVED"},
                     {"authority": AUTHORITY, "status": "HOLD", "extra": True}):
        try:
            validate_manifest(mutation, good)
        except ValueError:
            pass
        else:
            raise AssertionError("negative case accepted")
    print("PASS_V3_NEGATIVE_TESTS=3")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("verify", "selftest"))
    args = parser.parse_args()
    try:
        selftest() if args.action == "selftest" else verify()
    except (ValueError, OSError, RuntimeError, SyntaxError, KeyError, TypeError) as exc:
        print(f"FAIL_CLOSED:{type(exc).__name__}:{exc}", file=sys.stderr)
        raise SystemExit(2)
