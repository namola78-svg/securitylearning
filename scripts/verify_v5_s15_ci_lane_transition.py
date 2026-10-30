#!/usr/bin/env python3
"""Validate S15 CI migration *design*, not execute historical or modern tests.

Checks immutable V5 evidence origins, three unsafe unfiltered workflow YAML
blobs, and strict independent lane/aggregation policy. No Actions execution.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

PARENT="e7968dc7630e6245a1c2db5222c4b201e7558222"
S14_MANIFEST=("ontology/integration-audit-v1/v5-s14-dual-lane-evidence.json",
              "48be4d7830c3170f46bfee668e08cc4818d73e2b")
S14_GATE=("scripts/verify_v5_s14_dual_lane_evidence.py",
          "01b64540893f052c49f2686950a9580970495be9")
MODERN_GATE=("scripts/verify_v5_s6_successor_integrations.py",
             "9c34086fbcf74e752db4d97e7055e95bc84890ea")
MANIFEST="ontology/integration-audit-v1/v5-s15-ci-lane-transition.json"
DOC="ontology/integration-audit-v1/V5_S15_DUAL_LANE_CI_TRANSITION_HOLD.ko.md"
SCRIPT="scripts/verify_v5_s15_ci_lane_transition.py"
TEST="tests/test_v5_s15_ci_lane_transition.py"
ADDITIONS={MANIFEST,DOC,SCRIPT,TEST}
HIST="1c6f84f51cd5cb8824fdec9338a34c4619191dfc"
MODERN="9d87e62d0fe34930c0831962e25e153299e2c835"
WORKFLOWS=[
 (".github/workflows/scheduling-navigation-integration.yml",
  "0b80bd0c22d8adccd52c5aac334468dd0173c246"),
 (".github/workflows/seven-package-companions.yml",
  "4afb8408d6c267f39896cccb116ab68569f31500"),
 (".github/workflows/six-package-sql-integration.yml",
  "df5a9565a3ea2a26d24effeaa099161f461e8809")
]
HIST_GROUPS={"test_seven_package_companion_integration.py":18,
             "test_six_package_sql_integration.py":21}
MODERN_GROUPS={"s7-exact-markdown-regressions":14,
               "s6-successor-model-tests":16,
               "s4-source-lineage-tests":14,
               "s2-review-serialization-tests":7,
               "s1-source-pin-tests":12}
GATES={"sourcePinChanges":0,"workflowYamlChanges":0,"githubActionsRuns":0,
       "githubActionsQuota":"EXHAUSTED_HOLD","mainMerge":"HOLD",
       "canonicalAuthority":"HOLD","rightsStatus":"UNKNOWN",
       "publication":"HOLD","deployment":"HOLD","publishable":False}
MIGRATION_ORDER=[
 "PRESERVE_EXISTING_THREE_WORKFLOW_BLOBS",
 "REPRODUCE_HISTORICAL_FIXTURE_RUNNER_OFFLINE",
 "PROVE_MODERN_GATE_CURRENT_HEAD",
 "CREATE_DUAL_LANE_DRY_RUN_CONTRACT",
 "AUDIT_TRIGGER_PATHS_AND_ACTION_PIN",
 "APPROVAL_BEFORE_WORKFLOW_YAML_EDIT",
 "REMOTE_CI_AFTER_QUOTA_RESTORED_AND_EXPLICIT_AUTHORIZATION"]
OUTPUT_HIST=["head","fixture_manifest_sha256","original_blob_count",
             "harness_origin_head","test_cases","test_log_sha256",
             "exit_code","isolation_declaration","pass_status"]
OUTPUT_MODERN=["candidate_head","platform","source_tree_git_sha",
               "successor_gate_json_sha256","test_log_sha256",
               "test_cases","exit_code","pass_status"]

def require(ok,code):
    if not ok:
        raise ValueError(code)

def strict_json(data):
    def pairs(items):
        obj={}
        for key,val in items:
            require(key not in obj,"DUPLICATE_JSON_KEY")
            obj[key]=val
        return obj
    obj=json.loads(data.decode("utf-8"),object_pairs_hook=pairs,
        parse_constant=lambda v: (_ for _ in ()).throw(ValueError("NONFINITE_JSON")))
    require(isinstance(obj,dict),"TOP_LEVEL_JSON_NOT_OBJECT")
    return obj

def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()

def git(root,*args,checked=True):
    proc=subprocess.run(["git","-C",str(root),*args],
        stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=False)
    if checked:
        require(proc.returncode==0,"GIT_COMMAND_FAILED:"+repr(args[:3])+":"+
            proc.stderr.decode("utf-8",errors="replace")[-150:])
        return proc.stdout
    return proc

def validate_contract(m):
    require(set(m)=={"format","version","stage","parentHead197",
                     "referenceS14","oldWorkflows","lanes","aggregation",
                     "workflowMigration","gates","expectedAddedPaths"},
            "S15_CONTRACT_FIELDS_DRIFT")
    require(m["format"]=="securitylearning.v5-s15-ci-lane-transition-plan"
            and type(m["version"]) is int and m["version"]==1
            and m["stage"]=="NON_EXECUTABLE_DUAL_LANE_CI_DESIGN_NO_ACTIONS_CHANGE"
            and m["parentHead197"]==PARENT,"S15_PARENT_OR_AUTHORITY_DRIFT")
    require(m["referenceS14"]=={
        "manifest":S14_MANIFEST[0],"manifestGitBlob":S14_MANIFEST[1],
        "verifier":S14_GATE[0],"verifierGitBlob":S14_GATE[1]},
        "S14_EVIDENCE_SOURCE_OR_HEAD_DRIFT")
    require(m["oldWorkflows"]==[
        {"path":p,"gitBlobSha":sha,
         "currentTrigger":"PULL_REQUEST_UNFILTERED","change":"HOLD"}
        for p,sha in WORKFLOWS],"LEGACY_WORKFLOW_OR_TRIGGER_AUTHORITY_DRIFT")
    require(m["gates"]==GATES,"CI_OR_RIGHTS_APPROVAL_ESCALATION")
    require(m["expectedAddedPaths"]==sorted(ADDITIONS),"UNEXPECTED_ADDITIONAL_SOURCE_FILES")
    lanes=m["lanes"]
    require(set(lanes)=={"historical","modern"},"LANE_COUNT_OR_KIND_DRIFT")
    historical=lanes["historical"]
    modern=lanes["modern"]
    require(set(historical)=={
       "identity","priorEvidenceHead","sourceBlobs","fixtureHarnessOrigin",
       "executionPlan","runtimeEntry","testGroups","priorResult",
       "priorEvidence","outputContract","onMissingEvidence",
       "mustNotTestModernTreeLegacyEntrypoints","rightsStatus"
       },"HISTORICAL_SCHEMA_DRIFT")
    require(historical=={
       "identity":"HISTORICAL_ISOLATED_FIXTURE","priorEvidenceHead":HIST,
       "sourceBlobs":"SEVEN_1179_UNION_SIX_1080",
       "fixtureHarnessOrigin":"PR185_NOT_FULL_HISTORIC_COMMIT",
       "executionPlan":"PROVISION_ORIGINAL_BLOBS_IN_EPHEMERAL_ISOLATED_WORKTREE_THEN_RUN_PRESERVED_TESTS",
       "runtimeEntry":"NOT_YET_PORTABLE_WORKFLOW_RUNNER","testGroups":HIST_GROUPS,
       "priorResult":"PASS_SCOPED_HISTORICAL_INPUT_FIXTURE_BASELINE_REPLAY",
       "priorEvidence":"PS27_S14_RECONCILED","outputContract":OUTPUT_HIST,
       "onMissingEvidence":"HOLD","mustNotTestModernTreeLegacyEntrypoints":True,
       "rightsStatus":"UNKNOWN"},"HISTORICAL_TEST_HARNESS_OR_PROVENANCE_DRIFT")
    require(modern=={
       "identity":"MODERN_SUCCESSOR_CURRENT_TREE",
       "priorEvidenceHead":MODERN,
       "executionPlan":"BUILD_AND_COMPARE_SOURCE_CURRENT_BYTES_WITH_SEPARATE_SUCCESSOR_GATE",
       "runtimeEntry":MODERN_GATE[0],"runtimeEntryGitBlob":MODERN_GATE[1],
       "runtimeFlags":["--repo","--out"],"testGroups":MODERN_GROUPS,
       "totalCasesPerPlatform":63,
       "priorWindows":"PS30_PASS_SCOPE_ONLY","priorLinux":"PS31_PASS_SCOPE_ONLY",
       "outputContract":OUTPUT_MODERN,
       "onMissingEvidence":"HOLD","historicalValidatorStatus":"HOLD_4_ERRORS_PRESERVED",
       "rightsStatus":"UNKNOWN"},"MODERN_SUCCESSOR_SCOPE_OR_APPROVAL_DRIFT")
    require(sum(HIST_GROUPS.values())==39 and sum(MODERN_GROUPS.values())==63,
            "TEST_SUITE_COUNT_DRIFT")
    require(m["aggregation"]=={
       "condition":"BOTH_FRESH_LANES_RECORDED_AND_SAME_CANDIDATE_INTEGRATION_CONTEXT",
       "historicalInputSourceMayBeOlder":True,
       "historicalHarnessIdentityMustBeExplicit":True,
       "candidateHeadMustMatchModernSource":True,
       "previousPS27PS30PS31NotFreshRunEvidence":True,
       "allowedTestOutcome":["HOLD","DESIGN_SIMULATION_ONLY"],
       "noPromotionToCI":True,"missingOrConflictingLane":"HOLD",
       "postApprovalTarget":"READ_ONLY_CI_ONLY_AFTER_QUOTA_AND_SECURITY_REVIEW"},
       "AGGREGATE_LANE_IDENTITY_OR_CI_ESCALATION")
    require(m["workflowMigration"]=={
       "strategy":"STAGED_NEW_CI_PROPOSAL_ONLY","stepOrder":MIGRATION_ORDER,
       "unsafeIfOnlyPathFiltersChanged":True,
       "pathFilters":"DEFERRED_TRANSITIVE_INPUT_REVIEW",
       "checkoutV4TagCandidate":"11d5960a326750d5838078e36cf38b85af677262",
       "checkoutRuntimeVerification":"NOT_RUN",
       "tokenPermissions":"CONTENTS_READ_ONLY_PROPOSAL",
       "secrets":"NONE_PROPOSAL","runnerBudget":"NOT_MEASURED",
       "releaseAuthority":"HOLD"},"WORKFLOW_MIGRATION_AUTHORIZATION_ESCALATION")

def simulate_proposed_aggregation(receipts,candidate_head):
    """Synthetic DESIGN ONLY. Never reports success for actual CI execution."""
    require(isinstance(receipts,dict) and set(receipts)=={"historical","modern"},
            "MISSING_LANE")
    require(isinstance(candidate_head,str) and
            re.fullmatch("[0-9a-f]{40}",candidate_head) is not None,
            "INVALID_CANDIDATE_SHA")
    old=receipts["historical"]
    new=receipts["modern"]
    require(isinstance(old,dict) and isinstance(new,dict),"INVALID_LANE_RECEIPT")
    if (old.get("identity")!="HISTORICAL_ISOLATED_FIXTURE"
        or old.get("sourceHead")!=HIST
        or old.get("harnessOrigin")!="PR185_NOT_FULL_HISTORIC_COMMIT"
        or old.get("testCases")!=39
        or old.get("exitCode")!=0
        or old.get("status")!="SCOPED_PASS"
        or new.get("identity")!="MODERN_SUCCESSOR_CURRENT_TREE"
        or new.get("candidateHead")!=candidate_head
        or new.get("testCases")!=63
        or new.get("exitCode")!=0
        or new.get("status")!="SCOPED_PASS"
        or new.get("originalLegacyValidators")!="HOLD_4_ERRORS_PRESERVED"):
        return {"status":"HOLD","reason":"MISMATCHED_LANE_EVIDENCE",
                "remoteCI":"NOT_RUN","mainMerge":"HOLD"}
    return {"status":"DESIGN_SIMULATION_ONLY","reason":"SYNTHETIC_RECEIPTS_NOT_EXECUTED",
            "historicSourceHead":HIST,"modernCandidateHead":candidate_head,
            "remoteCI":"NOT_RUN","mainMerge":"HOLD"}

def verify(root):
    root=root.resolve(strict=True)
    head=git(root,"rev-parse","HEAD").decode().strip()
    require(head!=PARENT and git(root,"merge-base","--is-ancestor",
        PARENT,head,checked=False).returncode==0,"S15_WRONG_BASE")
    require(git(root,"status","--porcelain","--untracked-files=no")==b"",
            "TRACKED_FILES_MUTATED")
    diff={p.decode("utf-8") for p in
          git(root,"diff","--name-only","-z",PARENT,head).split(b"\0") if p}
    require(diff==ADDITIONS,"S15_CHANGED_FILE_SCOPE_EXCEEDED")
    raw=(root/MANIFEST).read_bytes()
    require(blob(raw)==git(root,"rev-parse","HEAD:"+MANIFEST).decode().strip(),
            "S15_MANIFEST_GIT_BLOB_DRIFT")
    manifest=strict_json(raw)
    validate_contract(manifest)
    for path,sha in (S14_MANIFEST,S14_GATE,MODERN_GATE,*WORKFLOWS):
        original=git(root,"show",PARENT+":"+path)
        current=git(root,"show",head+":"+path)
        require(blob(original)==sha and original==current
                and original==(root/path).read_bytes(),
                "SOURCE_BLOB_OR_YAML_CHANGED:"+path)
    for path,_ in WORKFLOWS:
        data=(root/path).read_text(encoding="utf-8")
        require(re.search(r"(?m)^  pull_request:\s*$",data) is not None
            and re.search(r"(?m)^    paths:\s*$",data) is None
            and "permissions:\n  contents: read" in data,
            "PR_TRIGGER_OR_PERMISSIONS_DRIFT:"+path)
    require(not git(root,"diff","--name-only",PARENT,head,
                    "--","content",".github","web").strip(),
            "ORIGINAL_WORKFLOW_CONTENT_OR_WEB_CHANGED")
    require(git(root,"status","--porcelain","--untracked-files=no")==b"",
            "SOURCE_MUTATED_DURING_STATIC_REVIEW")
    return {"status":"PASS_SCOPED_V5_S15_DUAL_LANE_CI_DESIGN_CONTRACT_MERGE_HOLD",
            "head":head,"parent197":PARENT,
            "laneCounts":{"historical":39,"modernPerPlatform":63},
            "priorResultsAreNotFresh":True,"dualLaneCIImplemented":False,
            "workflowYamlEdited":False,"workflowRuns":0,
            "historicalModernTreeValidators":"HOLD_4_ERRORS_PRESERVED",
            "remoteCI":"NOT_RUN_QUOTA_EXHAUSTED",
            "mainMerge":"HOLD","rightsStatus":"UNKNOWN",
            "canonicalAuthority":"HOLD","publication":"HOLD"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    root=args.repo.resolve(strict=True)
    out=args.out.resolve()
    require(not out.exists() and not out.is_relative_to(root),
            "OUTPUT_NOT_NEW_OUTSIDE_REPO")
    try:
        result,code=verify(root),0
    except (ValueError,OSError,UnicodeError,KeyError,TypeError) as exc:
        result,code={"status":"HOLD","error":type(exc).__name__+":"+str(exc),
                     "remoteCI":"NOT_RUN","mainMerge":"HOLD"},2
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"status":result["status"],"error":result.get("error"),
           "out":str(out)},ensure_ascii=False),flush=True)
    return code

if __name__=="__main__":
    raise SystemExit(main())
