#!/usr/bin/env python3
"""Read-only V5-S1 gate. Source carry is a candidate, never publication authority."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

PR179 = "067d2767183327c0be248a319a5adb6dbe5bd658"
PR170 = "2fdc4d28f11ca619463915d46009602494eff53a"
SOURCE = "scripts/editorial_input_stability.py"
MANIFEST = "ontology/integration-audit-v1/v5-s1-input-stability.json"
SELECT = "ontology/integration-audit-v1/successor-v5-selection-hold.json"
DOC = "ontology/integration-audit-v1/V5_S1_INPUT_STABILITY_CANDIDATE.ko.md"
SCRIPT = "scripts/verify_v5_s1_input_stability.py"
TEST1 = "tests/test_input_stability_successor_s1.py"
TEST2 = "tests/test_v5_s1_manifest.py"
EXPECTED = {SOURCE, MANIFEST, DOC, SCRIPT, TEST1, TEST2}
PREVIOUS = "ff4d1d043b61c0c9ef233ace7fb16cf4c58067cf"
IMPORTED = "994d1286fd3a11494bf559231c24563802f65939"
SELECT_BLOB = "4fd72d34e7f91a8fd8030af2bf2c6c6eb566e1d8"
AUTHORITY = {"canonical":"HOLD","rights":"UNKNOWN","publication":"HOLD",
             "publishable":False,"canonicalWrites":0,"learnerEvidenceWrites":0}

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()

def strict_json(data):
    def pairs(items):
        obj={}
        for k,v in items:
            need(k not in obj,"DUPLICATE_JSON_KEY")
            obj[k]=v
        return obj
    result=json.loads(data.decode("utf-8"),object_pairs_hook=pairs,
                      parse_constant=lambda n: (_ for _ in ()).throw(ValueError("NONFINITE_NUMBER")))
    need(isinstance(result,dict),"JSON_NOT_OBJECT")
    return result

def validate_contract(m):
    need(set(m)=={"format","version","stage","parentHead179","sourceHead170",
                  "carry","changeScope","preserved","testing","authority"}, "UNEXPECTED_CONTRACT_KEYS")
    need(m["format"]=="securitylearning.successor-v5-s1-input-stability"
         and m["version"]=="5.1"
         and m["stage"]=="ISOLATED_IMPLEMENTATION_CANDIDATE_NOT_APPROVED"
         and m["parentHead179"]==PR179 and m["sourceHead170"]==PR170,
         "CONTRACT_IDENTITY_ESCALATION")
    need(m["carry"]=={"path":SOURCE,"previousGitBlobSha":PREVIOUS,
         "sourceGitBlobSha":IMPORTED,"candidateGitBlobSha":IMPORTED,
         "reviewDecision":"CANDIDATE_FOR_LOCAL_VALIDATION_ONLY","canonicalApproval":"HOLD"},
         "SOURCE_CARRY_PROVENANCE_DRIFT")
    need(m["changeScope"]=={"carriedSourceFiles":1,"otherReviewSourcesCarried":0,
         "referenceOnlyContractsCarried":0,"expectedChangedPaths":sorted(EXPECTED)},
         "UNEXPECTED_IMPLEMENTATION_SCOPE")
    need(m["preserved"]=={"oldV5SelectionManifest":SELECT,
         "oldV5SelectionGitBlobSha":SELECT_BLOB,
         "originalSourcesRewritten":False,"previousV2V3ManifestsChanged":False,
         "historical1179":"PR170_PS14_PREVIOUS_SCOPED_LOCAL_PASS_NOT_RECHECKED_ON_THIS_HEAD",
         "content68":"NOT_RECHECKED_ON_THIS_HEAD"}, "HISTORICAL_CLAIM_PROMOTION")
    need(m["testing"]=={"newHeadWindows":"NOT_RUN","fullEditorial":"NOT_RUN",
         "githubActions":"HOLD_QUOTA","mergedFeatureIntegration":"NOT_RUN"},
         "TEST_EVIDENCE_LAUNDERING")
    need(m["authority"]==AUTHORITY,"AUTHORITY_ESCALATION")

def git(repo,*args,check=True):
    r=subprocess.run(["git","-C",str(repo),*args],capture_output=True)
    if check:
        need(r.returncode==0,"GIT_FAILED:" + " ".join(args[:2]) + ":" +
             r.stderr.decode("utf-8",errors="replace")[-200:])
    return r

def show(repo,rev,path):
    return git(repo,"show",rev+":"+path).stdout

def verify(repo):
    repo=repo.resolve(strict=True)
    need(git(repo,"rev-parse","--is-inside-work-tree").stdout.strip()==b"true","NOT_REPO")
    head=git(repo,"rev-parse","HEAD").stdout.decode().strip()
    need(git(repo,"merge-base","--is-ancestor",PR179,head,check=False).returncode==0,
         "PARENT_NOT_ANCESTOR")
    need(not git(repo,"status","--porcelain","--untracked-files=no").stdout.strip(),"DIRTY_TRACKED")
    for ref in (PR170,PR179):
        need(git(repo,"rev-parse",ref+"^{commit}").stdout.decode().strip()==ref,"SOURCE_REF_MISSING")
    actual={x.decode("utf-8") for x in git(repo,"diff","--name-only","-z",PR179,head).stdout.split(b"\0") if x}
    need(actual==EXPECTED,"CHANGED_PATH_SCOPE_DRIFT")
    data=(repo/MANIFEST).read_bytes()
    need(data==show(repo,head,MANIFEST),"MANIFEST_WORKTREE_DRIFT")
    m=strict_json(data)
    validate_contract(m)
    need(blob(show(repo,PR179,SOURCE))==PREVIOUS,"PR179_SOURCE_DRIFT")
    need(blob(show(repo,PR170,SOURCE))==IMPORTED,"PR170_SOURCE_DRIFT")
    need(blob(show(repo,head,SOURCE))==IMPORTED and
         show(repo,head,SOURCE)==show(repo,PR170,SOURCE),
         "SOURCE_CARRY_NOT_BYTE_IDENTICAL")
    need((repo/SOURCE).read_bytes()==show(repo,head,SOURCE),"WORKTREE_SOURCE_DRIFT")
    need(show(repo,head,SELECT)==show(repo,PR179,SELECT)
         and blob(show(repo,head,SELECT))==SELECT_BLOB,
         "HISTORICAL_SELECTION_TAMPERED")
    old=strict_json(show(repo,PR179,SELECT))
    need(sum(1 for row in old["reviewCandidates"] if row["path"]==SOURCE and
             row["carried"] is False and row["decision"]=="REVIEW_HOLD")==1,
         "HISTORICAL_SELECTION_NOT_RETAINED")
    for row in old["referenceOnly"]:
        path=row["path"]
        need(git(repo,"cat-file","-e",head+":"+path,check=False).returncode!=0,
             "REFERENCE_ONLY_CONTRACT_CARRIED:" + path)
    need(git(repo,"diff","--name-only",PR179,head,"--","content").stdout.strip()==b"",
         "CONTENT_ORIGINAL_MODIFIED")
    return {"status":"PASS_SCOPED_V5_S1_SOURCE_PROVENANCE_NOT_FULL_INTEGRATION",
            "head":head,"parent179":PR179,"source170":PR170,
            "carriedSourceFiles":1,"sourceBlob":IMPORTED,
            "historicalSelectionUntouched":True,"otherEightSourcesCarried":0,
            "fullRegressions":"NOT_ASSESSED_BY_PROVENANCE_GATE",
            "authority":AUTHORITY,"remoteCI":"HOLD_QUOTA"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    args=p.parse_args()
    repo=args.repo.resolve(strict=True)
    out=args.out.resolve()
    need(not out.exists() and not out.is_relative_to(repo),"OUTPUT_MUST_BE_NEW_OUTSIDE_REPO")
    try:
        result=verify(repo)
        exit_code=0
    except (ValueError,KeyError,TypeError,OSError,UnicodeError) as exc:
        result={"status":"HOLD","error":type(exc).__name__+": "+str(exc),
                "authority":AUTHORITY}
        exit_code=2
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"status":result["status"],"out":str(out),
                      "error":result.get("error")},ensure_ascii=False))
    return exit_code

if __name__=="__main__":
    raise SystemExit(main())
