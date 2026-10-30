#!/usr/bin/env python3
"""Fail-closed Git-object provenance for V5-S2 review-path generator carry.

This audits copied source bytes and historical artifact immutability; it does
NOT confer rights, canonical approval, publication or broad integration PASS.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

PARENT = "a652e41e69e1c8f7caf0578681e7b886cd823c63"
SOURCE = "2fdc4d28f11ca619463915d46009602494eff53a"
MANIFEST = "ontology/integration-audit-v1/v5-s2-review-serialization.json"
S1 = "ontology/integration-audit-v1/v5-s1-input-stability.json"
SELECT = "ontology/integration-audit-v1/successor-v5-selection-hold.json"
ROOT_DOC = "ontology/integration-audit-v1/V5_S2_REVIEW_SERIALIZATION_CANDIDATE.ko.md"
SCRIPT = "scripts/verify_v5_s2_review_serialization.py"
TEST1 = "tests/test_v5_s2_review_consistency.py"
TEST2 = "tests/test_v5_s2_source_contract.py"
COPIES = {
    "scripts/content_integrity.py": (
        "87448a89ddd3fd8516a4629d3c531e59f8599647",
        "ae46236df255e9a3c0b5ebf6723b961149be19b8"),
    "scripts/editorial_review_handoff.py": (
        "11b363e3dfe4f236ff77cce621ccb3e076ec0cd0",
        "4a161e2e81c29e03f1d52f6abde6227493358e77"),
    "scripts/security_annotation_review.py": (
        "be0427d785450348537d7fc1b08fd07ceee9f8a3",
        "f6f9e9524496264f4eca41f71f10d9e1ff09e9fb")
}
CHANGED = set(COPIES) | {MANIFEST, ROOT_DOC, SCRIPT, TEST1, TEST2}
S1_BLOB = "3a030b7280c6384435664f4eb4c62dc6649f4d62"
SELECT_BLOB = "4fd72d34e7f91a8fd8030af2bf2c6c6eb566e1d8"
AUTHORITY = {"canonical": "HOLD", "rights": "UNKNOWN", "publication": "HOLD",
             "publishable": False, "canonicalWrites": 0, "learnerEvidenceWrites": 0}
EVIDENCE = {
    "ps19": "BASELINE_OBJECTIVE_AND_SECURITY_FAIL_INPUT_MUTATION_DETECTION_PASS",
    "ps20": "OBJECTIVE_SEPARATOR_ONLY_SECURITY_JSON_SEPARATOR_SAMPLES_SECURITY_MARKDOWN_UNEXPLAINED",
    "candidateWindows": "NOT_RUN",
    "v5S2SourceAudit": "NOT_RUN",
    "githubActions": "HOLD_QUOTA",
    "publicationApproval": "HOLD"
}

def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)

def git_blob(raw: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()

def strict_json(raw: bytes) -> dict:
    def pairs(rows):
        value = {}
        for key, item in rows:
            require(key not in value, "DUPLICATE_JSON_KEY")
            value[key] = item
        return value
    result = json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
                        parse_constant=lambda x: (_ for _ in ()).throw(ValueError("INVALID_JSON_CONSTANT")))
    require(isinstance(result, dict), "JSON_ROOT_NOT_OBJECT")
    return result

def expected_source_rows() -> list[dict]:
    return [{"path": p, "parentBlob": a, "sourceBlob": b}
            for p, (a, b) in sorted(COPIES.items())]

def check_manifest(m: dict) -> None:
    require(set(m) == {"format","version","stage","parentHead180","sourceHead170",
                       "carried","unchanged","expectedChangedPaths","evidence","authority"},
            "UNEXPECTED_MANIFEST_FIELDS")
    require(m["format"] == "securitylearning.v5-s2-review-serialization-source-contract"
            and m["version"] == "5.2"
            and m["stage"] == "ISOLATED_REVIEW_GENERATOR_CANDIDATE_NOT_APPROVED"
            and m["parentHead180"] == PARENT
            and m["sourceHead170"] == SOURCE, "MANIFEST_IDENTITY_ESCALATION")
    require(isinstance(m["carried"], list) and
            sorted(m["carried"], key=lambda row: row.get("path", "")) == expected_source_rows(),
            "SOURCE_CARRY_SCOPE_OR_BLOB_DRIFT")
    require(m["unchanged"] == {
        "v5S1Manifest": S1, "v5S1ManifestBlob": S1_BLOB,
        "v5SelectionManifest": SELECT, "v5SelectionManifestBlob": SELECT_BLOB,
        "sourceInputsModified": False, "reviewArtifactsModified": False,
        "v2v3ContractsCarried": False}, "PRESERVED_CONTRACT_ESCALATION")
    require(m["expectedChangedPaths"] == sorted(CHANGED), "CHANGED_FILE_SCOPE_DRIFT")
    require(m["evidence"] == EVIDENCE, "FALSE_TEST_EVIDENCE_CLAIM")
    require(m["authority"] == AUTHORITY, "AUTHORITY_ESCALATION")

def git(root: Path, *args: str, check=True) -> subprocess.CompletedProcess:
    proc = subprocess.run(["git", "-C", str(root), *args],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if check:
        require(proc.returncode == 0, "GIT_ERROR:" + " ".join(args[:2]) + ":" +
                proc.stderr.decode("utf-8", errors="replace")[-240:])
    return proc

def git_show(root: Path, rev: str, path: str) -> bytes:
    return git(root, "show", rev + ":" + path).stdout

def verify(repo: Path) -> dict:
    repo = repo.resolve(strict=True)
    require(git(repo, "rev-parse", "--is-inside-work-tree").stdout.strip() == b"true",
            "NOT_GIT_REPOSITORY")
    head = git(repo, "rev-parse", "HEAD").stdout.decode().strip()
    require(git(repo, "merge-base", "--is-ancestor", PARENT, head, check=False).returncode == 0,
            "PARENT_NOT_ANCESTOR")
    require(git(repo, "status", "--porcelain", "--untracked-files=no").stdout == b"",
            "TRACKED_WORKTREE_DIRTY")
    for rev in (PARENT, SOURCE):
        require(git(repo, "rev-parse", rev + "^{commit}").stdout.decode().strip() == rev,
                "MISSING_PINNED_REF")
    changed = {name.decode("utf-8") for name in
               git(repo, "diff", "--name-only", "-z", PARENT, head).stdout.split(b"\0")
               if name}
    require(changed == CHANGED, "SCOPE_CHANGED:" + repr(sorted(changed)))
    raw_manifest = (repo / MANIFEST).read_bytes()
    require(raw_manifest == git_show(repo, head, MANIFEST), "MANIFEST_WORKTREE_DRIFT")
    check_manifest(strict_json(raw_manifest))
    for path, (parent_blob, source_blob) in COPIES.items():
        a, b, c = (git_show(repo, rev, path) for rev in (PARENT, SOURCE, head))
        require(git_blob(a) == parent_blob, "PARENT_BLOB_DRIFT:" + path)
        require(git_blob(b) == source_blob and c == b, "SOURCE_BLOB_DRIFT:" + path)
        require((repo / path).read_bytes() == b, "CANDIDATE_WORKTREE_BYTES_DRIFT:" + path)
    for path, old_blob in ((S1, S1_BLOB), (SELECT, SELECT_BLOB)):
        data = git_show(repo, head, path)
        require(data == git_show(repo, PARENT, path) and git_blob(data) == old_blob,
                "PREVIOUS_CONTRACT_MODIFIED:" + path)
    require(git(repo, "diff", "--name-only", PARENT, head, "--", "content").stdout.strip() == b"",
            "ORIGINAL_CONTENT_OR_REVIEW_ARTIFACT_MODIFIED")
    # The four original V2/V3 files remain reference-only, never transplanted.
    old_select = strict_json(git_show(repo, PARENT, SELECT))
    require(len(old_select["referenceOnly"]) == 4, "REFERENCE_ONLY_COUNT_DRIFT")
    for row in old_select["referenceOnly"]:
        require(git(repo, "cat-file", "-e", head + ":" + row["path"], check=False).returncode != 0,
                "V2_V3_REFERENCE_CONTRACT_CARRIED")
    return {"status": "PASS_SCOPED_V5_S2_SOURCE_PROVENANCE_REVIEW_GATES_UNVERIFIED",
            "head": head, "parent": PARENT, "source": SOURCE,
            "carriedSourceFiles": 3, "reviewArtifactsModified": False,
            "reviewGatePassClaim": "NOT_ESTABLISHED_BY_PROVENANCE",
            "remoteCI": "HOLD_QUOTA", "authority": AUTHORITY}

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve(strict=True)
    out = args.out.resolve()
    require(not out.exists() and not out.is_relative_to(repo), "OUTPUT_MUST_BE_NEW_AND_EXTERNAL")
    try:
        result, code = verify(repo), 0
    except (ValueError, OSError, UnicodeError, KeyError, TypeError) as exc:
        result = {"status": "HOLD", "error": type(exc).__name__ + ":" + str(exc),
                  "authority": AUTHORITY}
        code = 2
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "out": str(out),
                      "error": result.get("error")}, ensure_ascii=False))
    return code

if __name__ == "__main__":
    raise SystemExit(main())
