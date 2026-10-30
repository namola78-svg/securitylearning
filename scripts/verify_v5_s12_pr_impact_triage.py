#!/usr/bin/env python3
"""Fail-closed, read-only risk inventory for four Actions YAMLs and 996 content paths.

No GitHub Actions execution, source YAML edits, rights, merge or release approval.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

PARENT="26bdee951e723ec97848423dcd9754318a14e7b1"
MAIN="3d8985622cd61150a8f735eef23e7a58a9a49a4c"
MANIFEST="ontology/integration-audit-v1/v5-s12-pr-impact-content-triage.json"
DOC="ontology/integration-audit-v1/V5_S12_PR_IMPACT_CONTENT_TRIAGE_HOLD.ko.md"
SCRIPT="scripts/verify_v5_s12_pr_impact_triage.py"
TEST="tests/test_v5_s12_pr_impact_triage.py"
ADDITIONS={MANIFEST,DOC,SCRIPT,TEST}
GROUPS={"top-level-other":55,"bridges":23,"drafts":316,"evidence":12,
        "integrations":98,"reused":13,"reviews":54,"validation/other":33,
        "validation/evidence":392}
EXPECTED_CONTENT={"count":996,"deleted":0,"modified":0,
                  "classification":GROUPS,
                  "status":"RIGHTS_AND_ORIGINAL_SOURCES_NOT_REVIEWED"}
PRIORITY=[
 {"path":".github/workflows/scheduling-navigation-integration.yml",
  "gitBlobSha":"0b80bd0c22d8adccd52c5aac334468dd0173c246",
  "observation":"UNFILTERED_PR",
  "legacyTest":"test_seven_package_companion_integration.py","timeoutMinutes":10},
 {"path":".github/workflows/seven-package-companions.yml",
  "gitBlobSha":"4afb8408d6c267f39896cccb116ab68569f31500",
  "observation":"UNFILTERED_PR",
  "legacyTest":"test_seven_package_companion_integration.py","timeoutMinutes":10},
 {"path":".github/workflows/six-package-sql-integration.yml",
  "gitBlobSha":"df5a9565a3ea2a26d24effeaa099161f461e8809",
  "observation":"UNFILTERED_PR",
  "legacyTest":"test_six_package_sql_integration.py","timeoutMinutes":10},
 {"path":".github/workflows/c02-navigation-overlay.yml",
  "gitBlobSha":"228667eab4bca565ff62c2c5ae129e044ee313ac",
  "observation":"NON_SHA_PINNED_CHECKOUT_TWICE",
  "legacyTest":None,"timeoutMinutes":10}
]
POLICY={"changeStrategy":"PROPOSAL_ONLY_NO_YAML_CHANGES",
        "prFilterPolicy":"EXACT_DIRECT_AND_TRANSITIVE_DEPENDENCIES_REQUIRE_REVIEW",
        "actionPinPolicy":"EXACT_CHECKOUT_V4_COMMIT_MUST_BE_VERIFIED_BEFORE_PROPOSAL_ACCEPTED",
        "legacyCI":"HISTORICAL_FIXTURE_AND_MODERN_SUCCESSOR_TESTS_MUST_REMAIN_SEPARATE",
        "newAutomatedPRExecution":"HOLD_QUOTA_EXHAUSTED"}
HOLDS={"workflowChanges":"AWAIT_EXPLICIT_APPROVAL",
       "rightsStatus":"UNKNOWN","contentPublication":"HOLD",
       "canonicalAuthority":"HOLD","mainMerge":"HOLD",
       "remoteCI":"HOLD_QUOTA_EXHAUSTED","release":"HOLD",
       "learnersEvidenceWrites":0,"workflowRuns":0}

def require(ok,code):
    if not ok:
        raise ValueError(code)

def unique_json(data):
    def pairs(items):
        d={}
        for key,val in items:
            require(key not in d,"DUPLICATE_JSON_KEY")
            d[key]=val
        return d
    return json.loads(data.decode("utf-8"),object_pairs_hook=pairs,
        parse_constant=lambda x: (_ for _ in ()).throw(ValueError("NONFINITE_JSON")))

def blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()

def git(root,*args,check=True):
    p=subprocess.run(["git","-C",str(root),*args],
                     stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=False)
    if check:
        require(p.returncode==0,"GIT_ERROR:"+repr(args[:3])+":"+
                p.stderr.decode("utf-8",errors="replace")[-180:])
    return p

def validate_contract(obj):
    require(isinstance(obj,dict) and set(obj)=={
        "format","version","scope","mainSnapshot","parentHead194",
        "contentNew","priorityWorkflows","workflowProposal",
        "requiredGates","expectedAddedPaths"},"CONTRACT_FIELDS_DRIFT")
    require(obj["format"]=="securitylearning.v5-s12-pr-impact-content-rights-triage"
            and type(obj["version"]) is int and obj["version"]==1
            and obj["scope"]=="SOURCE_ONLY_HOLD_NO_ACTIONS_OR_CONTENT_RIGHTS_APPROVAL"
            and obj["mainSnapshot"]==MAIN and obj["parentHead194"]==PARENT,
            "CONTRACT_PARENT_OR_SCOPE_DRIFT")
    require(obj["contentNew"]==EXPECTED_CONTENT,"CONTENT_COUNTS_OR_RIGHTS_DRIFT")
    require(obj["priorityWorkflows"]==PRIORITY,"PRIORITY_WORKFLOW_BLOB_OR_RISK_DRIFT")
    require(obj["workflowProposal"]==POLICY,"WORKFLOW_REMEDIATION_AUTHORITY_DRIFT")
    require(obj["requiredGates"]==HOLDS,"GATE_APPROVAL_ESCALATION")
    require(obj["expectedAddedPaths"]==sorted(ADDITIONS),"CHANGED_FILES_SCOPE_DRIFT")

def parse_tree_files(data):
    result={}
    for chunk in data.split(b"\0"):
        if not chunk:
            continue
        require(b"\t" in chunk,"INVALID_TREE_RECORD")
        attrs,path_bytes=chunk.split(b"\t",1)
        metadata=attrs.decode("ascii").split(" ")
        require(len(metadata)==3,"INVALID_TREE_MODE")
        mode,kind,sha=metadata
        path=path_bytes.decode("utf-8")
        require(path and path not in result
                and path.startswith("content/")
                and chr(92) not in path
                and all(piece not in ("",".","..") for piece in path.split("/"))
                and kind=="blob" and mode in ("100644","100755")
                and re.fullmatch("[0-9a-f]{40}",sha) is not None,
                "UNEXPECTED_OR_UNSAFE_CONTENT_GIT_ENTRY")
        result[path]=(mode,sha)
    return result

def category(path):
    if path.startswith("content/validation/evidence/"):return "validation/evidence"
    for prefix,result in (
        ("content/validation/","validation/other"),
        ("content/drafts/","drafts"),
        ("content/reviews/","reviews"),
        ("content/integrations/","integrations"),
        ("content/bridges/","bridges"),
        ("content/reused/","reused"),
        ("content/evidence/","evidence")):
        if path.startswith(prefix):
            return result
    return "top-level-other"

def compare_content(main,candidate):
    delta={"added":0,"modified":0,"deleted":0}
    groups={key:0 for key in GROUPS}
    for path in sorted(set(main)|set(candidate)):
        before=main.get(path)
        now=candidate.get(path)
        if before==now:
            continue
        action="added" if before is None else "deleted" if now is None else "modified"
        delta[action]+=1
        if action=="added":
            groups[category(path)]+=1
    require(delta=={"added":996,"modified":0,"deleted":0}
            and groups==GROUPS,"UNEXPECTED_CONTENT_DIFF_OR_GROUPS")
    return {"totalNew":delta["added"],"byPathClass":groups}

def static_risk_observation(raw,entry):
    data=raw.decode("utf-8")
    require("\x00" not in data and "\r" not in data,
            "UNEXPECTED_WORKFLOW_TEXT_ENCODING")
    # This parser is intentionally a conservative source observation, not a YAML evaluator.
    require(re.search(r"(?m)^on:\s*$",data) is not None
            and re.search(r"(?m)^  pull_request:\s*$",data) is not None,
            "EXPECTED_PULL_REQUEST_TRIGGER_MISSING")
    require("permissions:\n  contents: read" in data,
            "EXPLICIT_READ_PERMISSION_CHANGED")
    require(re.search(r"(?m)^    timeout-minutes: 10\s*$",data) is not None,
            "TEN_MINUTE_DECLARED_TIMEOUT_CHANGED")
    section=data.split("on:\n",1)[1].split("permissions:\n",1)[0]
    filtered=bool(re.search(r"(?m)^    paths:\s*$",section))
    if entry["observation"]=="UNFILTERED_PR":
        require(not filtered,"UNFILTERED_WORKFLOW_CHANGED")
        require(entry["legacyTest"] is not None and
                entry["legacyTest"] in data,
                "HISTORIC_BASELINE_TEST_REFERENCE_REMOVED")
        require(data.count("actions/checkout@v4")==0,
                "NEW_NONPINNED_ACTION_REFERENCE")
    else:
        require(filtered and entry["legacyTest"] is None
                and data.count("uses: actions/checkout@v4")==2,
                "C02_UNPINNED_CHECKOUT_OR_FILTER_DRIFT")
    return {"path":entry["path"],"pathsFiltered":filtered,
            "nonShaCheckoutV4Occurrences":data.count("uses: actions/checkout@v4"),
            "legacyTestReference":entry["legacyTest"],
            "declaredTimeoutMinutes":10}

def verify(root):
    root=root.resolve(strict=True)
    head=git(root,"rev-parse","HEAD").stdout.decode().strip()
    require(head!=PARENT and
            git(root,"merge-base","--is-ancestor",PARENT,head,check=False).returncode==0,
            "NOT_S12_DESCENDANT")
    require(git(root,"status","--porcelain","--untracked-files=no").stdout==b"",
            "TRACKED_WORKTREE_DIRTY")
    changed={x.decode("utf-8") for x in
        git(root,"diff","--name-only","-z",PARENT,head).stdout.split(b"\0") if x}
    require(changed==ADDITIONS,"S12_UNEXPECTED_CHANGED_PATHS")
    raw=(root/MANIFEST).read_bytes()
    require(blob(raw)==git(root,"rev-parse","HEAD:"+MANIFEST).stdout.decode().strip(),
            "S12_MANIFEST_BYTES_CHANGED")
    contract=unique_json(raw)
    validate_contract(contract)
    require(git(root,"merge-base","--is-ancestor",MAIN,PARENT,check=False).returncode==0,
            "MAIN_SNAPSHOT_NOT_ANCESTOR")
    old=parse_tree_files(git(root,"ls-tree","-r","-z",MAIN,"--","content/").stdout)
    parent=parse_tree_files(git(root,"ls-tree","-r","-z",PARENT,"--","content/").stdout)
    new=parse_tree_files(git(root,"ls-tree","-r","-z",head,"--","content/").stdout)
    require(parent==new,"S12_CONTENT_CHANGED")
    content_result=compare_content(old,parent)
    workflow_result=[]
    for entry in PRIORITY:
        path=entry["path"]
        source=git(root,"show",PARENT+":"+path).stdout
        current=git(root,"show",head+":"+path).stdout
        require(blob(source)==entry["gitBlobSha"] and current==source
                and (root/path).is_file()
                and (root/path).read_bytes()==source,
                "HIGH_IMPACT_WORKFLOW_BLOB_DRIFT:"+path)
        workflow_result.append(static_risk_observation(source,entry))
    require(git(root,"status","--porcelain","--untracked-files=no").stdout==b"",
            "GIT_WORKTREE_MUTATED_DURING_AUDIT")
    return {"status":"PASS_SCOPED_V5_S12_PR_IMPACT_CONTENT_TRIAGE_HOLD",
            "head":head,"parent194":PARENT,
            "newContentInventory":content_result,
            "priorityWorkflows":workflow_result,
            "workflowRuns":0,
            "workflowSafety":"NOT_FULLY_REVIEWED",
            "contentRights":"UNKNOWN","canonicalAuthority":"HOLD",
            "mainMerge":"HOLD","publication":"HOLD",
            "recommendation":"REVIEW_PROPOSAL_BEFORE_ANY_WORKFLOW_EDIT"}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo",required=True,type=Path)
    ap.add_argument("--out",required=True,type=Path)
    args=ap.parse_args()
    root=args.repo.resolve(strict=True)
    out=args.out.resolve()
    require(not out.exists() and not out.is_relative_to(root),
            "OUTPUT_MUST_BE_NEW_AND_OUTSIDE_REPO")
    try:
        result,rc=verify(root),0
    except (ValueError,OSError,KeyError,TypeError,UnicodeError) as exc:
        result,rc={"status":"HOLD","error":type(exc).__name__+":"+str(exc)},2
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"status":result["status"],"error":result.get("error"),
                      "out":str(out)},ensure_ascii=False),flush=True)
    return rc

if __name__=="__main__":
    raise SystemExit(main())
