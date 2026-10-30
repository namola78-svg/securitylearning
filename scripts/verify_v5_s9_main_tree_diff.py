#!/usr/bin/env python3
"""Exact full Git tree diff between pinned main snapshot and V5-S8 parent.

Inventory only: no workflow run, rights/canonical approval, main merge, or deploy.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess

MAIN="3d8985622cd61150a8f735eef23e7a58a9a49a4c"
PARENT="4e3bd1b343d1fc25a14b83881804dbce39ff4d2c"
MANIFEST="ontology/integration-audit-v1/v5-s9-main-tree-diff.json"
DOC="ontology/integration-audit-v1/V5_S9_FULL_MAIN_TREE_DIFF_HOLD.ko.md"
SCRIPT="scripts/verify_v5_s9_main_tree_diff.py"
TEST="tests/test_v5_s9_main_tree_diff.py"
ADDED={MANIFEST,DOC,SCRIPT,TEST}
CATEGORIES={"other":1,".github":24,"content":996,"ontology":71,
            "scripts":57,"tests":71,"web":3}
DIFF={"total":1223,"added":1221,"modified":2,"deleted":0,
      "categories":CATEGORIES,
      "priorV5RootTo189Changes":34,"priorV5CommitCount":35,
      "priorS8NewFiles":4}
TREE_COUNTS={"mainEntries":240,"mainBlobs":201,
             "candidateEntries":1567,"candidateBlobs":1422}
WORKFLOWS=sorted(".github/workflows/"+x for x in (
"c02-navigation-overlay.yml","c02-standards-validation.yml","content-integrity.yml",
"editorial-rdf-combined.yml","editorial-rdf-declared.yml","editorial-rdf-navigation.yml",
"editorial-rdf-supplemental.yml","editorial-rdf.yml","eight-package-c02-validation.yml",
"five-package-extension.yml","five-package-schema-followup.yml","four-package-ontology-review.yml",
"process-basics.yml","reused-join-reader.yml","scheduling-basics.yml",
"scheduling-navigation-integration.yml","select-reading.yml","seven-package-companions.yml",
"six-package-navigation.yml","six-package-sql-integration.yml","sw-object-authorization.yml",
"sw-report-workbook.yml","sw-upload-metadata.yml","three-reading-concepts.yml"))
MODIFIED=[
{"path":"web/eslint.config.mjs",
 "oldGitBlob":"dcc6a689fa0ee0bcb68b94cfdd5e3edd1b3f3f0f",
 "currentGitBlob":"32d688313cd8c4df25c804f3bb0d2dee5c671121"},
{"path":"web/package-lock.json",
 "oldGitBlob":"e278ab3486aaf33faf67293b69b45b2fcd711c10",
 "currentGitBlob":"eef3d1ff2242d687d07c6c2f6f11c1a25d859d7d"}]
RELEASE_GATES={
 "originalContentRightsReview":"NOT_RUN_996_NEW_FILES",
 "actionWorkflowImpactReview":"NOT_RUN_24_NEW_WORKFLOWS",
 "webDependencyLockReview":"NOT_RUN_TWO_MODIFIED_FILES",
 "mainIntegrationBuild":"NOT_RUN","remoteCI":"HOLD_QUOTA_EXHAUSTED",
 "mainMerge":"HOLD","publishable":False,"rightsStatus":"UNKNOWN",
 "canonicalAuthority":"HOLD","publication":"HOLD",
 "productionDeployment":"HOLD"
}

def require(ok: bool, why: str):
    if not ok: raise ValueError(why)

def load(raw:bytes)->dict:
    def unique(rows):
        result={}
        for k,v in rows:
            require(k not in result,"DUPLICATE_JSON_KEY")
            result[k]=v
        return result
    obj=json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                   parse_constant=lambda _: (_ for _ in ()).throw(ValueError("NON_FINITE_JSON")))
    require(isinstance(obj,dict),"JSON_NOT_OBJECT")
    return obj

def check_contract(obj):
    require(set(obj)=={"format","version","stage","mainSnapshot","parentAudit191",
      "expectedTreeObjectCounts","fullDiff","workflowsAdded","modifiedExisting",
      "webNew","mainReleaseGates","expectedAddedPaths"},"UNEXPECTED_MANIFEST_FIELDS")
    require(obj["format"]=="securitylearning.v5-s9-full-main-tree-diff-hold"
            and type(obj["version"]) is int and obj["version"]==1
            and obj["stage"]=="EXHAUSTIVE_GIT_TREE_SCOPE_ONLY_NOT_MAIN_MERGE_APPROVAL"
            and obj["mainSnapshot"]==MAIN and obj["parentAudit191"]==PARENT,
            "SOURCE_IDENTITY_ESCALATION")
    require(obj["expectedTreeObjectCounts"]==TREE_COUNTS,"TREE_COUNT_DRIFT")
    require(obj["fullDiff"]==DIFF,"FULL_DIFF_SCOPE_ESCALATION")
    require(obj["workflowsAdded"]==WORKFLOWS,"WORKFLOW_LIST_OR_COUNT_DRIFT")
    require(obj["modifiedExisting"]==MODIFIED,"EXISTING_FILE_BLOB_DRIFT")
    require(obj["webNew"]==["web/scripts/verify-private-rdf-preview.mjs"],
            "WEB_NEW_FILES_DRIFT")
    require(obj["mainReleaseGates"]==RELEASE_GATES,"MERGE_OR_RIGHTS_APPROVAL_ESCALATION")
    require(obj["expectedAddedPaths"]==sorted(ADDED),"ADDED_PATH_ALLOWLIST_DRIFT")

def git(root:Path,*args,checked=True):
    proc=subprocess.run(["git","-C",str(root),*args],
                        stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=False)
    if checked:
        require(proc.returncode==0,"GIT_ERROR:"+repr(args[:2])+":"+
            proc.stderr.decode("utf-8",errors="replace")[-180:])
    return proc

def read_tree(root:Path,sha:str):
    all_rows=git(root,"ls-tree","-r","-t","-z","--full-tree",sha).stdout.split(b"\0")
    result={}
    entries=0
    for raw in all_rows:
        if not raw: continue
        entries+=1
        metadata,path_bytes=raw.split(b"\t",1)
        mode,kind,oid=metadata.decode("ascii").split(" ")
        path=path_bytes.decode("utf-8")
        require(path and "\\" not in path and "\x00" not in path and
                not path.startswith("/") and
                all(p not in ("",".","..") for p in path.split("/")),"UNSAFE_GIT_TREE_PATH")
        if kind=="tree":continue
        require(kind=="blob" and path not in result,"GIT_TREE_NONBLOB_OR_DUPLICATE")
        result[path]=(mode,oid)
    return result,entries

def category(path):
    for p in (".github","content","ontology","scripts","tests","web"):
        if path.startswith(p+"/"):return p
    return "other"

def classify(old,new):
    changes=[]
    for path in sorted(set(old)|set(new)):
        a,b=old.get(path),new.get(path)
        if a==b:continue
        action="added" if a is None else "deleted" if b is None else "modified"
        changes.append({"path":path,"status":action,"category":category(path),
                        "old":a[1] if a else None,"new":b[1] if b else None})
    return changes

def count(rows):
    statuses={"added":0,"modified":0,"deleted":0}
    categories={k:0 for k in CATEGORIES}
    for item in rows:
        statuses[item["status"]]+=1
        categories[item["category"]]+=1
    return {"total":len(rows),**statuses,"categories":categories}

def verify(root:Path)->dict:
    root=root.resolve(strict=True)
    current=git(root,"rev-parse","HEAD").stdout.decode().strip()
    require(current!=PARENT and
       git(root,"merge-base","--is-ancestor",PARENT,current,checked=False).returncode==0,
       "S9_NOT_DESCENDANT_OF_PINNED_PARENT")
    require(not git(root,"status","--porcelain","--untracked-files=no").stdout.strip(),
            "TRACKED_WORKTREE_DIRTY")
    delta=set(git(root,"diff","--name-only","-z",PARENT,current).stdout.decode("utf-8").strip("\0").split("\0"))
    require(delta==ADDED,"S9_UNEXPECTED_CHANGED_PATHS")
    obj=load((root/MANIFEST).read_bytes())
    check_contract(obj)
    require(git(root,"rev-parse","HEAD:"+MANIFEST).stdout.decode().strip()==
        hashlib.sha1(b"blob "+str(len((root/MANIFEST).read_bytes())).encode()+b"\0"+(root/MANIFEST).read_bytes()).hexdigest(),
        "MANIFEST_WORKTREE_BLOB_DRIFT")
    require(git(root,"merge-base","--is-ancestor",MAIN,PARENT,checked=False).returncode==0,
            "MAIN_SNAPSHOT_NOT_ANCESTOR")
    a,ac=read_tree(root,MAIN)
    b,bc=read_tree(root,PARENT)
    require({"mainEntries":ac,"mainBlobs":len(a),
             "candidateEntries":bc,"candidateBlobs":len(b)}==TREE_COUNTS,
            "COMPLETE_GIT_TREE_COUNT_DRIFT")
    diff=classify(a,b)
    observed=count(diff)
    require(observed["total"]==DIFF["total"] and
            all(observed[k]==DIFF[k] for k in ("added","modified","deleted"))
            and observed["categories"]==CATEGORIES,"UNEXPECTED_MAIN_TO_PARENT_DIFF")
    mod=[{"path":x["path"],"oldGitBlob":x["old"],"currentGitBlob":x["new"]}
         for x in diff if x["status"]=="modified"]
    require(mod==MODIFIED,"MODIFIED_EXISTING_BLOB_DRIFT")
    added_workflows=[x["path"] for x in diff if x["status"]=="added"
                     and x["path"].startswith(".github/workflows/")]
    require(added_workflows==WORKFLOWS,"UNREVIEWED_WORKFLOW_ADDITIONS")
    require(all(x["status"]=="added" for x in diff if x["category"]=="content"),
            "ORIGINAL_CONTENT_MODIFICATION_OR_DELETION")
    s8=git(root,"diff","--name-only",PARENT,current,"--","content").stdout.strip()
    require(not s8,"S9_CONTENT_WRITE")
    return {"status":"PASS_SCOPED_V5_S9_EXHAUSTIVE_MAIN_TREE_INVENTORY_MERGE_HOLD",
            "mainSnapshot":MAIN,"parent191":PARENT,"candidateHead":current,
            "gitTreeComplete":True,"blobCounts":TREE_COUNTS,
            "diffSummary":observed,"modifiedExisting":mod,
            "newWorkflowsCount":len(added_workflows),
            "mainMerge":"HOLD","rightsStatus":"UNKNOWN",
            "canonicalAuthority":"HOLD","publication":"HOLD",
            "notAssessed":["workflow_safety","original_content_rights",
                           "actual_build_or_runtime","remote_ci","main_merge"]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    repo=a.repo.resolve(strict=True)
    out=a.out.resolve()
    require(not out.exists() and not out.is_relative_to(repo),
            "OUTPUT_MUST_BE_NEW_AND_EXTERNAL")
    try:
        result,rc=verify(repo),0
    except (OSError,ValueError,UnicodeError,KeyError,TypeError) as exc:
        result,rc={"status":"HOLD","error":type(exc).__name__+":"+str(exc)},2
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"status":result["status"],"error":result.get("error"),
                      "out":str(out)},ensure_ascii=False),flush=True)
    return rc
if __name__=="__main__":
    raise SystemExit(main())
