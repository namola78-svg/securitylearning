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
S11_PARENT="dce8a518558d9719c230e6ddf95a1e413041b57a"
S11_MANIFEST="ontology/integration-audit-v1/v5-s11-workflow-baseline.json"
S11_DOC="ontology/integration-audit-v1/V5_S11_WORKFLOW_BASELINE_PRESERVATION_HOLD.ko.md"
S11_TEST="tests/test_v5_s11_workflow_baseline.py"
S11_CHANGED={SCRIPT,S11_MANIFEST,S11_DOC,S11_TEST}
ORIGINAL_S10_GATE_BLOB="f6f9dbb8cf86f6bb021e0487f0f77c51a0a372a9"
ORIGINAL_S10_MANIFEST_BLOB="9b616dd0a25614c34b4561ad23f57b1c38ee5195"
MAIN_BASELINE=[
 {"path":".github/workflows/pr-ci.yml",
  "gitBlobSha":"6144fadaf740de3023934b8da5ca1399b8e5b41a"},
 {"path":".github/workflows/pr10-evidence-archive.yml",
  "gitBlobSha":"369678497b9883d554b95a190c800c1a1c427d08"}
]
S11_COUNTS={"originalExisting":2,"newAudited":24,
            "parentWorkflowTotal":26,"currentWorkflowTotal":26}
S11_EVIDENCE={"ps34Contract18":"PASS_18_OF_18",
              "ps34StaticAudit":"HOLD_PR191_OR_MODERN_WORKFLOWS_CHANGED",
              "newWindows":"NOT_RUN","newDocker":"NOT_RUN",
              "remoteCI":"HOLD_QUOTA_EXHAUSTED",
              "workflowRuntime":"NOT_EXECUTED"}
S11_HOLDS={"mainMerge":"HOLD","workflowActivation":"HOLD","rights":"UNKNOWN",
           "canonicalAuthority":"HOLD","publication":"HOLD","publishable":False,
           "sourceWorkflowWrites":0,"sourceContentWrites":0}

def validate_s11_contract(o):
    require(set(o)=={"format","version","stage","parentHead193","mainSnapshot",
                     "originalS10Source","baselineWorkflows","counts",
                     "changeScope","evidence","holds"},
            "S11_UNEXPECTED_CONTRACT_FIELDS")
    require(o["format"]=="securitylearning.v5-s11-original-plus-new-actions-tree-audit"
            and type(o["version"]) is int and o["version"]==1
            and o["stage"]=="FIX_S10_FALSE_EMPTY_MAIN_ASSUMPTION_NO_WORKFLOW_EXECUTION"
            and o["parentHead193"]==S11_PARENT and o["mainSnapshot"]==MAIN,
            "S11_IDENTITY_DRIFT")
    require(o["originalS10Source"]=={"gateGitBlob":ORIGINAL_S10_GATE_BLOB,
            "manifestGitBlob":ORIGINAL_S10_MANIFEST_BLOB},"S11_SOURCE_REF_DRIFT")
    require(o["baselineWorkflows"]==MAIN_BASELINE,"S11_ORIGINAL_WORKFLOW_BLOB_DRIFT")
    require(o["counts"]==S11_COUNTS,"S11_COUNT_SCOPE_DRIFT")
    require(o["changeScope"]==sorted(S11_CHANGED),"S11_CHANGED_SCOPE_DRIFT")
    require(o["evidence"]==S11_EVIDENCE,"S11_FALSE_TEST_CLAIM")
    require(o["holds"]==S11_HOLDS,"S11_APPROVAL_ESCALATION")

def parse_workflow_tree(raw):
    """Parse exact 'git ls-tree -r -z <rev> -- .github/workflows' blob records."""
    result={}
    for chunk in raw.split(b"\0"):
        if not chunk:
            continue
        require(b"\t" in chunk,"S11_INVALID_TREE_ENTRY")
        attrs,raw_path=chunk.split(b"\t",1)
        components=attrs.decode("ascii").split(" ")
        require(len(components)==3,"S11_INVALID_TREE_ATTRIBUTES")
        mode,kind,sha=components
        path=raw_path.decode("utf-8")
        require(mode=="100644" and kind=="blob" and
                re.fullmatch(r"[0-9a-f]{40}",sha) is not None and
                path.startswith(".github/workflows/") and
                chr(92) not in path and ".." not in path and
                path not in result,"S11_WORKFLOW_TREE_ENTRY_INVALID")
        result[path]=sha
    return result

def compare_workflow_tree_lineage(old_raw,parent_raw,current_raw,extra_rows):
    old=parse_workflow_tree(old_raw)
    parent=parse_workflow_tree(parent_raw)
    current=parse_workflow_tree(current_raw)
    required_old={r["path"]:r["gitBlobSha"] for r in MAIN_BASELINE}
    require(old==required_old,"S11_MAIN_TWO_ORIGINAL_WORKFLOWS_DRIFT")
    new={r["path"]:r["gitBlobSha"] for r in extra_rows}
    require(len(new)==24 and not set(new)&set(old),
            "S11_NEW_WORKFLOWS_COUNT_OR_OVERLAP")
    expected={**old,**new}
    require(parent==expected,"S11_PARENT_26_WORKFLOW_BLOBS_DRIFT")
    require(current==parent,"S11_CANDIDATE_WORKFLOW_BLOBS_CHANGED")
    return {"originalExisting":len(old),"newAudited":len(new),
            "parentWorkflowTotal":len(parent),
            "currentWorkflowTotal":len(current)}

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
    require(head!=S11_PARENT and
            git(root,"merge-base","--is-ancestor",S11_PARENT,head,checked=False).returncode==0,
            "S11_PARENT_NOT_ANCESTOR")
    baseline_changes={x.decode("utf-8") for x in
        git(root,"diff","--name-only","-z",PARENT,S11_PARENT).stdout.split(b"\0") if x}
    require(baseline_changes==CHANGED,"S10_ORIGINAL_CHANGED_SCOPE_DRIFT")
    changed={x.decode("utf-8") for x in
             git(root,"diff","--name-only","-z",S11_PARENT,head).stdout.split(b"\0") if x}
    require(changed==S11_CHANGED,"S11_CHANGED_PATH_SCOPE_DRIFT")
    source_gate=git(root,"show",S11_PARENT+":"+SCRIPT).stdout
    require(blob(source_gate)==ORIGINAL_S10_GATE_BLOB,
            "S11_ORIGINAL_GATE_BLOB_CHANGED")
    require(git(root,"rev-parse",S11_PARENT+":"+MANIFEST).stdout.decode().strip()
            ==ORIGINAL_S10_MANIFEST_BLOB,
            "S11_ORIGINAL_MANIFEST_BLOB_CHANGED")
    source_s11=(root/S11_MANIFEST).read_bytes()
    require(blob(source_s11)==git(root,"rev-parse","HEAD:"+S11_MANIFEST).stdout.decode().strip(),
            "S11_MANIFEST_CHECKOUT_BYTES_DRIFT")
    validate_s11_contract(strict_json(source_s11))
    manifest=(root/MANIFEST).read_bytes()
    require(blob(manifest)==git(root,"rev-parse","HEAD:"+MANIFEST).stdout.decode().strip(),
            "MANIFEST_NOT_GIT_BYTE_EQUAL")
    m=strict_json(manifest)
    validate_contract(m)
    old_workflows=git(root,"ls-tree","-r","-z",MAIN,"--",".github/workflows").stdout
    parent=git(root,"ls-tree","-r","-z",PARENT,"--",".github/workflows").stdout
    current=git(root,"ls-tree","-r","-z",head,"--",".github/workflows").stdout
    workflow_lineage=compare_workflow_tree_lineage(
        old_workflows,parent,current,m["workflows"])
    require(workflow_lineage==S11_COUNTS,"S11_WORKFLOW_COUNTS_DRIFT")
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
            "head":head,"parent":PARENT,"parent193":S11_PARENT,
            "historicalWorkflowsPreserved":workflow_lineage["originalExisting"],
            "allCurrentWorkflows":workflow_lineage["currentWorkflowTotal"],
            "workflows":len(observed),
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
