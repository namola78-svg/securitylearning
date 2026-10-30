#!/usr/bin/env python3
"""Read-only, fail-closed static inventory of 24 source-pinned Actions YAML files.

Lexical inspection is deliberately strict to the approved workflow format.
It is NOT a YAML evaluator, vulnerability scan, workflow runner or authorization
to merge/enable/run Actions. Any unfamiliar construct is HOLD for human review.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

PARENT="59dd16701ac54397ddc9ca3f29d4819669d47fa8"
MAIN="3d8985622cd61150a8f735eef23e7a58a9a49a4c"
MANIFEST="ontology/integration-audit-v1/v5-s10-actions-static-risk.json"
DOC="ontology/integration-audit-v1/V5_S10_ACTIONS_WORKFLOW_STATIC_HOLD.ko.md"
SCRIPT="scripts/verify_v5_s10_workflow_static.py"
TEST="tests/test_v5_s10_workflow_static.py"
CHANGED={MANIFEST,DOC,SCRIPT,TEST}
TOTALS={"workflows":24,"pullRequestEvents":24,"withoutPRPathFilter":3,
        "withPRPathFilter":21,"manualDispatch":2,"hostedJobs":26,
        "readOnlyContentsTopLevel":24,"workflowsWithNonSHAActionRefs":1,
        "nonSHAActionOccurrences":2,"explicitSecretsReferences":0,
        "topLevelWritePermissionScopes":0}
FLAGS={
 "broadPRTriggerPaths":[
  ".github/workflows/scheduling-navigation-integration.yml",
  ".github/workflows/seven-package-companions.yml",
  ".github/workflows/six-package-sql-integration.yml"],
 "manualDispatchPaths":[
  ".github/workflows/c02-navigation-overlay.yml",
  ".github/workflows/eight-package-c02-validation.yml"],
 "nonSHAPinnedActionPath":".github/workflows/c02-navigation-overlay.yml",
 "nonSHAPinnedActionRef":"actions/checkout@v4",
 "nonSHAPinnedActionOccurrences":2}
LIMITS={
 "workflowRuntimeBehavior":"NOT_EXECUTED",
 "workflowTransitiveActionSafety":"NOT_VERIFIED",
 "workflowReferencedScriptsSafety":"NOT_FULLY_REVIEWED",
 "untrustedPRCodeExposure":"REQUIRES_SECURITY_REVIEW",
 "externalPackageAndRegistrySupplyChain":"REQUIRES_REVIEW",
 "githubActionsQuota":"EXHAUSTED_NO_RUN",
 "newWorkflowAuthorization":"HOLD","mainMerge":"HOLD",
 "publication":"HOLD","rightsStatus":"UNKNOWN",
 "canonicalAuthority":"HOLD","publishable":False,"githubWrites":0}

def require(ok,code):
    if not ok:
        raise ValueError(code)

def strict_json(raw):
    def unique(pairs):
        obj={}
        for key,value in pairs:
            require(key not in obj,"DUPLICATE_JSON_KEY")
            obj[key]=value
        return obj
    obj=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,
                   parse_constant=lambda v: (_ for _ in ()).throw(ValueError("NONFINITE_JSON")))
    require(isinstance(obj,dict),"MANIFEST_JSON_NOT_OBJECT")
    return obj

def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()

def git(root,*args,checked=True):
    p=subprocess.run(["git","-C",str(root),*args],
                     stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=False)
    if checked:
        require(p.returncode==0,"GIT_ERROR:"+repr(args[:2])+":"+
                p.stderr.decode("utf-8",errors="replace")[-160:])
    return p

def validate_contract(m):
    require(set(m)=={"format","version","stage","baseHead192",
                     "mainObservedSnapshot","workflows","expectedTotals",
                     "specificFlags","expectedChangedPaths","limits"},
            "CONTRACT_UNEXPECTED_FIELDS")
    require(m["format"]=="securitylearning.v5-s10-actions-static-risk-inventory"
            and type(m["version"]) is int and m["version"]==1
            and m["stage"]=="READ_ONLY_STATIC_YAML_SOURCE_AUDIT_NO_CI_OR_RELEASE_APPROVAL"
            and m["baseHead192"]==PARENT
            and m["mainObservedSnapshot"]==MAIN,
            "CONTRACT_IDENTITY_OR_PARENT_DRIFT")
    require(m["expectedTotals"]==TOTALS,"COUNTS_OR_RISK_UNDERREPORT")
    require(m["specificFlags"]==FLAGS,"TRIGGER_OR_UNPINNED_ACTION_HIDDEN")
    require(m["expectedChangedPaths"]==sorted(CHANGED),"NEW_SOURCE_SCOPE_WIDENED")
    require(m["limits"]==LIMITS,"CI_OR_APPROVAL_ESCALATION")
    rows=m["workflows"]
    require(isinstance(rows,list) and len(rows)==24,"WORKFLOW_COUNT_DRIFT")
    paths=[row.get("path") if isinstance(row,dict) else None for row in rows]
    require(paths==sorted(set(paths)) and all(isinstance(x,str)
            and x.startswith(".github/workflows/") and x.endswith((".yml",".yaml"))
            and ".." not in x and "\\" not in x for x in paths),
            "WORKFLOW_PATH_SCOPE_DRIFT")
    for row in rows:
        require(set(row)=={"path","gitBlobSha","pullRequest","pathsFiltered",
                          "manualDispatch","jobCount","nonSHAActionRefs"}
                and re.fullmatch(r"[a-f0-9]{40}",row["gitBlobSha"]) is not None
                and row["pullRequest"] is True
                and type(row["pathsFiltered"]) is bool
                and type(row["manualDispatch"]) is bool
                and type(row["jobCount"]) is int and row["jobCount"]>=1
                and type(row["nonSHAActionRefs"]) is int
                and row["nonSHAActionRefs"]>=0,
                "WORKFLOW_ROW_INVALID")
    require(sum(r["jobCount"] for r in rows)==TOTALS["hostedJobs"]
            and sum(r["manualDispatch"] for r in rows)==TOTALS["manualDispatch"]
            and sum(not r["pathsFiltered"] for r in rows)==TOTALS["withoutPRPathFilter"]
            and sum(r["nonSHAActionRefs"] for r in rows)==TOTALS["nonSHAActionOccurrences"],
            "WORKFLOW_ROW_COUNTS_DRIFT")

def parse_workflow(raw):
    text=raw.decode("utf-8")
    require("\x00" not in text and "\r" not in text,
            "WORKFLOW_TEXT_FORMAT_DRIFT")
    lines=text.splitlines()
    def block(key):
        tops=[i for i,l in enumerate(lines) if l==key+":"]
        require(len(tops)==1,"WORKFLOW_TOP_LEVEL_BLOCK_MISSING_OR_DUPLICATED:"+key)
        start=tops[0]+1
        end=next((j for j in range(start,len(lines))
                  if re.fullmatch(r"[a-zA-Z][a-zA-Z_-]*:",lines[j])),len(lines))
        return lines[start:end]
    ons=block("on")
    permissions=block("permissions")
    jobs_block=block("jobs")
    events=[re.fullmatch(r"  ([a-z_]+):(?:\s*#.*)?",x).group(1)
            for x in ons if re.fullmatch(r"  ([a-z_]+):(?:\s*#.*)?",x)]
    require(len(events)==len(set(events)) and "pull_request" in events
            and set(events)<={"pull_request","workflow_dispatch"},
            "UNREVIEWED_EVENT_TRIGGER")
    require(sum(x.strip()=="permissions:" for x in lines)==1,
            "JOB_LEVEL_OR_UNREVIEWED_PERMISSIONS")
    perms=[x.strip() for x in permissions if x.strip() and not x.lstrip().startswith("#")]
    require(perms==["contents: read"],"EXPLICIT_TOKEN_PERMISSION_SCOPE_CHANGED")
    paths_filter=any(re.match(r"^    paths:\s*$",x) for x in ons)
    jobs=[re.fullmatch(r"  ([\w-]+):\s*$",x).group(1)
          for x in jobs_block if re.fullmatch(r"  ([\w-]+):\s*$",x)]
    require(len(jobs)==len(set(jobs)) and len(jobs)>0,"JOB_SCOPE_DRIFT")
    runners=[x.strip()[len("runs-on:"):].strip() for x in jobs_block
             if re.match(r"^\s+runs-on:\s*",x)]
    require(len(runners)==len(jobs) and
            all(x in ("ubuntu-24.04","ubuntu-latest") for x in runners),
            "RUNNER_CHANGED_OR_SELF_HOSTED")
    require(sum(bool(re.match(r"^\s+timeout-minutes:\s*\d+\s*$",x))
                for x in jobs_block)==len(jobs),
            "JOB_TIMEOUT_MISSING")
    refs=re.findall(r"(?m)^\s*(?:-\s*)?uses:\s*([^\s#]+)",text)
    require(len(refs)>0,"NO_ACTION_REFS")
    # Only first-party actions are observed. A new marketplace action needs review.
    require(all(x.startswith("actions/") for x in refs),
            "NONFIRSTPARTY_ACTION_REF_NOT_REVIEWED")
    unhashed=[x for x in refs if not re.search(r"@[0-9a-f]{40}\Z",x)]
    require(not re.search(r"\$\{\{\s*secrets(?:\.|\[)",text),
            "EXPLICIT_SECRET_USE_NOT_REVIEWED")
    require(not re.search(r"(?im)^\s*(?:git\s+push|gh\s+pr\s+merge|gh\s+workflow\s+run|"
                          r"curl\s+.*--request\s+POST)\b",text),
            "OBVIOUS_REMOTE_MUTATION_COMMAND")
    return {"pullRequest":True,
            "pathsFiltered":paths_filter,
            "manualDispatch":"workflow_dispatch" in events,
            "jobCount":len(jobs),"nonSHAActionRefs":len(unhashed),
            "unhashedActions":unhashed,"runners":runners,
            "jobNames":jobs}

def verify(root):
    root=root.resolve(strict=True)
    head=git(root,"rev-parse","HEAD").stdout.decode().strip()
    require(head!=PARENT and
            git(root,"merge-base","--is-ancestor",PARENT,head,checked=False).returncode==0,
            "NOT_A_DESCENDANT_OF_PR192")
    require(not git(root,"status","--porcelain","--untracked-files=no").stdout.strip(),
            "WORKTREE_NOT_CLEAN")
    changed={x.decode("utf-8") for x in
             git(root,"diff","--name-only","-z",PARENT,head).stdout.split(b"\0") if x}
    require(changed==CHANGED,"S10_CHANGED_PATH_SCOPE_DRIFT")
    manifest=(root/MANIFEST).read_bytes()
    require(blob(manifest)==git(root,"rev-parse","HEAD:"+MANIFEST).stdout.decode().strip(),
            "MANIFEST_NOT_GIT_BYTE_EQUAL")
    m=strict_json(manifest)
    validate_contract(m)
    old_workflows=git(root,"ls-tree","-r","-z",MAIN,"--",".github/workflows").stdout
    parent=git(root,"ls-tree","-r","-z",PARENT,"--",".github/workflows").stdout
    current=git(root,"ls-tree","-r","-z",head,"--",".github/workflows").stdout
    require(not old_workflows and parent==current,
            "PR191_OR_MODERN_WORKFLOWS_CHANGED")
    observed=[]
    for row in m["workflows"]:
        path=row["path"]
        candidate=git(root,"show",head+":"+path).stdout
        require(blob(candidate)==row["gitBlobSha"] and
                (root/path).read_bytes()==candidate,
                "WORKFLOW_GIT_OR_WORKTREE_BLOB_DRIFT:"+path)
        data=parse_workflow(candidate)
        for key in ("pullRequest","pathsFiltered","manualDispatch","jobCount","nonSHAActionRefs"):
            require(data[key]==row[key],"WORKFLOW_OBSERVED_METADATA_DRIFT:"+path+":"+key)
        if data["unhashedActions"]:
            require(path==FLAGS["nonSHAPinnedActionPath"]
                    and data["unhashedActions"]==[
                        FLAGS["nonSHAPinnedActionRef"]]*2,
                    "NEW_UNPINNED_ACTION_REF")
        observed.append({"path":path,"gitBlobSha":row["gitBlobSha"],**data})
    require([x["path"] for x in observed if not x["pathsFiltered"]]==FLAGS["broadPRTriggerPaths"],
            "BROAD_PR_TRIGGER_SCOPE_DRIFT")
    require([x["path"] for x in observed if x["manualDispatch"]]==FLAGS["manualDispatchPaths"],
            "MANUAL_DISPATCH_SCOPE_DRIFT")
    require(sum(x["jobCount"] for x in observed)==26
            and len(observed)==24,"JOB_COUNT_MISMATCH")
    require(not git(root,"diff","--name-only",PARENT,head,"--","content","web",".github").stdout.strip(),
            "S10_RUNTIME_CONTENT_WORKFLOW_CHANGED")
    return {"status":"PASS_SCOPED_V5_S10_WORKFLOW_STATIC_INVENTORY_MERGE_HOLD",
            "head":head,"parent":PARENT,"workflows":len(observed),
            "jobs":sum(x["jobCount"] for x in observed),
            "pathUnfiltered":[x["path"] for x in observed if not x["pathsFiltered"]],
            "manualDispatch":[x["path"] for x in observed if x["manualDispatch"]],
            "unpinnedActionRefs":[{"path":x["path"],"refs":x["unhashedActions"]}
                                  for x in observed if x["unhashedActions"]],
            "readOnlyContents":24,"workflowExecution":"NOT_RUN",
            "sourceOfRisk":"STATIC_FILE_CONTENT_ONLY_NOT_CALLED_SCRIPT_DEPENDENCIES",
            "mainMerge":"HOLD","rightsStatus":"UNKNOWN",
            "canonicalAuthority":"HOLD","publication":"HOLD",
            "publishable":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    root=a.repo.resolve(strict=True)
    out=a.out.resolve()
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
