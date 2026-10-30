#!/usr/bin/env python3
"""Read-only S13: verify frozen legacy manifest dependency closure and v4 ref record.

No workflow edit, trigger, merge, external tag lookup or rights approval.
"""
from __future__ import annotations
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess

PARENT="ad63bb7320fbcb47bfa9cc4a4ce1d6b916a1695d"
MAIN="3d8985622cd61150a8f735eef23e7a58a9a49a4c"
MANIFEST="ontology/integration-audit-v1/v5-s13-workflow-dependency.json"
DOC="ontology/integration-audit-v1/V5_S13_WORKFLOW_DEPENDENCY_AND_CHECKOUT_REF_HOLD.ko.md"
SCRIPT="scripts/verify_v5_s13_workflow_dependency.py"
TEST="tests/test_v5_s13_workflow_dependency.py"
ADDITIONS={MANIFEST,DOC,SCRIPT,TEST}
ORIGINS=[
 ("content/integrations/scheduling-navigation-20261027/inputs.json",
  "0da401bf6720f73c4b41af0894c1434b2eca17ca",1230,
  {".github":17,"content":955,"ontology":13,"scripts":28,
   "tests":36,"web":152,"other":29}),
 ("content/integrations/seven-package-companions-20261026/inputs.json",
  "ff9a60c7c0d6c90114116f33320d3a40e1adbd55",1179,
  {".github":15,"content":910,"ontology":13,"scripts":26,
   "tests":34,"web":152,"other":29}),
 ("content/integrations/six-package-sql-20261026/inputs.json",
  "abf1106736831e1c3986515cc987959cdd60d65b",1080,
  {".github":11,"content":823,"ontology":13,"scripts":22,
   "tests":30,"web":152,"other":29})
]
WORKFLOWS=[
 (".github/workflows/scheduling-navigation-integration.yml",
  "0b80bd0c22d8adccd52c5aac334468dd0173c246",True),
 (".github/workflows/seven-package-companions.yml",
  "4afb8408d6c267f39896cccb116ab68569f31500",True),
 (".github/workflows/six-package-sql-integration.yml",
  "df5a9565a3ea2a26d24effeaa099161f461e8809",True),
 (".github/workflows/c02-navigation-overlay.yml",
  "228667eab4bca565ff62c2c5ae129e044ee313ac",False)
]
PREFIXES=[".github/workflows/","ci-evidence/","content/","diagnostics/",
          "ontology/","scripts/","tests/","web/"]
CHAIN=["scripts/scheduling_navigation_integration.py",
       "scripts/seven_package_companion_integration.py",
       "scripts/six_package_sql_integration.py"]
CHECKOUT={
 "repository":"actions/checkout","ref":"refs/tags/v4",
 "observedCommit":"11d5960a326750d5838078e36cf38b85af677262",
 "type":"commit","commitAuthorDate":"2026-07-16T19:43:47Z",
 "observedCommitMessage":"backport fixes to releases-v4 (#2524)",
 "officialRefUrl":"https://api.github.com/repos/actions/checkout/git/ref/tags/v4",
 "officialCommitUrl":"https://api.github.com/repos/actions/checkout/commits/11d5960a326750d5838078e36cf38b85af677262",
 "tagMutable":True,"compatibility":"NOT_RUN",
 "actualYamlPin":"actions/checkout@v4","occurrences":2
}
REL={"schedulingContainsSeven":True,"schedulingContainsSix":True,
     "sevenContainsSix":True,"unionCount":1230,"intersectionAllThree":1080}
GUIDANCE={
 "proposedPathFilter":"REQUIRES_SEPARATE_MODERN_LEGACY_CI_DESIGN",
 "frozenPinsCoveredByConservativeSelectors":"TO_VERIFY",
 "futureDynamicDependencies":"NOT_EXHAUSTIVELY_PROVEN",
 "historicalValidatorsInModernTree":"HOLD",
 "modernSuccessorGate":"SEPARATE_SCOPED_PASS_PRIOR_HEAD",
 "workflowSourceEdits":"NONE","workflowsExecuted":0,
 "githubActionsQuota":"HOLD_EXHAUSTED","rightsStatus":"UNKNOWN",
 "canonicalAuthority":"HOLD","publication":"HOLD","mainMerge":"HOLD"
}

def require(ok,why):
    if not ok:raise ValueError(why)

def json_strict(raw):
    def pairs(rows):
        obj={}
        for key,value in rows:
            require(key not in obj,"DUPLICATE_JSON_KEY")
            obj[key]=value
        return obj
    return json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,
         parse_constant=lambda v:(_ for _ in ()).throw(ValueError("NONFINITE_JSON")))

def git(root,*args,checked=True):
    proc=subprocess.run(["git","-C",str(root),*args],
          stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=False)
    if checked:
        require(proc.returncode==0,"GIT_ERROR:"+repr(args[:2])+":"+
             proc.stderr.decode("utf-8",errors="replace")[-140:])
    return proc.stdout if checked else proc

def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()

def category(path):
    for name in (".github","content","ontology","scripts","tests","web"):
        if path.startswith(name+"/"):return name
    return "other"

def validate_contract(m):
    require(isinstance(m,dict) and set(m)=={"format","version","stage",
        "parentHead195","mainSnapshot","historicalInputManifests",
        "expectedRelations","rootOtherPins","priorityWorkflowRefs",
        "importChain","conservativeCoveragePrefixes","extraCheckoutIntegrityFile",
        "upstreamCheckoutV4","guidance","expectedChangedPaths"},
        "CONTRACT_FIELDS_DRIFT")
    require(m["format"]=="securitylearning.v5-s13-workflow-dependency-and-upstream-action-ref"
            and type(m["version"]) is int and m["version"]==1
            and m["stage"]=="SOURCE_DEPENDENCY_BOUNDARY_ONLY_NO_CI_EDITS_OR_APPROVAL"
            and m["parentHead195"]==PARENT and m["mainSnapshot"]==MAIN,
            "IDENTITY_OR_PARENT_DRIFT")
    expected=[{"path":p,"gitBlobSha":sha,"pins":count,"pathsByCategory":dist}
              for p,sha,count,dist in ORIGINS]
    require(m["historicalInputManifests"]==expected,"PINNED_INPUT_MANIFEST_METADATA_DRIFT")
    require(m["expectedRelations"]==REL,"SUBSET_OR_PIN_COUNTS_DRIFT")
    require(m["priorityWorkflowRefs"]==
       [{"path":p,"gitBlobSha":sha,"noPRFilter":without}
        for p,sha,without in WORKFLOWS],"WORKFLOW_REF_DRIFT")
    require(m["importChain"]==CHAIN,"IMPORT_CHAIN_DRIFT")
    require(m["conservativeCoveragePrefixes"]==PREFIXES
            and m["extraCheckoutIntegrityFile"]==".gitattributes",
            "COVERAGE_POLICY_DRIFT")
    other=m["rootOtherPins"]
    require(isinstance(other,list) and len(other)==29
            and other==sorted(set(other))
            and all(isinstance(p,str) and p and "/" not in p
                    for p in other[:23])
            and all(isinstance(p,str) and not p.startswith("/")
                    and ".." not in p and chr(92) not in p
                    for p in other),"ROOT_OTHER_PINS_SCOPE_DRIFT")
    require(m["upstreamCheckoutV4"]==CHECKOUT,
            "UPSTREAM_ACTION_TAG_OBSERVATION_DRIFT")
    require(m["guidance"]==GUIDANCE,"UNAUTHORIZED_CI_OR_RIGHTS_APPROVAL")
    require(m["expectedChangedPaths"]==sorted(ADDITIONS),"S13_CHANGED_FILE_SCOPE_DRIFT")

def imported_local_modules(py_source):
    tree=ast.parse(py_source)
    modules=set()
    for node in ast.walk(tree):
        if isinstance(node,ast.Import):
            for alias in node.names:
                modules.add(alias.name.split(".")[0])
        elif isinstance(node,ast.ImportFrom) and node.module:
            modules.add(node.module.split(".")[0])
    return modules

def path_covered(path,root_other):
    return path in root_other or path==".gitattributes" or any(
        path.startswith(prefix) for prefix in PREFIXES)

def verify(root):
    root=root.resolve(strict=True)
    head=git(root,"rev-parse","HEAD").decode().strip()
    require(head!=PARENT and
        git(root,"merge-base","--is-ancestor",PARENT,head,checked=False).returncode==0,
        "INCORRECT_S13_PARENT")
    require(not git(root,"status","--porcelain","--untracked-files=no").strip(),
            "TRACKED_WORKTREE_DIRTY")
    paths={p.decode("utf-8") for p in git(root,"diff","--name-only","-z",
        PARENT,head).split(b"\0") if p}
    require(paths==ADDITIONS,"S13_EXTRA_SOURCE_EDIT")
    manifest=(root/MANIFEST).read_bytes()
    require(blob(manifest)==git(root,"rev-parse","HEAD:"+MANIFEST).decode().strip(),
            "MANIFEST_WORKTREE_BYTE_DRIFT")
    m=json_strict(manifest)
    validate_contract(m)
    all_pins=[]
    by_manifest=[]
    for p,sha,n,expected_dist in ORIGINS:
        source=git(root,"show",PARENT+":"+p)
        require(blob(source)==sha and (root/p).read_bytes()==source,
                "HISTORICAL_MANIFEST_SOURCE_DRIFT:"+p)
        rows=json_strict(source)["files"]
        require(isinstance(rows,list) and len(rows)==n,"PIN_COUNT_DRIFT:"+p)
        pins=[row["path"] for row in rows]
        require(len(set(pins))==n,"DUPLICATE_HISTORICAL_PATH")
        distribution={k:0 for k in expected_dist}
        for path in pins:
            require(isinstance(path,str) and path and not path.startswith("/")
                    and chr(92) not in path and all(x not in ("",".","..")
                       for x in path.split("/")),"UNSAFE_PINNED_INPUT_PATH")
            distribution[category(path)]+=1
        require(distribution==expected_dist,"PIN_CATEGORY_DISTRIBUTION_DRIFT:"+p)
        by_manifest.append(set(pins))
        all_pins.extend(pins)
    scheduling,seven,six=by_manifest
    require(seven<=scheduling and six<=seven
            and len(set(all_pins))==1230
            and len(scheduling&seven&six)==1080,"NESTED_SOURCE_COVERAGE_DRIFT")
    other=sorted(p for p in scheduling if category(p)=="other")
    require(other==m["rootOtherPins"],"ROOT_OTHER_PINS_REAL_SOURCE_DRIFT")
    for path in scheduling:
        require(path_covered(path,other),"CONSERVATIVE_FILTER_MISSES_PIN:"+path)
    modules=[]
    for p in CHAIN:
        before=git(root,"show",PARENT+":"+p)
        require(before==(root/p).read_bytes(),"IMPORT_SOURCE_BYTES_CHANGED:"+p)
        modules.append(imported_local_modules(before.decode("utf-8")))
    require("seven_package_companion_integration" in modules[0] and
            "six_package_sql_integration" in modules[1] and
            "six_package_navigation" in modules[2],
            "DIRECT_SOURCE_IMPORT_CHAIN_DRIFT")
    for path,sha,unfiltered in WORKFLOWS:
        raw=git(root,"show",PARENT+":"+path)
        require(blob(raw)==sha and raw==(root/path).read_bytes(),
                "WORKFLOW_SOURCE_BLOB_CHANGED:"+path)
        content=raw.decode("utf-8")
        require(re.search(r"(?m)^  pull_request:$",content) is not None,
                "EXPECTED_PR_EVENT_MISSING")
        block=content.split("on:\n",1)[1].split("permissions:\n",1)[0]
        has_filter=bool(re.search(r"(?m)^    paths:$",block))
        require(has_filter!=unfiltered,"PR_FILTER_CLASSIFICATION_CHANGED")
        if unfiltered:
            require(content.count("actions/checkout@v4")==0,
                    "NEW_UNPINNED_ACTION_NOT_REVIEWED")
        else:
            require(content.count("uses: actions/checkout@v4")==2,
                    "UPSTREAM_ACTION_REF_COUNT_DRIFT")
    require(not git(root,"status","--porcelain","--untracked-files=no").strip(),
            "GIT_WORKTREE_CHANGED_DURING_AUDIT")
    return {"status":"PASS_SCOPED_V5_S13_DEPENDENCY_AND_UPSTREAM_REF_AUDIT_MERGE_HOLD",
        "head":head,"parent195":PARENT,
        "historicPinCounts":[len(s) for s in by_manifest],
        "nestedUnion":len(scheduling),
        "rootOtherPaths":len(other),
        "conservativeCoverageOfFrozenPins":True,
        "modernLegacyGate":"HOLD","workflowChanges":0,
        "checkoutV4TagObservedGitCommit":CHECKOUT["observedCommit"],
        "checkoutTagLiveRevalidatedByLocalScript":False,
        "checkoutRuntimeCompatibility":"NOT_RUN",
        "workflowRuns":0,"mainMerge":"HOLD","rights":"UNKNOWN",
        "canonical":"HOLD","publication":"HOLD"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    repo=a.repo.resolve(strict=True)
    out=a.out.resolve()
    require(not out.exists() and not out.is_relative_to(repo),
            "OUTPUT_MUST_BE_NEW_OUTSIDE_WORKTREE")
    try:
        result,rc=verify(repo),0
    except (ValueError,KeyError,TypeError,UnicodeError,OSError,SyntaxError) as e:
        result,rc={"status":"HOLD","error":type(e).__name__+":"+str(e)},2
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"status":result["status"],"error":result.get("error"),
          "out":str(out)},ensure_ascii=False),flush=True)
    return rc

if __name__=="__main__":
    raise SystemExit(main())
