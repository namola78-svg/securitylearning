#!/usr/bin/env python3
"""Fail-closed source-only V5-S8 stack readiness inventory.

A PASS means six exact stage diffs and original contracts are preserved.
It does not authorize a merge, publication, web deployment or rights change.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT_BASE="067d2767183327c0be248a319a5adb6dbe5bd658"
PARENT="9d87e62d0fe34930c0831962e25e153299e2c835"
MAIN_SNAPSHOT="3d8985622cd61150a8f735eef23e7a58a9a49a4c"
MANIFEST="ontology/integration-audit-v1/v5-s8-stack-readiness.json"
DOC="ontology/integration-audit-v1/V5_S8_STACK_MERGE_READINESS_HOLD.ko.md"
SCRIPT="scripts/verify_v5_s8_stack_readiness.py"
TEST="tests/test_v5_s8_stack_readiness.py"
ADDITIONS={MANIFEST,DOC,SCRIPT,TEST}
PR_HEADS=[
 (180,ROOT_BASE,"a652e41e69e1c8f7caf0578681e7b886cd823c63",6),
 (181,"a652e41e69e1c8f7caf0578681e7b886cd823c63",
      "81eea4a7a43338ee974a6f10628c60a1e2f8f651",8),
 (182,"81eea4a7a43338ee974a6f10628c60a1e2f8f651",
      "de0e2b836383248fcb864b37a61453d7e6ccead6",9),
 (185,"de0e2b836383248fcb864b37a61453d7e6ccead6",
      "1c6f84f51cd5cb8824fdec9338a34c4619191dfc",4),
 (187,"1c6f84f51cd5cb8824fdec9338a34c4619191dfc",
      "cb18053ea51845e1ce0cc30bfecae4e7d83a2fc1",4),
 (189,"cb18053ea51845e1ce0cc30bfecae4e7d83a2fc1",PARENT,4)
]
EVIDENCE={
 "windows":{"ps21":"PASS_108_SCOPED_PR181",
  "ps26":"PASS_14_SCOPED_PR185",
  "ps30":"PASS_63_GROUP_CASES_SCOPED_PR189"},
 "linux":{"ps22":"PASS_132_SCOPED_PR181",
  "ps27":"PASS_39_HISTORIC_FIXTURE_PR185",
  "ps31":"PASS_63_SCOPED_PR189"},
 "legacyModernTree":"HOLD_FOUR_HISTORICAL_PIN_ERRORS_UNCHANGED",
 "sourceOriginalVsSuccessor":"SEPARATE_PROVENANCE_CONTRACTS_NOT_EQUIVALENT",
 "githubActions":"HOLD_USER_CONFIRMED_QUOTA",
 "overallProductAcceptance":"NOT_RUN","releaseApproval":"HOLD"
}
GATES={"mergeToMain":"HOLD","allStackAncestorsAccounted":True,
       "mainCompatibility":"NOT_VERIFIED","rightsStatus":"UNKNOWN",
       "publicationDecision":"HOLD","canonicalApproval":"HOLD",
       "publishable":False,"learnerEvidenceWrites":0,
       "productionDeployment":"HOLD"}
MAIN={"aheadBy":169,"behindBy":0,"returnedFileCap":300,
      "completeChangedFileInventory":"NOT_ESTABLISHED","integrationApproval":"HOLD"}

def require(condition,code):
    if not condition: raise ValueError(code)

def strict_json(raw):
    def unique(rows):
        value={}
        for k,v in rows:
            require(k not in value,"DUPLICATE_JSON_KEY")
            value[k]=v
        return value
    o=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,
                 parse_constant=lambda x:(_ for _ in ()).throw(ValueError("JSON_NONFINITE")))
    require(isinstance(o,dict),"JSON_NOT_OBJECT")
    return o

def git(root,*args,checked=True):
    p=subprocess.run(["git","-C",str(root),*args],
                     stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=False)
    if checked:
        require(p.returncode==0,"GIT_ERROR:"+repr(args[:2])+":"+
                p.stderr.decode("utf-8",errors="replace")[-180:])
    return p

def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()

def names(root,base,head):
    b=git(root,"diff","--name-only","-z",base,head).stdout
    paths=[p.decode("utf-8") for p in b.split(b"\0") if p]
    require(len(paths)==len(set(paths)),"DUPLICATE_GIT_DIFF_PATH")
    return sorted(paths)

def check_contract(m):
    fields={"format","version","stage","rootBaselineHead","verifiedParentHead189",
      "mainObservedHead","mainComparison","stages","cumulative",
      "previousManifests","evidence","gates","auditDelta"}
    require(set(m)==fields,"EXTRA_OR_MISSING_CONTRACT_KEYS")
    require(m["format"]=="securitylearning.v5-s8-stack-readiness-audit" and
            type(m["version"]) is int and m["version"]==1 and
            m["stage"]=="AUDIT_ONLY_NO_MERGE_AUTHORIZATION" and
            m["rootBaselineHead"]==ROOT_BASE and
            m["verifiedParentHead189"]==PARENT and
            m["mainObservedHead"]==MAIN_SNAPSHOT,
            "AUDIT_SOURCE_IDENTITY_DRIFT")
    require(m["mainComparison"]==MAIN,"MAIN_READINESS_ESCALATION")
    require(m["evidence"]==EVIDENCE,"EVIDENCE_INFLATION")
    require(m["gates"]==GATES,"APPROVAL_OR_MERGE_ESCALATION")
    require(m["auditDelta"]==sorted(ADDITIONS),"AUDIT_FILE_SCOPE_DRIFT")
    steps=m["stages"]
    require(isinstance(steps,list) and len(steps)==6,"STAGE_COUNT_DRIFT")
    for s,(number,base,head,n) in zip(steps,PR_HEADS):
        require(set(s)=={"pr","base","head","numberOfCommits","changedPaths"} and
                type(s["pr"]) is int and s["pr"]==number and
                s["base"]==base and s["head"]==head and
                type(s["numberOfCommits"]) is int and s["numberOfCommits"]==n and
                isinstance(s["changedPaths"],list) and
                len(s["changedPaths"])>0 and s["changedPaths"]==sorted(set(s["changedPaths"])) and
                all(isinstance(p,str) and p and not p.startswith("content/")
                    for p in s["changedPaths"]),
                "STAGE_SCOPE_OR_HEAD_DRIFT")
    combined=sorted(set(path for s in steps for path in s["changedPaths"]))
    require(m["cumulative"]=={"commits":35,"uniqueChangedPaths":34,
       "changedPaths":combined,"contentEdits":0,
       "originalManifestRewrites":0,"reviewArtifactWrites":0}
       and len(combined)==34,"CUMULATIVE_SCOPE_DRIFT")
    pins=m["previousManifests"]
    require(isinstance(pins,list) and len(pins)==6 and
        [p["path"] for p in pins]==[
         "ontology/integration-audit-v1/v5-s1-input-stability.json",
         "ontology/integration-audit-v1/v5-s2-review-serialization.json",
         "ontology/integration-audit-v1/v5-s3-final-portability.json",
         "ontology/integration-audit-v1/v5-s4-branch-lineage.json",
         "ontology/integration-audit-v1/v5-s6-successor-evaluation.json",
         "ontology/integration-audit-v1/v5-s7-windows-markdown.json"] and
        all(set(p)=={"path","gitBlobSha"} and
          isinstance(p["gitBlobSha"],str) and len(p["gitBlobSha"])==40
          for p in pins),"PRIOR_MANIFEST_SCOPE_DRIFT")

def verify(root):
    root=root.resolve(strict=True)
    actual_head=git(root,"rev-parse","HEAD").stdout.decode().strip()
    require(actual_head!=PARENT and
       git(root,"merge-base","--is-ancestor",PARENT,actual_head,checked=False).returncode==0,
       "WRONG_STACK_PARENT")
    require(not git(root,"status","--porcelain","--untracked-files=no").stdout.strip(),
       "TRACKED_WORKTREE_DIRTY")
    require(names(root,PARENT,actual_head)==sorted(ADDITIONS),"UNEXPECTED_AUDIT_DELTA")
    raw=(root/MANIFEST).read_bytes()
    require(blob(raw)==git(root,"rev-parse","HEAD:"+MANIFEST).stdout.decode().strip(),
       "AUDIT_MANIFEST_WORKTREE_DRIFT")
    m=strict_json(raw)
    check_contract(m)
    for s in m["stages"]:
        base,head=s["base"],s["head"]
        require(git(root,"rev-parse",base+"^{commit}").stdout.decode().strip()==base and
                git(root,"rev-parse",head+"^{commit}").stdout.decode().strip()==head,
                "MISSING_PINNED_COMMIT")
        require(git(root,"merge-base","--is-ancestor",base,head,checked=False).returncode==0,
                "STAGE_NOT_LINEAR:"+str(s["pr"]))
        require(names(root,base,head)==s["changedPaths"],"REAL_STAGE_FILE_DRIFT:"+str(s["pr"]))
        n=int(git(root,"rev-list","--count",base+".."+head).stdout.strip())
        require(n==s["numberOfCommits"],"STAGE_COMMIT_COUNT_DRIFT:"+str(s["pr"]))
    require(names(root,ROOT_BASE,PARENT)==m["cumulative"]["changedPaths"],
            "ACTUAL_STACK_CUMULATIVE_DIFF_DRIFT")
    require(not git(root,"diff","--name-only",ROOT_BASE,PARENT,"--","content").stdout.strip(),
            "STACK_CONTENT_ORIGINAL_CHANGED")
    require(not git(root,"diff","--name-only",PARENT,actual_head,"--","content").stdout.strip(),
            "AUDIT_CONTENT_CHANGED")
    for item in m["previousManifests"]:
        path=item["path"]
        expected=item["gitBlobSha"]
        for revision in (PARENT,actual_head):
            current=git(root,"rev-parse",revision+":"+path).stdout.decode().strip()
            require(current==expected,"PRIOR_CONTRACT_REPINNED:"+path)
        require(blob((root/path).read_bytes())==expected,
                "PRIOR_CONTRACT_WORKTREE_BYTES_CHANGED:"+path)
    for path in ("content/integrations/seven-package-companions-20261026/inputs.json",
                 "content/integrations/six-package-sql-20261026/inputs.json"):
        require(git(root,"rev-parse",ROOT_BASE+":"+path).stdout==
                git(root,"rev-parse",actual_head+":"+path).stdout,
                "HISTORICAL_PIN_REWRITTEN:"+path)
    require(git(root,"merge-base","--is-ancestor",MAIN_SNAPSHOT,PARENT,checked=False).returncode==0,
            "SNAPSHOT_MAIN_NOT_ANCESTOR")
    main_ahead=int(git(root,"rev-list","--count",MAIN_SNAPSHOT+".."+PARENT).stdout.strip())
    require(main_ahead==169,"MAIN_HISTORY_HEAD_COUNT_CHANGED")
    require(not git(root,"status","--porcelain","--untracked-files=no").stdout.strip(),
            "WORKTREE_CHANGED_DURING_AUDIT")
    return {"status":"PASS_SCOPED_V5_S8_STACK_INVENTORY_MERGE_HOLD",
            "head":actual_head,"parent189":PARENT,"baseline":ROOT_BASE,
            "stagePRs":[s["pr"] for s in m["stages"]],
            "stageCommitCount":35,"uniqueStageFiles":34,"originalContentEdits":0,
            "mainObservedHead":MAIN_SNAPSHOT,"mainAheadCommits":main_ahead,
            "priorContractsPreserved":6,"legacyModernTree":"HOLD",
            "modernWindowsDocker":"PASS_SCOPED_ON_PARENT_HEAD_ONLY",
            "mergeToMain":"HOLD","production":"HOLD",
            "rightsStatus":"UNKNOWN","canonicalApproval":"HOLD",
            "publicationDecision":"HOLD","publishable":False}

def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--repo",type=Path,required=True)
    arg.add_argument("--out",type=Path,required=True)
    a=arg.parse_args()
    root=a.repo.resolve(strict=True)
    out=a.out.resolve()
    require(not out.exists() and not out.is_relative_to(root),
            "OUTPUT_MUST_BE_NEW_AND_OUTSIDE_REPO")
    try:
        result,code=verify(root),0
    except (OSError,ValueError,UnicodeError,KeyError,TypeError) as e:
        result,code={"status":"HOLD","error":type(e).__name__+":"+str(e)},2
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"status":result["status"],"error":result.get("error"),
          "out":str(out)},ensure_ascii=False),flush=True)
    return code

if __name__=="__main__":
    raise SystemExit(main())
