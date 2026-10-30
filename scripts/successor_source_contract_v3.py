#!/usr/bin/env python3
"""Fail-closed historical-vs-successor source verification; no publication approval.

Historical pinned bytes are verified using immutable Git blob objects. Current
candidate bytes are independently pinned by Git blob ID. The old integration
validators are NOT bypassed or falsely reported as passing.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path, PurePosixPath

SOURCE_HEAD = "fb50b59d882680cf81c3bb22d573ab106a94625d"
CONTRACT = "ontology/successor-source-contract-v3/manifest.json"
SCRIPT = "scripts/successor_source_contract_v3.py"
TEST = "tests/test_successor_source_contract_v3.py"

# Git blob identities and SHA-256s were read from the three unchanged manifests.
HISTORY = (
    ("content/integrations/six-package-sql-20261026/inputs.json", 1080,
     "7b24dacdb409995b31b84c4c3c38f9e72c820778dcfd28604244d19e5abcf097",
     "abf1106736831e1c3986515cc987959cdd60d65b"),
    ("content/integrations/seven-package-companions-20261026/inputs.json", 1179,
     "ef77c0e127960c7988dd1f2ada5ba9690f68415683b9bc42f60b0e5aadb75e26",
     "ff9a60c7c0d6c90114116f33320d3a40e1adbd55"),
    ("content/integrations/scheduling-navigation-20261027/inputs.json", 1230,
     "f3c26a706fd68a8f50346d4ff2e5d7df35cbafcff89d31bddca1011f332bfa13",
     "0da401bf6720f73c4b41af0894c1434b2eca17ca"),
)

# Only these ten pre-existing source paths differ from their historical pins
# at the frozen PR #183 SOURCE_HEAD. Do not infer approval from this mapping.
CANDIDATE_BLOBS = {
    "scripts/editorial_review_handoff.py": "51c5e5902a481001c4feb1fa21b345e67ce8facd",
    "scripts/security_annotation_review.py": "d5709f5088c87077faecad16d266c08079c7124f",
    "scripts/process_basics_review.py": "6391dc3d4dc15698b0b3695fcca368ccccc981eb",
    "scripts/scheduling_basics_review.py": "367f4f88c42879bee75786e95b9dae4a6ac4bd5f",
    "tests/test_editorial_definition_integrity.py": "5dd81bc6ef1ee5a04283e6606920155e4dc6176f",
    "tests/test_editorial_input_stability.py": "915981dfee63336e84c7402b71a355c1ad3cce15",
    "tests/test_editorial_review_handoff.py": "c5ff094b26e993879db6a385728bf8083d891536",
    "tests/test_security_annotation_review.py": "23a0ee479e3242c620f853ec7270eeb61f491fe6",
    "web/eslint.config.mjs": "32d688313cd8c4df25c804f3bb0d2dee5c671121",
    "web/package-lock.json": "eef3d1ff2242d687d07c6c2f6f11c1a25d859d7d",
}


def require(ok: bool, reason: str) -> None:
    if not ok:
        raise ValueError(reason)


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def blob_sha(raw: bytes) -> str:
    prefix = b"blob " + str(len(raw)).encode("ascii") + b"\0"
    return hashlib.sha1(prefix + raw).hexdigest()


def safe_path(value: str) -> str:
    require(isinstance(value, str) and bool(value) and
            not any(c in value for c in ("\\", "\0", ":")) and
            not value.startswith("/"), "INVALID_SOURCE_PATH")
    parts = value.split("/")
    require(all(part not in ("", ".", "..") for part in parts) and
            PurePosixPath(value).as_posix() == value, "NONCANONICAL_SOURCE_PATH")
    return value


def strict_json(raw: bytes):
    def reject_pairs(pairs):
        d = {}
        for key, val in pairs:
            require(key not in d, "DUPLICATE_JSON_KEY")
            d[key] = val
        return d

    def reject_constant(value):
        raise ValueError("NONFINITE_JSON_VALUE:" + value)

    return json.loads(raw.decode("utf-8"), object_pairs_hook=reject_pairs,
                      parse_constant=reject_constant)


def git(root: Path, *args: str) -> bytes:
    p = subprocess.run(["git", "-C", str(root), *args], stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, check=False)
    require(p.returncode == 0, "GIT_READ_FAILED:" + " ".join(args[:2]) + ":" +
            p.stderr.decode("utf-8", errors="replace")[:180])
    return p.stdout


def read_source(root: Path, name: str) -> bytes:
    safe_path(name)
    current = root
    for part in name.split("/"):
        current = current / part
        require(not current.is_symlink(), "SOURCE_SYMLINK_FORBIDDEN:" + name)
    target = current.resolve(strict=True)
    require(target.is_relative_to(root) and target.is_file(), "SOURCE_NOT_REGULAR:" + name)
    return target.read_bytes()


def verify_pinned(raw: bytes, pin: dict, name: str) -> None:
    require(sha256(raw) == pin["sha256"] and blob_sha(raw) == pin["gitBlobSha"],
            "HISTORICAL_PIN_MISMATCH:" + name)


def contract_document() -> dict:
    return {
        "format": "securitylearning.immutable-history-separated-successor-v3",
        "version": 3,
        "sourceHead": SOURCE_HEAD,
        "historicalManifests": [
            {"path": path, "pinCount": count, "sha256": digest, "gitBlobSha": blob}
            for path, count, digest, blob in HISTORY
        ],
        "candidateChanges": [
            {"path": name, "candidateGitBlobSha": candidate}
            for name, candidate in sorted(CANDIDATE_BLOBS.items())
        ],
        "historyVerification": "GIT_CAT_FILE_BLOB_PLUS_SHA256_NO_REWRITE",
        "unchangedVerification": "WORKTREE_BYTES_MATCH_EACH_HISTORICAL_PIN",
        "candidateVerification": "WORKTREE_BYTES_MATCH_EXPLICIT_SUCCESSOR_GIT_BLOB",
        "supersedesHistoricalPins": False,
        "legacyIntegrationGatesBypassed": False,
        "legacyIntegrationGatesClaimedPass": False,
        "execution": {
            "remoteCI": "NOT_ASSESSED",
            "productTests": "NOT_RUN",
            "canonicalWrites": 0,
            "learnerEvidenceWrites": 0,
        },
        "authority": {
            "canonicalApproval": "HOLD",
            "expertApproval": "HOLD",
            "officialMappingApproval": "HOLD",
            "rightsStatus": "UNKNOWN",
            "publicationDecision": "HOLD",
            "publishable": False,
        },
        "limitations": [
            "No independent digital signature or approval is produced.",
            "Git blob membership is checked against historical pins, not a fresh external acquisition.",
            "This verifier does not amend or waive existing integration validators.",
            "No semantic equivalence, learner result, source rights, or publication approval.",
        ],
    }


def check_contract(root: Path) -> None:
    actual = strict_json(read_source(root, CONTRACT))
    require(actual == contract_document(), "SUCCESSOR_CONTRACT_CONTENT_MISMATCH")


def tree_inventory(root: Path) -> dict:
    tree = {}
    for record in git(root, "ls-tree", "-r", "-z", "HEAD").split(b"\0"):
        if not record:
            continue
        meta, filename = record.split(b"\t", 1)
        mode, kind, blob = meta.split(b" ")
        name = filename.decode("utf-8")
        safe_path(name)
        require(name not in tree, "DUPLICATE_GIT_TREE_PATH")
        tree[name] = (mode.decode("ascii"), kind.decode("ascii"), blob.decode("ascii"))
    return tree


def verify_repository(root: Path) -> dict:
    root = root.resolve(strict=True)
    require(Path(git(root, "rev-parse", "--show-toplevel").decode("utf-8").strip()).resolve()
            == root, "INVALID_REPOSITORY_ROOT")
    require(not git(root, "status", "--porcelain", "--untracked-files=no").strip(),
            "TRACKED_WORKTREE_DIRTY")
    git(root, "merge-base", "--is-ancestor", SOURCE_HEAD, "HEAD")
    differences = {v.decode("utf-8") for v in
                   git(root, "diff", "--name-only", "--no-renames", "-z",
                       SOURCE_HEAD, "HEAD").split(b"\0") if v}
    require(differences == {CONTRACT, SCRIPT, TEST},
            "UNEXPECTED_SUCCESSOR_REPOSITORY_DELTA:" + repr(sorted(differences)))
    check_contract(root)
    tree = tree_inventory(root)

    inspected_current = {}
    inspected_historical = {}
    seen_candidate = set()
    result = []
    historical_identity = {}

    for manifest_path, count, manifest_digest, manifest_blob in HISTORY:
        manifest_raw = read_source(root, manifest_path)
        require(sha256(manifest_raw) == manifest_digest and
                blob_sha(manifest_raw) == manifest_blob and
                tree.get(manifest_path) == ("100644", "blob", manifest_blob),
                "HISTORICAL_MANIFEST_CHANGED:" + manifest_path)
        manifest = strict_json(manifest_raw)
        pins = manifest["files"]
        require(type(pins) is list and len(pins) == count,
                "HISTORICAL_PIN_COUNT_CHANGED:" + manifest_path)
        seen = set()
        modifications = []
        for pin in pins:
            name = safe_path(pin["path"])
            require(name not in seen, "DUPLICATE_HISTORICAL_PIN:" + name)
            seen.add(name)
            old = (pin["sha256"], pin["gitBlobSha"], pin["mode"])
            if name in historical_identity:
                require(historical_identity[name] == old,
                        "CONFLICTING_HISTORICAL_PIN_IDENTITY:" + name)
            historical_identity[name] = old
            require(tree.get(name) is not None and tree[name][:2] ==
                    (pin["mode"], "blob"), "SOURCE_MODE_OR_TYPE_CHANGED:" + name)
            if name not in inspected_current:
                raw = read_source(root, name)
                inspected_current[name] = (sha256(raw), blob_sha(raw))
            now_digest, now_blob = inspected_current[name]
            if name in CANDIDATE_BLOBS:
                require(now_blob == CANDIDATE_BLOBS[name] and
                        tree[name][2] == now_blob,
                        "SUCCESSOR_CANDIDATE_CHANGED:" + name)
                if name not in inspected_historical:
                    original = git(root, "cat-file", "blob", pin["gitBlobSha"])
                    verify_pinned(original, pin, name)
                    inspected_historical[name] = True
                require(now_blob != pin["gitBlobSha"], "UNEXPECTED_UNCHANGED_CANDIDATE:" + name)
                seen_candidate.add(name)
                modifications.append(name)
            else:
                require((now_digest, now_blob) == old[:2] and
                        tree[name][2] == now_blob, "HISTORICAL_UNCHANGED_SOURCE_DRIFT:" + name)
        result.append({"manifest": manifest_path, "historicalPinsVerified": len(seen),
                       "successorPathsVerified": sorted(modifications),
                       "successorPathCount": len(modifications)})
    require(seen_candidate == set(CANDIDATE_BLOBS),
            "UNBOUND_SUCCESSOR_SOURCE:" + repr(sorted(set(CANDIDATE_BLOBS) - seen_candidate)))
    require([r["successorPathCount"] for r in result] == [8, 9, 10],
            "CHANGED_SOURCE_CLASSIFICATION_MISMATCH")
    return {
        "status": "PASS_SCOPED_HISTORY_AND_SUCCESSOR_IDENTITY",
        "scope": "BYTE_IDENTITY_AND_SOURCE_LINEAGE_ONLY_NOT_LEGACY_GATE_PASS",
        "sourceHead": SOURCE_HEAD,
        "verifiedHead": git(root, "rev-parse", "HEAD").decode("ascii").strip(),
        "historicalManifests": result,
        "uniqueHistoricalPaths": len(historical_identity),
        "uniqueSuccessorPaths": len(seen_candidate),
        "verifiedSuccessorBlobIds": dict(sorted(CANDIDATE_BLOBS.items())),
        "legacyIntegrationGatesBypassed": False,
        "legacyIntegrationGatesClaimedPass": False,
        "supersedesHistoricalPins": False,
        "remoteCI": "NOT_ASSESSED",
        "productTests": "NOT_RUN",
        "canonicalApproval": "HOLD",
        "expertApproval": "HOLD",
        "officialMappingApproval": "HOLD",
        "rightsStatus": "UNKNOWN",
        "publicationDecision": "HOLD",
        "publishable": False,
        "canonicalWrites": 0,
        "learnerEvidenceWrites": 0,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, help="Write report outside the repository")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    try:
        if args.selftest:
            require(safe_path("content/example.json") == "content/example.json",
                    "SELFTEST_FAILED")
            try:
                verify_pinned(b"x", {"sha256": "0" * 64, "gitBlobSha": "0" * 40},
                              "tamper")
            except ValueError:
                pass
            else:
                raise AssertionError("TAMPER_NOT_REJECTED")
            result = {"status": "PASS_SCOPED_SELFTEST_ONLY"}
        else:
            result = verify_repository(args.root)
        if args.output:
            out = args.output.resolve()
            repo = args.root.resolve()
            require(not (out == repo or repo in out.parents), "OUTPUT_INSIDE_REPOSITORY")
            require(not out.exists(), "OUTPUT_ALREADY_EXISTS")
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8", newline="\n")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as exc:
        print(json.dumps({"status": "FAIL_CLOSED", "errorType": type(exc).__name__,
                          "error": str(exc), "publishable": False}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
