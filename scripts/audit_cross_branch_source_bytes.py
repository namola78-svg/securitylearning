#!/usr/bin/env python3
"""Read-only #167/#170 source-byte comparison. Never merges or repins sources.

Offline: requires both commit objects already present in the selected local Git repo.
This is a cross-branch source-byte preflight, NOT V2/V3 or full integration approval.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

REF167 = "9d6fae44cf562200e296a7a44f7da352cdee01b4"
REF170 = "2fdc4d28f11ca619463915d46009602494eff53a"
CATALOG_SHA = "f3176948554a07dd5323f19a6444e3532541aa953d5a9842aaf2d4c9d0e8f6a9"
POLICY_167 = "content/** -text"
POLICY_170 = "* -text"
PATH_INDEX = "content/CANDIDATE_MODULE_INDEX.json"
PATH_CATALOG = "content/validation/ontology-catalog.json"
PATH_V3 = "ontology/successor-source-contract-v3/manifest.json"
PINS_COUNT = 1179
MODULES = 17
FILES = 68


def require(ok: bool, reason: str) -> None:
    if not ok:
        raise ValueError(reason)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def git_blob(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def git(repo: Path, *args: str) -> bytes:
    proc = subprocess.run(["git", "-C", str(repo), *args], stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, check=False)
    if proc.returncode != 0:
        raise ValueError("GIT_OBJECT_UNAVAILABLE:" + args[0] + ":" +
                         proc.stderr.decode("utf-8", errors="replace")[-300:])
    return proc.stdout


def valid_path(value: object) -> str:
    require(isinstance(value, str) and bool(value), "EMPTY_PATH")
    require(not value.startswith(("/", "\\")) and "\\" not in value and
            ":" not in value and "\x00" not in value, "UNSAFE_PATH")
    require(all(x not in ("", ".", "..") for x in value.split("/")), "NONCANONICAL_PATH")
    return value


def strict_json(raw: bytes) -> object:
    def pairs(entries):
        result = {}
        for key, value in entries:
            require(key not in result, "DUPLICATE_JSON_KEY")
            result[key] = value
        return result
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError("NONFINITE_JSON")))


def fetch(repo: Path, commit: str, path: str) -> bytes:
    valid_path(path)
    return git(repo, "show", commit + ":" + path)


def index_pins(raw: bytes) -> dict[str, str]:
    data = strict_json(raw)
    require(isinstance(data, dict) and isinstance(data.get("modules"), list), "INDEX_INVALID")
    require(len(data["modules"]) == MODULES, "MODULE_COUNT_DRIFT")
    pins = {}
    for module in data["modules"]:
        require(isinstance(module, dict) and isinstance(module.get("files"), dict), "INDEX_MODULE_INVALID")
        require(set(module["files"]) == {"lesson", "practice", "answers", "metadata"}, "INDEX_ROLES_DRIFT")
        for item in module["files"].values():
            require(isinstance(item, dict), "INDEX_FILE_INVALID")
            rel = "content/" + valid_path(item.get("path"))
            blob = item.get("blobSha")
            require(re.fullmatch(r"[0-9a-f]{40}", blob or "") is not None, "PIN_INVALID")
            require(rel not in pins, "DUPLICATE_INDEX_PATH")
            pins[rel] = blob
    require(len(pins) == FILES, "INDEX_FILE_COUNT_DRIFT")
    return pins


def check_policy(raw: bytes, expected: str) -> None:
    lines = raw.decode("utf-8").splitlines()
    rules = [x.strip() for x in lines if x.strip() and not x.lstrip().startswith("#")]
    require(rules == [expected], "GITATTRIBUTES_POLICY_DRIFT")


def audit(repo: Path, ref167: str, ref170: str, *, expected_catalog_sha: str = CATALOG_SHA) -> dict:
    repo = repo.resolve(strict=True)
    require(git(repo, "rev-parse", "--is-inside-work-tree").strip() == b"true", "NOT_REPOSITORY")
    for ref in (ref167, ref170):
        require(re.fullmatch(r"[0-9a-f]{40}", ref) is not None, "BAD_REF")
        require(git(repo, "rev-parse", ref + "^{commit}").decode().strip() == ref,
                "REF_RESOLUTION_MISMATCH")
    p167, p170 = fetch(repo, ref167, ".gitattributes"), fetch(repo, ref170, ".gitattributes")
    check_policy(p167, POLICY_167)
    check_policy(p170, POLICY_170)
    index167, index170 = (fetch(repo, sha, PATH_INDEX) for sha in (ref167, ref170))
    pins167, pins170 = index_pins(index167), index_pins(index170)
    require(index167 == index170, "INDEX_RAW_BYTES_DIVERGED")
    require(pins167 == pins170, "INDEX_PINS_DIVERGED")
    catalog167, catalog170 = (fetch(repo, sha, PATH_CATALOG) for sha in (ref167, ref170))
    require(catalog167 == catalog170, "CATALOG_RAW_BYTES_DIVERGED")
    require(sha256(catalog167) == expected_catalog_sha, "CATALOG_SHA256_DRIFT")
    for path, pinned in pins167.items():
        blob167, blob170 = fetch(repo, ref167, path), fetch(repo, ref170, path)
        require(git_blob(blob167) == pinned, "PR167_SOURCE_PIN_DRIFT:" + path)
        require(git_blob(blob170) == pinned, "PR170_SOURCE_PIN_DRIFT:" + path)
        require(blob167 == blob170, "SOURCE_BYTES_DIVERGED:" + path)
    v3 = strict_json(fetch(repo, ref170, PATH_V3))
    require(isinstance(v3, dict) and v3.get("version") == 3, "V3_MANIFEST_MISSING")
    history = v3.get("historicalPins") or {}
    require(history.get("count") == PINS_COUNT and history.get("modifiedHistoricalPinEntries") == 0
            and history.get("supersedesV2") is False, "HISTORICAL_PIN_CONTRACT_DRIFT")
    require(v3.get("newFileHashes", {}).get(".gitattributes", {}).get("gitBlobSha") == git_blob(p170),
            "V3_ATTRIBUTE_MANIFEST_DRIFT")
    authority = v3.get("authority") or {}
    require(authority.get("rightsStatus") == "UNKNOWN" and
            authority.get("publicationDecision") == "HOLD" and
            authority.get("semanticApproval") == "HOLD" and
            authority.get("officialMappingApproval") == "HOLD" and
            authority.get("publishable") is False and
            authority.get("canonicalWrites") == 0 and
            authority.get("learnerEvidenceWrites") == 0,
            "AUTHORITY_GATE_ESCALATION")
    return {"status": "PASS_SCOPED_CROSS_BRANCH_SOURCE_BYTES",
            "pr167Head": ref167, "pr170Head": ref170,
            "indexModules": MODULES, "indexedFiles": FILES,
            "indexSha256": sha256(index167), "catalogSha256": sha256(catalog167),
            "attributeBlob167": git_blob(p167), "attributeBlob170": git_blob(p170),
            "policy167": POLICY_167, "policy170": POLICY_170,
            "historicalPinCountDeclaredByV3": PINS_COUNT,
            "limitations": ["NOT_A_V2_V3_FULL_PROVENANCE_VALIDATION",
                            "NOT_A_MERGE_OR_CROSS_HEAD_TEST_PASS",
                            "NOT_A_RIGHTS_OR_PUBLICATION_APPROVAL"],
            "authority": {"canonical": "HOLD", "rights": "UNKNOWN", "publication": "HOLD",
                          "canonicalWrites": 0, "learnerEvidenceWrites": 0}}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path, help="New JSON result path outside the selected repository")
    a = p.parse_args()
    repo = a.repo.resolve(strict=True)
    out = a.out.resolve()
    require(not out.is_relative_to(repo), "OUTPUT_INSIDE_REPOSITORY")
    require(not out.exists(), "OUTPUT_ALREADY_EXISTS")
    try:
        result = audit(repo, REF167, REF170)
        code = 0
    except (ValueError, OSError, UnicodeError, KeyError, TypeError) as exc:
        result = {"status": "HOLD", "error": type(exc).__name__ + ": " + str(exc),
                  "authority": {"canonical": "HOLD", "rights": "UNKNOWN", "publication": "HOLD"}}
        code = 2
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "error": result.get("error"), "out": str(out)}, ensure_ascii=False))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
