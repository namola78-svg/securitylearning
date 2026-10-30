#!/usr/bin/env python3
"""Verify review-only V5 source selection without copying or approving any source."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

PR170 = "2fdc4d28f11ca619463915d46009602494eff53a"
PR176 = "5cd71c5de4ff688a8aa85c7f3a8b72f2c322fded"
PR178 = "db1b7cc2a78e642a15d380853e3c8d871dd1758c"
BASE = "7d5f522302b7dd0f3a9e172cd0cc76d70c11f373"
MANIFEST = "ontology/integration-audit-v1/successor-v5-selection-hold.json"
SCRIPT = "scripts/verify_v5_selection_preflight.py"
TEST = "tests/test_v5_selection_preflight.py"
DOC = "ontology/integration-audit-v1/V5_SELECTION_PREFLIGHT.ko.md"
CHANGED = {MANIFEST, SCRIPT, TEST, DOC}
REVIEW_PATHS = (
    "scripts/content_integrity.py",
    "scripts/editorial_input_stability.py",
    "scripts/editorial_review_handoff.py",
    "scripts/process_basics_review.py",
    "scripts/scheduling_basics_review.py",
    "scripts/security_annotation_review.py",
    "scripts/seven_package_companion_integration.py",
    "scripts/six_package_sql_integration.py",
    "tests/test_editorial_review_handoff.py",
)
REFERENCE_PATHS = (
    "ontology/successor-source-contract-v2/manifest.json",
    "ontology/successor-source-contract-v3/manifest.json",
    "scripts/successor_source_contract_v2.py",
    "scripts/verify_portability_successor_v3.py",
)
SHARED_PATHS = (
    ".gitattributes",
    "scripts/scheduling_navigation_integration.py",
    "tests/test_scheduling_navigation_integration.py",
)
AUTHORITY = {"canonicalApproval": "HOLD", "semanticApproval": "HOLD",
             "officialMappingApproval": "HOLD", "rightsStatus": "UNKNOWN",
             "publicationDecision": "HOLD", "publishable": False,
             "canonicalWrites": 0, "learnerEvidenceWrites": 0}
SHA40 = re.compile(r"[0-9a-f]{40}\Z")

def need(condition, reason):
    if not condition:
        raise ValueError(reason)

def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\x00" + raw).hexdigest()

def path_ok(p):
    need(isinstance(p, str) and p and not p.startswith(("/", "\\")) and
         "\\" not in p and ":" not in p and "\x00" not in p and
         all(x not in ("", ".", "..") for x in p.split("/")), "UNSAFE_PATH")
    return p

def strict_json(raw):
    def pairs(rows):
        out = {}
        for key, val in rows:
            need(key not in out, "DUPLICATE_JSON_KEY")
            out[key] = val
        return out
    result = json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
                        parse_constant=lambda _: (_ for _ in ()).throw(ValueError("NONFINITE_JSON")))
    need(isinstance(result, dict), "MANIFEST_NOT_OBJECT")
    return result

def git(repo, *args, required=True):
    proc = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    if required:
        need(proc.returncode == 0, "GIT_FAILED:" + " ".join(args[:2]) + ":" +
             proc.stderr.decode("utf-8", errors="replace")[-250:])
    return proc

def show(repo, ref, path):
    path_ok(path)
    return git(repo, "show", ref + ":" + path).stdout

def row_gate(rows, allowed, decision, with_target):
    need(isinstance(rows, list) and len(rows) == len(allowed), "V5_ROW_COUNT_DRIFT")
    seen = set()
    for row in rows:
        need(isinstance(row, dict), "V5_ROW_NOT_OBJECT")
        p = path_ok(row.get("path"))
        need(p in allowed and p not in seen, "V5_ROW_SCOPE_OR_DUPLICATE")
        seen.add(p)
        need(row.get("decision") == decision, "V5_DECISION_ESCALATION")
        if with_target is None:
            need(set(row) == {"path", "blobSha", "decision"} and
                 isinstance(row.get("blobSha"), str) and SHA40.fullmatch(row["blobSha"]),
                 "V5_SHARED_ROW_INVALID")
        else:
            required = {"path", "sourceBlobSha", "decision", "carried"}
            if with_target:
                required.add("targetBlobSha")
            need(set(row) == required and row.get("carried") is False, "V5_CARRY_OR_FIELDS_INVALID")
            for key in ("sourceBlobSha", "targetBlobSha") if with_target else ("sourceBlobSha",):
                need(isinstance(row.get(key), str) and SHA40.fullmatch(row[key]), "V5_BLOB_PIN_INVALID")
    need(seen == set(allowed), "V5_MISSING_PATH")

def gate_manifest(manifest):
    need(manifest.get("format") == "securitylearning.successor-v5-selection-preflight" and
         manifest.get("version") == 5 and
         manifest.get("stage") == "PROPOSED_SELECTION_ONLY_NOT_MERGED" and
         manifest.get("mergeBase") == BASE and
         manifest.get("sourceHead170") == PR170 and
         manifest.get("targetHead176") == PR176 and
         manifest.get("auditorHead178") == PR178 and
         manifest.get("policy") == "NO_DIRECT_COPY_NO_APPROVAL", "V5_SCOPE_DRIFT")
    need(manifest.get("counts") == {"sourceExclusivePaths":13,"reviewCandidates":9,
                                  "referenceOnly":4,"sharedIdentical":3}, "V5_COUNTS_DRIFT")
    row_gate(manifest.get("reviewCandidates"), REVIEW_PATHS, "REVIEW_HOLD", True)
    row_gate(manifest.get("referenceOnly"), REFERENCE_PATHS, "REFERENCE_ONLY_DO_NOT_COPY", False)
    row_gate(manifest.get("sharedIdentical"), SHARED_PATHS, "ALREADY_IDENTICAL", None)
    need(manifest.get("historicalPins") == {
        "declaredCount":1179,"originalBaselineVerification":"SEPARATE_PS14_ONLY",
        "verifiedOnIntegratedHead":False,"modifiedHistoricalPins":0}, "HISTORY_CLAIM_ESCALATION")
    need(manifest.get("evidence") == {
        "ps16":"PASS_SCOPED_INVENTORY_ONLY_HOLD_INTEGRATION",
        "source":"USER_PROVIDED_WINDOWS_OUTPUT","actualCombinedHeadValidation":"NOT_RUN",
        "remoteCI":"HOLD_USAGE_LIMIT"}, "EVIDENCE_CLAIM_ESCALATION")
    need(manifest.get("authority") == AUTHORITY, "AUTHORITY_ESCALATION")
    need(set(manifest) == {"format","version","stage","mergeBase","sourceHead170",
                          "targetHead176","auditorHead178","policy","counts",
                          "reviewCandidates","referenceOnly","sharedIdentical",
                          "historicalPins","evidence","authority"}, "V5_UNEXPECTED_FIELDS")

def verify(repo):
    repo = repo.resolve(strict=True)
    need(git(repo,"rev-parse","--is-inside-work-tree").stdout.strip() == b"true", "NOT_REPO")
    head = git(repo,"rev-parse","HEAD").stdout.decode().strip()
    need(git(repo,"merge-base","--is-ancestor",PR178,head,required=False).returncode == 0,
         "AUDITOR_NOT_ANCESTOR")
    need(not git(repo,"status","--porcelain","--untracked-files=no").stdout.strip(), "DIRTY_TRACKED")
    for ref in (BASE,PR170,PR176,PR178):
        need(git(repo,"rev-parse",ref+"^{commit}").stdout.decode().strip() == ref,
             "SOURCE_COMMIT_DRIFT")
    need(git(repo,"merge-base",PR170,PR176).stdout.decode().strip() == BASE, "MERGE_BASE_DRIFT")
    diff = {p.decode("utf-8") for p in
            git(repo,"diff","--name-only","-z",PR178,head,"--").stdout.split(b"\x00") if p}
    need(diff == CHANGED, "UNEXPECTED_V5_CHANGED_PATHS")
    raw = (repo/MANIFEST).read_bytes()
    need(raw == show(repo,head,MANIFEST), "WORKTREE_MANIFEST_DRIFT")
    manifest = strict_json(raw)
    gate_manifest(manifest)
    for row in manifest["reviewCandidates"]:
        p = row["path"]
        s,t = show(repo,PR170,p),show(repo,PR176,p)
        need(blob(s) == row["sourceBlobSha"] and blob(t) == row["targetBlobSha"],
             "REVIEW_SOURCE_BLOB_DRIFT:"+p)
        need(s != t and show(repo,head,p) == t, "REVIEW_NOT_UNCARRIED:"+p)
    for row in manifest["referenceOnly"]:
        p = row["path"]
        need(blob(show(repo,PR170,p)) == row["sourceBlobSha"], "REFERENCE_BLOB_DRIFT:"+p)
        need(git(repo,"cat-file","-e",PR176+":"+p,required=False).returncode != 0 and
             git(repo,"cat-file","-e",head+":"+p,required=False).returncode != 0,
             "CONTRACT_ASSET_CARRIED:"+p)
    for row in manifest["sharedIdentical"]:
        p = row["path"]
        s = show(repo,PR170,p)
        need(blob(s) == row["blobSha"] and s == show(repo,PR176,p) == show(repo,head,p),
             "SHARED_SOURCE_DRIFT:"+p)
    return {"status":"PASS_SCOPED_V5_SELECTION_ONLY_INTEGRATION_HOLD",
            "head":head,"sourceHead":PR170,"targetHead":PR176,
            "reviewCandidates":9,"referenceOnly":4,"sharedIdentical":3,
            "sourceFilesCarried":0,"historicalBaselineRechecked":False,
            "remoteCI":"HOLD_USAGE_LIMIT", "authority":AUTHORITY}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo",required=True,type=Path)
    parser.add_argument("--out",required=True,type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve(strict=True)
    out = args.out.resolve()
    need(not out.exists() and not out.is_relative_to(repo), "OUTPUT_PATH_UNSAFE")
    try:
        result = verify(repo)
        code = 0
    except (ValueError, OSError, UnicodeError, KeyError, TypeError) as exc:
        result = {"status":"HOLD", "error":type(exc).__name__+":"+str(exc), "authority":AUTHORITY}
        code = 2
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"status":result["status"],"out":str(out),
                      "error":result.get("error")},ensure_ascii=False))
    return code

if __name__ == "__main__":
    raise SystemExit(main())
