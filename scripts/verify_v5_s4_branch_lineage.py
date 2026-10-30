#!/usr/bin/env python3
"""Fail-closed V5-S4 read-only *classification* of historic vs modern blobs.

Checks actual Git objects and copied sources. Does NOT make old seven/six
legacy validations PASS, reset original pins, or grant semantic/publication rights.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

PARENT = "de0e2b836383248fcb864b37a61453d7e6ccead6"
SOURCE = "2fdc4d28f11ca619463915d46009602494eff53a"
MANIFEST = "ontology/integration-audit-v1/v5-s4-branch-lineage.json"
S3 = "ontology/integration-audit-v1/v5-s3-final-portability.json"
S3_BLOB = "9764b9316e8e5dac813218edf71ac6e3529b370b"
DOC = "ontology/integration-audit-v1/V5_S4_LINEAGE_CLASSIFICATION_HOLD.ko.md"
SCRIPT = "scripts/verify_v5_s4_branch_lineage.py"
TEST = "tests/test_v5_s4_branch_lineage.py"
CHANGED = {MANIFEST,DOC,SCRIPT,TEST}
SHA1 = re.compile(r"[0-9a-f]{40}\Z")
SHA256 = re.compile(r"[0-9a-f]{64}\Z")
THREE = [
    {"path":"tests/test_editorial_definition_integrity.py",
     "historicalBlob":"2d7fe3ec2698f2b9c51aa38eb695368867303edc",
     "currentBlob":"67f05546deef6d752ff9ce84601ff0c84c7fd3c7",
     "introducingCommit":"eba275c79835c39ab21f6cd4c05ddfe86743bfc0",
     "purpose":"global_git_attribute_checkout_regression"},
    {"path":"web/eslint.config.mjs",
     "historicalBlob":"dcc6a689fa0ee0bcb68b94cfdd5e3edd1b3f3f0f",
     "currentBlob":"32d688313cd8c4df25c804f3bb0d2dee5c671121",
     "introducingCommit":"790e49045bafc759fb81b220f5961bc2d9c39105",
     "purpose":"private_rdf_playwright_lint_browser_globals"},
    {"path":"web/package-lock.json",
     "historicalBlob":"e278ab3486aaf33faf67293b69b45b2fcd711c10",
     "currentBlob":"eef3d1ff2242d687d07c6c2f6f11c1a25d859d7d",
     "introducingCommit":"a2e01946eb7001824a605a82fc76c3faad3c098b",
     "purpose":"dev_only_dependency_security_lock_update"},
]
ORIGINS = [
    {"label":"seven-package-1179",
     "path":"content/integrations/seven-package-companions-20261026/inputs.json",
     "total":1179,"historical":1169,"v5Successor":7,"branchLineage":3,"unclassified":0},
    {"label":"six-package-1080",
     "path":"content/integrations/six-package-sql-20261026/inputs.json",
     "total":1080,"historical":1072,"v5Successor":5,"branchLineage":3,"unclassified":0},
]
GUARDS = {
    "legacyValidatorsRewritten":False,"legacyManifestsRepinned":False,
    "contentSourceModified":False,"existingContractsModified":False,
    "numberOfV5SuccessorFiles":9,"numberOfNonV5LineageFiles":3,
    "fullLegacyGatePass":False,"rightsStatus":"UNKNOWN",
    "canonicalDecision":"HOLD","publicationDecision":"HOLD","publishable":False,
    "remoteCI":"HOLD_ACTIONS_QUOTA","windowsExecution":"NOT_RUN",
    "dockerExecution":"NOT_RUN",
}

def require(ok,code):
    if not ok:
        raise ValueError(code)

def strict_json(data):
    def pairs(rows):
        result={}
        for k,v in rows:
            require(k not in result,"DUPLICATE_JSON_KEY")
            result[k]=v
        return result
    obj=json.loads(data.decode("utf-8"),object_pairs_hook=pairs,
                   parse_constant=lambda _: (_ for _ in ()).throw(ValueError("NONFINITE_JSON")))
    require(isinstance(obj,dict),"JSON_NOT_OBJECT")
    return obj

def safe_path(path):
    require(isinstance(path,str) and path and not path.startswith(("/", "\\")) and
            "\\" not in path and ":" not in path and "\x00" not in path and
            all(part not in ("", ".", "..") for part in path.split("/")),
            "UNSAFE_PATH")
    return path

def check_manifest(m):
    require(set(m)=={"format","revision","stage","parentHead182","sourceHead170",
                     "s3Contract","nonV5Lineage","manifestExpectations",
                     "expectedChangedPaths","safeguards"},"MANIFEST_EXTRA_FIELDS")
    require(m["format"]=="securitylearning.v5-s4-divergent-lineage-audit" and
            type(m["revision"]) is int and m["revision"]==1 and
            m["stage"]=="INVENTORY_ONLY_LEGACY_VALIDATORS_HOLD" and
            m["parentHead182"]==PARENT and m["sourceHead170"]==SOURCE,
            "MANIFEST_IDENTITY_DRIFT")
    require(m["s3Contract"]=={"path":S3,"blob":S3_BLOB},"S3_PIN_DRIFT")
    require(m["nonV5Lineage"]==THREE,"NON_V5_LINEAGE_DRIFT")
    require(m["manifestExpectations"]==ORIGINS,"LEGACY_SUMMARY_DRIFT")
    require(m["expectedChangedPaths"]==sorted(CHANGED),"FILE_SCOPE_DRIFT")
    require(m["safeguards"]==GUARDS,"SAFETY_ESCALATION")

def git(root,*args,check=True):
    p=subprocess.run(["git","-C",str(root),*args],capture_output=True,check=False)
    if check:
        require(p.returncode==0,"GIT_ERROR:"+repr(args[:2])+":"+
                p.stderr.decode("utf-8",errors="replace")[-180:])
    return p

def tree(root,ref):
    require(SHA1.fullmatch(ref) is not None,"UNPINNED_TREE_REF")
    result={}
    for entry in git(root,"ls-tree","-r","-z","--full-tree",ref).stdout.split(b"\0"):
        if not entry:
            continue
        attrs,p=entry.split(b"\t",1)
        mode,kind,oid=attrs.decode("ascii").split(" ")
        path=safe_path(p.decode("utf-8"))
        require(path not in result,"DUPLICATE_TREE_PATH")
        result[path]={"mode":mode,"kind":kind,"blob":oid}
    return result

def blob_bytes(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()

def historical_counts(rows,modern,successors,branch,current_root):
    totals={"historical":0,"v5Successor":0,"branchLineage":0,"unclassified":0}
    unknown=[]
    seen=set()
    hashes={}
    for entry in rows:
        path=safe_path(entry["path"])
        require(path not in seen,"DUPLICATE_HISTORICAL_PATH")
        seen.add(path)
        pin,sha=entry["gitBlobSha"],entry["sha256"]
        require(isinstance(pin,str) and SHA1.fullmatch(pin) is not None and
                isinstance(sha,str) and SHA256.fullmatch(sha) is not None,
                "INVALID_HISTORICAL_HASH")
        require(entry.get("mode")=="100644" and entry.get("type")=="blob",
                "UNEXPECTED_HISTORICAL_FILE_MODE")
        if pin in hashes:
            require(hashes[pin]==sha,"CONFLICTING_HISTORICAL_SHA256")
        hashes[pin]=sha
        obj=modern.get(path)
        if obj is None or obj["kind"]!="blob" or obj["mode"]!="100644":
            typ="unclassified"
        elif obj["blob"]==pin:
            typ="historical"
        elif successors.get(path)==obj["blob"]:
            typ="v5Successor"
        elif branch.get(path)==obj["blob"]:
            require(branch[path]!=pin,"LINEAGE_EQUAL_HISTORICAL")
            typ="branchLineage"
        else:
            typ="unclassified"
        totals[typ]+=1
        if typ=="unclassified":
            unknown.append(path)
        else:
            local=current_root/path
            require(local.is_file() and not local.is_symlink(),"CHECKOUT_MISSING:"+path)
            require(blob_bytes(local.read_bytes())==obj["blob"],
                    "CHECKOUT_BYTE_DRIFT:"+path)
    return totals,unknown,hashes

def verify(root):
    root=root.resolve(strict=True)
    require(git(root,"rev-parse","HEAD").stdout.decode().strip()!=PARENT,
            "STILL_AT_PARENT_HEAD")
    require(git(root,"merge-base","--is-ancestor",PARENT,"HEAD",check=False).returncode==0,
            "PARENT_NOT_ANCESTOR")
    require(not git(root,"status","--porcelain","--untracked-files=no").stdout.strip(),
            "TRACKED_WORKTREE_DIRTY")
    current=tree(root,git(root,"rev-parse","HEAD").stdout.decode().strip())
    old=tree(root,SOURCE)
    parent=tree(root,PARENT)
    changed={p.decode("utf-8") for p in
             git(root,"diff","--name-only","-z",PARENT,"HEAD").stdout.split(b"\0") if p}
    require(changed==CHANGED,"CANDIDATE_DIFF_SCOPE_DRIFT:"+repr(sorted(changed)))
    raw=(root/MANIFEST).read_bytes()
    require(blob_bytes(raw)==current[MANIFEST]["blob"],"MANIFEST_CHECKOUT_DRIFT")
    check_manifest(strict_json(raw))
    require(parent.get(S3,{}).get("blob")==S3_BLOB and
            current.get(S3)==parent.get(S3),"PRIOR_S3_CONTRACT_DRIFT")
    require(not git(root,"diff","--name-only",PARENT,"HEAD","--","content").stdout.strip(),
            "ORIGINAL_CONTENT_MODIFIED")
    s3=strict_json((root/S3).read_bytes())
    require(s3.get("sourceHead170")==SOURCE and
            s3.get("parentHead181")=="81eea4a7a43338ee974a6f10628c60a1e2f8f651",
            "PRIOR_S3_IDENTITY_DRIFT")
    successors={}
    for row in s3["cumulativeSourceBlobs"]:
        path=safe_path(row["path"])
        oid=row["sourceGitBlobSha"]
        require(path not in successors and old.get(path,{}).get("blob")==oid and
                parent.get(path,{}).get("blob")==oid and
                current.get(path,{}).get("blob")==oid,
                "V5_S3_SUCCESSOR_PIN_DRIFT:"+path)
        successors[path]=oid
    require(len(successors)==9,"EXPECTED_NINE_V5_FILES")
    branch={}
    for item in THREE:
        path=item["path"]
        old_pin,current_pin,commit=item["historicalBlob"],item["currentBlob"],item["introducingCommit"]
        require(old.get(path,{}).get("blob")==old_pin,
                "HISTORIC_BASELINE_BRANCH_BLOB_DRIFT:"+path)
        require(parent.get(path,{}).get("blob")==current_pin and
                current.get(path,{}).get("blob")==current_pin,
                "CURRENT_BRANCH_BLOB_DRIFT:"+path)
        require(git(root,"merge-base","--is-ancestor",commit,"HEAD",check=False).returncode==0,
                "BRANCH_COMMIT_NOT_ANCESTOR:"+path)
        actual=git(root,"rev-parse",commit+":"+path).stdout.decode().strip()
        require(actual==current_pin,"INTRODUCING_COMMIT_BLOB_DRIFT:"+path)
        branch[path]=current_pin
    require(len(branch)==3 and not set(branch)&set(successors),
            "LINEAGE_OVERLAPS_V5_SOURCES")
    manifests={}
    all_sha={}
    for spec in ORIGINS:
        path=spec["path"]
        require(current.get(path)==parent.get(path),"LEGACY_MANIFEST_CHANGED:"+path)
        data=(root/path).read_bytes()
        require(blob_bytes(data)==current[path]["blob"],"LEGACY_MANIFEST_WORKTREE_DRIFT")
        source=strict_json(data)
        rows=source["files"]
        require(isinstance(rows,list) and len(rows)==spec["total"],
                "LEGACY_MANIFEST_COUNT_DRIFT:"+path)
        counts,unknown,hashes=historical_counts(rows,current,successors,branch,root)
        require(not unknown,"STILL_UNCLASSIFIED:"+repr(unknown))
        for k in ("historical","v5Successor","branchLineage","unclassified"):
            require(counts[k]==spec[k],"EXPECTED_LINEAGE_COUNT_DRIFT:"+path+":"+k)
        for oid,sha in hashes.items():
            require(oid not in all_sha or all_sha[oid]==sha,"HISTORICAL_SHA256_CONFLICT")
            all_sha[oid]=sha
        manifests[spec["label"]]={"total":len(rows),**counts}
    # Verify every historical SHA256 from actual Git objects using one batch process.
    proc=subprocess.Popen(["git","-C",str(root),"cat-file","--batch"],
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        for oid,sha in sorted(all_sha.items()):
            proc.stdin.write((oid+"\n").encode("ascii"))
            proc.stdin.flush()
            h=proc.stdout.readline().decode("ascii").strip().split(" ")
            require(len(h)==3 and h[0]==oid and h[1]=="blob","CAT_FILE_BATCH_HEADER_DRIFT")
            n=int(h[2])
            require(0<=n<=50_000_000,"OVERSIZED_HISTORICAL_OBJECT")
            data=proc.stdout.read(n)
            require(len(data)==n and proc.stdout.read(1)==b"\n",
                    "TRUNCATED_CAT_FILE_BLOB")
            require(hashlib.sha256(data).hexdigest()==sha,
                    "HISTORICAL_SHA256_MISMATCH:"+oid)
    finally:
        if proc.stdin:
            proc.stdin.close()
        if proc.stdout:
            proc.stdout.close()
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=10)
        if proc.stderr:
            proc.stderr.close()
    return {"status":"PASS_SCOPED_V5_S4_LINEAGE_CLASSIFIED_LEGACY_VALIDATORS_HOLD",
            "head":git(root,"rev-parse","HEAD").stdout.decode().strip(),
            "parent182":PARENT,"historicSource170":SOURCE,
            "threeBranchLineageOrigins":[{"path":x["path"],"commit":x["introducingCommit"],
                                          "blob":x["currentBlob"]} for x in THREE],
            "nineV5SourceFiles":len(successors),"nonV5BranchFiles":len(branch),
            "historicalGitBlobsSHA256Verified":len(all_sha),"legacyManifests":manifests,
            "legacyValidators":"HOLD_NOT_RERUN_OR_REPLACED",
            "fullFeatureIntegration":"NOT_VERIFIED",
            "authority":{"rights":"UNKNOWN","canonical":"HOLD",
                         "publication":"HOLD","publishable":False},
            "githubActions":"HOLD_ACTIONS_QUOTA"}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    args=ap.parse_args()
    root=args.repo.resolve(strict=True)
    out=args.out.resolve()
    require(not out.exists() and not out.is_relative_to(root),
            "OUTPUT_MUST_BE_NEW_AND_OUTSIDE_REPO")
    try:
        res,code=verify(root),0
    except (ValueError,OSError,KeyError,TypeError,UnicodeError) as exc:
        res,code={"status":"HOLD","error":type(exc).__name__+":"+str(exc),
                  "legacyValidators":"HOLD"},2
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(res,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"status":res["status"],"out":str(out),
                      "manifests":res.get("legacyManifests"),
                      "error":res.get("error")},ensure_ascii=False),flush=True)
    return code

if __name__=="__main__":
    raise SystemExit(main())
