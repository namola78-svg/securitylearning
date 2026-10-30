#!/usr/bin/env python3
"""Fail-closed, read-only Git-object audit of the PR #170 / #176 divergence."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

BASE = "7d5f522302b7dd0f3a9e172cd0cc76d70c11f373"
HEAD170 = "2fdc4d28f11ca619463915d46009602494eff53a"
HEAD176 = "5cd71c5de4ff688a8aa85c7f3a8b72f2c322fded"
INDEX = "content/CANDIDATE_MODULE_INDEX.json"
CATALOG = "content/validation/ontology-catalog.json"
CATALOG_SHA = "f3176948554a07dd5323f19a6444e3532541aa953d5a9842aaf2d4c9d0e8f6a9"
V2 = "ontology/successor-source-contract-v2/manifest.json"
V3 = "ontology/successor-source-contract-v3/manifest.json"
V3_VERIFIER = "scripts/verify_portability_successor_v3.py"
COMMON = frozenset({".gitattributes", "scripts/scheduling_navigation_integration.py",
                    "tests/test_scheduling_navigation_integration.py"})
ONLY170 = frozenset({V2, V3, "scripts/content_integrity.py",
    "scripts/editorial_input_stability.py", "scripts/editorial_review_handoff.py",
    "scripts/process_basics_review.py", "scripts/scheduling_basics_review.py",
    "scripts/security_annotation_review.py", "scripts/seven_package_companion_integration.py",
    "scripts/six_package_sql_integration.py", "scripts/successor_source_contract_v2.py",
    V3_VERIFIER, "tests/test_editorial_review_handoff.py"})

def need(ok, code):
    if not ok:
        raise ValueError(code)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()

def safe_path(path):
    need(isinstance(path, str) and bool(path), "EMPTY_PATH")
    need(not path.startswith(("/", "\\")) and "\\" not in path and
         ":" not in path and "\x00" not in path and
         all(s not in ("", ".", "..") for s in path.split("/")), "UNSAFE_PATH")
    return path

def strict_json(raw):
    def unique(items):
        result = {}
        for key, value in items:
            need(key not in result, "DUPLICATE_JSON_KEY")
            result[key] = value
        return result
    parsed = json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                        parse_constant=lambda x: (_ for _ in ()).throw(ValueError("NONFINITE_JSON")))
    need(isinstance(parsed, dict), "EXPECTED_JSON_OBJECT")
    return parsed

def git(root, *args):
    process = subprocess.run(["git", "-C", str(root), *args], stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, check=False)
    need(process.returncode == 0, "GIT_FAILED:" + " ".join(args[:2]) + ":" +
         process.stderr.decode("utf-8", errors="replace")[-200:])
    return process.stdout

def show(root, ref, path):
    return git(root, "show", ref + ":" + safe_path(path))

def changes(root, base, head):
    return {safe_path(s.decode("utf-8")) for s in
            git(root, "diff", "--name-only", "-z", base, head, "--").split(b"\0") if s}

def classify(a, b):
    return {"both": sorted(a & b), "only170": sorted(a-b), "only176": sorted(b-a)}

def pinned_index(raw):
    index = strict_json(raw)
    modules = index.get("modules")
    need(isinstance(modules, list) and len(modules) == 17, "INDEX_MODULE_COUNT_DRIFT")
    found = {}
    for module in modules:
        need(isinstance(module, dict) and isinstance(module.get("files"), dict), "INVALID_MODULE")
        files = module["files"]
        need(set(files) == {"metadata", "lesson", "practice", "answers"}, "INDEX_ROLES_DRIFT")
        for entry in files.values():
            need(isinstance(entry, dict), "INVALID_MODULE_FILE")
            path = "content/" + safe_path(entry.get("path"))
            pin = entry.get("blobSha")
            need(isinstance(pin, str) and re.fullmatch(r"[0-9a-f]{40}", pin) is not None,
                 "INVALID_GIT_BLOB_PIN")
            need(path not in found, "DUPLICATE_PINNED_PATH")
            found[path] = pin
    need(len(found) == 68, "INDEX_FILE_COUNT_DRIFT")
    return found

def validate_v3(raw, v2_raw, verifier_raw, attr_raw):
    value = strict_json(raw)
    h = value.get("historicalPins") or {}
    need(value.get("version") == 3 and h.get("count") == 1179 and
         h.get("modifiedHistoricalPinEntries") == 0 and h.get("supersedesV2") is False,
         "V3_HISTORY_DECLARATION_DRIFT")
    v2 = value.get("sourceContractV2") or {}
    need(v2.get("sha256") == sha(v2_raw) and v2.get("gitBlobSha") == blob(v2_raw),
         "V3_V2_BINDING_DRIFT")
    verifier = value.get("verifier") or {}
    need(verifier.get("sha256") == sha(verifier_raw) and
         verifier.get("gitBlobSha") == blob(verifier_raw), "V3_VERIFIER_BINDING_DRIFT")
    need(value.get("newFileHashes", {}).get(".gitattributes", {}).get("gitBlobSha") ==
         blob(attr_raw), "V3_ATTRIBUTE_BINDING_DRIFT")
    need(value.get("authority") == {"semanticApproval": "HOLD",
         "officialMappingApproval": "HOLD", "rightsStatus": "UNKNOWN",
         "publicationDecision": "HOLD", "publishable": False,
         "canonicalWrites": 0, "learnerEvidenceWrites": 0}, "AUTHORITY_PROMOTION")

def audit(root):
    root = root.resolve(strict=True)
    need(git(root, "rev-parse", "--is-inside-work-tree").strip() == b"true", "NOT_REPO")
    need(git(root, "rev-parse", "HEAD").decode().strip() == HEAD176, "WRONG_INSPECTION_HEAD")
    need(not git(root, "status", "--porcelain", "--untracked-files=no").strip(), "TRACKED_FILES_DIRTY")
    for head in (BASE, HEAD170, HEAD176):
        need(git(root, "rev-parse", head + "^{commit}").decode().strip() == head,
             "PINNED_COMMIT_UNAVAILABLE")
    need(git(root, "merge-base", HEAD170, HEAD176).decode().strip() == BASE,
         "MERGE_BASE_DRIFT")
    left, right = changes(root, BASE, HEAD170), changes(root, BASE, HEAD176)
    groups = classify(left, right)
    need(len(left) == 16 and len(right) == 129 and set(groups["both"]) == COMMON and
         set(groups["only170"]) == ONLY170 and len(groups["only176"]) == 126,
         "CHANGED_PATH_INVENTORY_DRIFT")
    overlap = {}
    for path in groups["both"]:
        a, b = show(root, HEAD170, path), show(root, HEAD176, path)
        need(a == b, "OVERLAP_BLOB_MISMATCH:" + path)
        overlap[path] = blob(a)
    ia, ib = show(root, HEAD170, INDEX), show(root, HEAD176, INDEX)
    need(ia == ib, "INDEX_BYTES_DRIFT")
    ca, cb = show(root, HEAD170, CATALOG), show(root, HEAD176, CATALOG)
    need(ca == cb and sha(ca) == CATALOG_SHA, "CATALOG_BYTES_DRIFT")
    source_pins = pinned_index(ia)
    for path, pin in source_pins.items():
        a, b = show(root, HEAD170, path), show(root, HEAD176, path)
        need(blob(a) == pin and blob(b) == pin and a == b, "SOURCE_PIN_DRIFT:" + path)
    validate_v3(show(root, HEAD170, V3), show(root, HEAD170, V2),
                show(root, HEAD170, V3_VERIFIER), show(root, HEAD170, ".gitattributes"))
    return {
        "status": "PASS_SCOPED_DIVERGENCE_INVENTORY_HOLD_INTEGRATION",
        "mergeBase": BASE, "head170": HEAD170, "head176": HEAD176,
        "changes": {"head170": len(left), "head176": len(right),
                    "sharedIdentical": len(overlap), "only170": 13, "only176": 126},
        "overlapGitBlobSha": overlap, "only170Paths": groups["only170"],
        "only176Paths": groups["only176"], "indexSha256": sha(ia),
        "catalogSha256": sha(ca), "originalIndexedBlobsCompared": 68,
        "v3": "DECLARATION_AND_BINDINGS_ONLY_NOT_FULL_REVALIDATION",
        "historical1179": "SEPARATE_PR170_BASELINE_RESULT_NOT_RECHECKED_HERE",
        "integrationDecision": "HOLD_PENDING_NEW_SUCCESSOR_CONTRACT_AND_MERGED_HEAD_TESTS",
        "authority": {"canonical": "HOLD", "rights": "UNKNOWN", "publication": "HOLD",
                      "canonicalWrites": 0, "learnerEvidenceWrites": 0},
        "limitations": ["NO_MERGE", "NOT_COMBINED_HEAD_VALIDATION",
                        "NO_V2_V3_FULL_EXECUTION", "REMOTE_CI_HOLD_ACTIONS_LIMIT"]
    }

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--repo", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    root = args.repo.resolve(strict=True)
    out = args.out.resolve()
    need(not out.exists() and not out.is_relative_to(root), "OUTPUT_MUST_BE_NEW_AND_OUTSIDE_REPO")
    try:
        result = audit(root)
        code = 0
    except (ValueError, OSError, UnicodeError, KeyError, TypeError) as exc:
        result = {"status": "HOLD", "error": type(exc).__name__ + ": " + str(exc),
                  "authority": {"canonical": "HOLD", "rights": "UNKNOWN", "publication": "HOLD"}}
        code = 2
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "output": str(out),
                      "error": result.get("error")}, ensure_ascii=False))
    return code

if __name__ == "__main__":
    raise SystemExit(main())
