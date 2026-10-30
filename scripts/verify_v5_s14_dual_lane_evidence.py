#!/usr/bin/env python3
"""Reconcile PREVIOUSLY OBSERVED separate historic/modern local CI lane evidence.

Reads user-local PS27, PS30 and PS31 reports, original test logs and generated
result JSON; never executes a test/workflow. A PASS does not mean modern legacy
validate() passed nor that Actions/rights/main/deploy are approved.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

PARENT="6318368f88ec092a8ded292b88c45020c0ed2f9c"
HIST="1c6f84f51cd5cb8824fdec9338a34c4619191dfc"
MODERN="9d87e62d0fe34930c0831962e25e153299e2c835"
MANIFEST="ontology/integration-audit-v1/v5-s14-dual-lane-evidence.json"
DOC="ontology/integration-audit-v1/V5_S14_DUAL_LANE_CI_EVIDENCE_HOLD.ko.md"
SCRIPT="scripts/verify_v5_s14_dual_lane_evidence.py"
TEST="tests/test_v5_s14_dual_lane_evidence.py"
CHANGED={MANIFEST,DOC,SCRIPT,TEST}
HIST_GROUPS={"seven-package":18,"six-package-sql":21}
WIN_GROUPS={"s7-windows-markdown-contract":14,"s6-new-contract-and-modern-model":16,
            "s4-lineage-contract":14,"s2-exact-review":7,"s1-input-path-contract":12}
DOCKER_GROUPS={"s7-exact-three-row-contract":14,"s6-modern-contract-and-model":16,
               "s4-lineage-contract":14,"s2-review-exact":7,"s1-input-path-contract":12}
HIST_STATUS="PASS_SCOPED_HISTORICAL_INPUT_FIXTURE_BASELINE_REPLAY"
WIN_STATUS="PASS_SCOPED_LOCAL_WINDOWS_V5_S7_PORTABLE_MODERN_LEGACY_HOLD"
DOCKER_STATUS="PASS_SCOPED_LOCAL_DOCKER_V5_S7_PORTABLE_MODERN_LEGACY_HOLD"
GATE_STATUS="PASS_SCOPED_V5_S6_MODERN_SUCCESSOR_INTEGRATION_LEGACY_HOLD"
IMAGE="sha256:d26e94155264f7f4aef653c7ab336f117ca11e98e1a76b1f632d8972c1d876c8"
EXPECTED_AUTHORITY={
 "legacyValidatorsModernTree":"HOLD_FOUR_PRIOR_ERRORS",
 "historicalFixtureIsFullHistoricCommit":False,
 "modernAndLegacyHeadsDifferent":True,
 "remoteActions":"NOT_RUN_QUOTA_EXHAUSTED",
 "workflowYAMLChanges":0,"contentSourceEdits":0,"rightsStatus":"UNKNOWN",
 "canonicalAuthority":"HOLD","publication":"HOLD","publishable":False,
 "mainMerge":"HOLD","deployment":"HOLD","evidenceRecomputeOnly":True
}

def require(ok,code):
    if not ok:
        raise ValueError(code)

def strict_json(data):
    def pairs(rows):
        value={}
        for key,item in rows:
            require(key not in value,"DUPLICATE_JSON_KEY")
            value[key]=item
        return value
    return json.loads(data.decode("utf-8-sig"),object_pairs_hook=pairs,
        parse_constant=lambda value: (_ for _ in ()).throw(ValueError("NONFINITE_JSON")))

def load(path):
    require(path.is_file() and not path.is_symlink(),"REPORT_MISSING_OR_SYMLINK:"+str(path))
    return strict_json(path.read_bytes())

def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def oid(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()

def git(root,*args,checked=True):
    p=subprocess.run(["git","-C",str(root),*args],
       stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=False)
    if checked:
        require(p.returncode==0,"GIT_ERROR:"+repr(args[:2])+":"+
                p.stderr.decode("utf-8",errors="replace")[-180:])
    return p if not checked else p.stdout

def require_file_inside(runroot,path):
    p=Path(path)
    require(p.is_absolute(),"ABSOLUTE_EVIDENCE_FILE_REQUIRED")
    actual=p.resolve(strict=True)
    require(actual.is_relative_to(runroot) and actual.is_file() and not p.is_symlink(),
            "EVIDENCE_OUTSIDE_RUNROOT_OR_SYMLINK:"+str(p))
    return actual

def verify_hash_log(runroot,name,expected):
    path=require_file_inside(runroot,name)
    require(isinstance(expected,str) and len(expected)==64 and
            sha256(path)==expected.lower(),"EVIDENCE_LOG_SHA256_DRIFT:"+path.name)
    return path

def validate_contract(m):
    require(isinstance(m,dict) and set(m)=={"format","version","stage",
            "parentHead196","lanes","authority","expectedChangedPaths"},
            "SOURCE_CONTRACT_FIELDS_DRIFT")
    require(m["format"]=="securitylearning.v5-s14-independent-ci-lane-evidence-gate"
            and type(m["version"]) is int and m["version"]==1
            and m["stage"]=="READ_ONLY_EXISTING_EVIDENCE_RECONCILIATION_NO_WORKFLOW_EXECUTION"
            and m["parentHead196"]==PARENT,"SOURCE_CONTRACT_PARENT_DRIFT")
    require(m["authority"]==EXPECTED_AUTHORITY,"AUTHORITY_OR_CI_ESCALATION")
    require(m["expectedChangedPaths"]==sorted(CHANGED),"CHANGED_SOURCE_SCOPE_DRIFT")
    lanes=m["lanes"]
    require(set(lanes)=={"historical","modernWindows","modernDocker"},
            "LANE_IDENTITY_DRIFT")
    h,w,d=lanes["historical"],lanes["modernWindows"],lanes["modernDocker"]
    require(h=={"testHead":HIST,"execution":"PS27",
         "result":HIST_STATUS,"fixtureResult":"PASS_SCOPED_HISTORICAL_INPUT_FIXTURE_CONSTRUCTED",
         "sourceScope":"HISTORICAL_MANIFEST_BLOBS_WITH_PR185_TEST_HARNESS_NOT_FULL_OLD_COMMIT",
         "uniqueHistoricalPaths":1179,"manifestCounts":{"seven":1179,"six":1080},
         "groupTests":HIST_GROUPS,"totalCases":39},"HISTORICAL_LANE_CONTRACT_DRIFT")
    require(w=={"testHead":MODERN,"execution":"PS30","result":WIN_STATUS,
          "sourceScope":"MODERN_SUCCESSOR_REVIEW_FROM_PR189",
          "groupTests":WIN_GROUPS,"totalCases":63,
          "gateResult":GATE_STATUS},"MODERN_WINDOWS_LANE_CONTRACT_DRIFT")
    require(d=={"testHead":MODERN,"execution":"PS31","result":DOCKER_STATUS,
          "sourceScope":"MODERN_SUCCESSOR_REVIEW_FROM_PR189",
          "groupTests":DOCKER_GROUPS,"totalCases":63,
          "gateResult":GATE_STATUS,"imageId":IMAGE},"MODERN_DOCKER_LANE_CONTRACT_DRIFT")

def check_git_source(root):
    root=root.resolve(strict=True)
    head=git(root,"rev-parse","HEAD").decode().strip()
    require(head!=PARENT and
            git(root,"merge-base","--is-ancestor",PARENT,head,checked=False).returncode==0,
            "S14_NOT_PARENT_DESCENDANT")
    require(not git(root,"status","--porcelain","--untracked-files=no").strip(),
            "REPOSITORY_TRACKED_DIRTY")
    delta={p.decode("utf-8") for p in
        git(root,"diff","--name-only","-z",PARENT,head).split(b"\0") if p}
    require(delta==CHANGED,"UNEXPECTED_SOURCE_FILES")
    raw=(root/MANIFEST).read_bytes()
    require(oid(raw)==git(root,"rev-parse","HEAD:"+MANIFEST).decode().strip(),
            "MANIFEST_WORKTREE_DRIFT")
    m=strict_json(raw)
    validate_contract(m)
    for lane in (HIST,MODERN):
        require(git(root,"merge-base","--is-ancestor",lane,PARENT,
                    checked=False).returncode==0,"EVIDENCE_HEAD_NOT_ANCESTOR:"+lane)
    require(not git(root,"diff","--name-only",PARENT,head,"--","content",".github",
                    "web","scripts/seven_package_companion_integration.py",
                    "scripts/six_package_sql_integration.py").strip(),
            "ORIGINAL_VALIDATOR_OR_WORKFLOW_CHANGED")
    return head

def check_historical(summary_path):
    base=summary_path.parent.resolve(strict=True)
    s=load(summary_path)
    require(s.get("status")==HIST_STATUS and s.get("sourceHead")==HIST,
            "HISTORICAL_STATUS_OR_HEAD_MISMATCH")
    require(s.get("historicalUniquePaths")==1179
            and s.get("historicalManifestRepinned") is False
            and s.get("originalCheckoutMutated") is False
            and s.get("currentSuccessorIntegrationVerified") is False,
            "HISTORICAL_EVIDENCE_SCOPE_INFLATED")
    groups=s.get("legacyTestGroups")
    require(isinstance(groups,list) and len(groups)==2,"LEGACY_GROUP_COUNT_DRIFT")
    names=set()
    for row in groups:
        name=row.get("name")
        require(name in HIST_GROUPS and name not in names,
                "LEGACY_GROUP_IDENTITY_DRIFT")
        names.add(name)
        require(row.get("passed") is True and type(row.get("exitCode")) is int
                and row["exitCode"]==0 and row.get("expectedTests")==HIST_GROUPS[name]
                and row.get("actualTests")==HIST_GROUPS[name],
                "LEGACY_GROUP_PASS_COUNT_DRIFT:"+name)
        logfile=verify_hash_log(base,row.get("log"),row.get("logSha256"))
        text=logfile.read_text(encoding="utf-8-sig",errors="replace")
        require(f"Ran {HIST_GROUPS[name]} tests" in text and
                any(line.strip()=="OK" for line in text.splitlines()),
                "LEGACY_UNITTEST_LOG_BODY_NOT_PASS:"+name)
    require(names==set(HIST_GROUPS),"LEGACY_GROUP_MISSING")
    fixture=require_file_inside(base,s.get("fixtureReport"))
    f=load(fixture)
    require(f.get("status")=="PASS_SCOPED_HISTORICAL_INPUT_FIXTURE_CONSTRUCTED"
            and f.get("head")==HIST and f.get("uniqueHistoricalPaths")==1179
            and f.get("manifestEntries",{}).get("seven",{}).get("entries")==1179
            and f.get("manifestEntries",{}).get("six",{}).get("entries")==1080
            and f.get("sourceRepositoryChanged") is False
            and f.get("unmodifiedLegacyValidators") is True
            and f.get("legacyTestResults")=="NOT_RUN",
            "HISTORICAL_FIXTURE_METADATA_MISREPRESENTED")
    require("UNPINNED" in f.get("limits",""),
            "HISTORICAL_NOT_FULL_HISTORIC_HARNESS_UNACKNOWLEDGED")
    return {"head":HIST,"historicalFixtureOnly":True,
            "status":HIST_STATUS,"tests":sum(HIST_GROUPS.values()),
            "logsShaVerified":2,"fixtureReportSha256":sha256(fixture)}

def check_windows(summary_path):
    base=summary_path.parent.resolve(strict=True)
    s=load(summary_path)
    require(s.get("status")==WIN_STATUS and s.get("head")==MODERN
            and s.get("legacyModernTreeValidators")=="HOLD_4_ERRORS_PRESERVED",
            "WINDOWS_MODERN_STATUS_HEAD_OR_LEGACY_SCOPE_DRIFT")
    require(Path(s.get("runRoot","")).resolve(strict=True)==base,
            "WINDOWS_RUNROOT_MISMATCH")
    rows=s.get("steps")
    require(isinstance(rows,list),"WINDOWS_MISSING_STEPS")
    found={}
    for row in rows:
        name=row.get("name")
        if name not in WIN_GROUPS:
            continue
        require(name not in found and row.get("ok") is True and
            type(row.get("exit")) is int and row["exit"]==0 and
            row.get("expectedTests")==WIN_GROUPS[name],
            "WINDOWS_TEST_GROUP_DRIFT:"+str(name))
        log=verify_hash_log(base,row.get("log"),row.get("sha256"))
        body=log.read_text(encoding="utf-8-sig",errors="replace")
        require(f"Ran {WIN_GROUPS[name]} tests" in body and
                any(l.strip()=="OK" for l in body.splitlines()),
                "WINDOWS_TEST_LOG_NOT_PASS:"+name)
        found[name]=True
    require(set(found)==set(WIN_GROUPS),"WINDOWS_TEST_GROUPS_MISSING")
    gate_rows=[x for x in rows if x.get("name")=="v5-s7-modern-integration"]
    require(len(gate_rows)==1 and gate_rows[0].get("ok") is True and
            gate_rows[0].get("exit")==0,"WINDOWS_MODERN_GATE_ROW_MISSING")
    verify_hash_log(base,gate_rows[0].get("log"),gate_rows[0].get("sha256"))
    gate=load(require_file_inside(base,str(base/"v5-s7-modern-evaluation.json")))
    require(gate.get("status")==GATE_STATUS and gate.get("head")==MODERN,
            "WINDOWS_MODERN_GATE_RESULT_DRIFT")
    return {"head":MODERN,"status":WIN_STATUS,"tests":sum(WIN_GROUPS.values()),
            "logsShaVerified":6,"gateJsonSha256":sha256(base/"v5-s7-modern-evaluation.json")}

def docker_evidence_file(directory,linux_path):
    require(isinstance(linux_path,str) and linux_path.startswith("/evidence/"),
            "DOCKER_PATH_NOT_MOUNTED_EVIDENCE")
    name=linux_path[len("/evidence/"):]
    require(name and "/" not in name and chr(92) not in name and
            name not in (".",".."),"DOCKER_EVIDENCE_PATH_UNSAFE")
    return require_file_inside(directory,str(directory/name))

def check_docker(host_summary_path):
    hostbase=host_summary_path.parent.resolve(strict=True)
    host=load(host_summary_path)
    require(host.get("status")==DOCKER_STATUS and host.get("pinnedHead")==MODERN
            and host.get("imageId")==IMAGE
            and host.get("legacyModernTreeValidators")=="HOLD_4_ERRORS_PRESERVED",
            "DOCKER_HOST_SCOPE_OR_IMAGE_DRIFT")
    ev=require_file_inside(hostbase,host.get("dockerEvidence"))
    summary=load(ev)
    directory=ev.parent
    require(summary.get("status")==DOCKER_STATUS and
            summary.get("pinnedHead")==MODERN
            and summary.get("headVerified") is True
            and summary.get("sourceReadOnly") is True
            and summary.get("networkDisabled") is True
            and summary.get("legacyModernTreeValidators")=="HOLD_4_ERRORS_PRESERVED",
            "DOCKER_LANE_ISOLATION_OR_HEAD_MISMATCH")
    groups=summary.get("groups")
    require(isinstance(groups,list) and len(groups)==5,"DOCKER_GROUPS_MISSING")
    found=set()
    for row in groups:
        name=row.get("name")
        require(name in DOCKER_GROUPS and name not in found
                and row.get("passed") is True and row.get("exit")==0
                and row.get("expected")==DOCKER_GROUPS[name],
                "DOCKER_GROUP_FAILED_OR_DRIFT:"+str(name))
        found.add(name)
        log=docker_evidence_file(directory,row.get("log"))
        require(sha256(log)==row.get("sha256"),"DOCKER_TEST_LOG_HASH_DRIFT:"+name)
        body=log.read_text(encoding="utf-8-sig",errors="replace")
        require(f"Ran {DOCKER_GROUPS[name]} tests" in body
                and any(l.strip()=="OK" for l in body.splitlines()),
                "DOCKER_TEST_LOG_NOT_PASS:"+name)
    gate=summary.get("gate")
    require(isinstance(gate,dict) and gate.get("passed") is True
            and gate.get("exit")==0 and gate.get("status")==GATE_STATUS,
            "DOCKER_MODERN_GATE_FAILED")
    gl=docker_evidence_file(directory,gate.get("log"))
    require(sha256(gl)==gate.get("sha256"),"DOCKER_GATE_LOG_HASH_DRIFT")
    result=load(docker_evidence_file(directory,"/evidence/v5-s7-evaluation.json"))
    require(result.get("status")==GATE_STATUS and result.get("head")==MODERN,
            "DOCKER_GATE_RESULT_DRIFT")
    return {"head":MODERN,"status":DOCKER_STATUS,
            "tests":sum(DOCKER_GROUPS.values()),
            "logsShaVerified":6,"gateJsonSha256":sha256(directory/"v5-s7-evaluation.json"),
            "imageId":IMAGE,"networkDisabled":True,"sourceReadOnly":True}

def verify(root,historic,windows,docker):
    head=check_git_source(root)
    a=check_historical(historic)
    b=check_windows(windows)
    c=check_docker(docker)
    require(a["head"]!=b["head"] and b["head"]==c["head"],
            "DISTINCT_LANE_HEADS_CONFLATED")
    return {"status":"PASS_SCOPED_V5_S14_TWO_INDEPENDENT_CI_LANES_EVIDENCE_VERIFIED_MERGE_HOLD",
        "auditHead":head,"historicalLane":a,"modernWindowsLane":b,
        "modernDockerLane":c,
        "historicalTestCases":39,"modernTestsPerPlatform":63,
        "modernLegacyValidators":"HOLD_4_ERRORS_PRESERVED",
        "sameHeadForAllLanes":False,"historicFixtureNotFullHistoricCommit":True,
        "remoteCI":"NOT_RUN_QUOTA_EXHAUSTED",
        "rightsStatus":"UNKNOWN","canonicalAuthority":"HOLD",
        "publication":"HOLD","mainMerge":"HOLD","deploy":"HOLD"}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo",type=Path,required=True)
    parser.add_argument("--ps27",type=Path,required=True)
    parser.add_argument("--ps30",type=Path,required=True)
    parser.add_argument("--ps31",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    a=parser.parse_args()
    root=a.repo.resolve(strict=True)
    output=a.out.resolve()
    require(not output.exists() and not output.is_relative_to(root),
            "EVIDENCE_OUTPUT_MUST_BE_NEW_OUTSIDE_GIT_REPO")
    try:
        result,rc=verify(root,a.ps27,a.ps30,a.ps31),0
    except (ValueError,OSError,UnicodeError,KeyError,TypeError) as exc:
        result,rc={"status":"HOLD","error":type(exc).__name__+":"+str(exc),
                   "remoteCI":"NOT_RUN_QUOTA_EXHAUSTED",
                   "mainMerge":"HOLD"},2
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"status":result["status"],"out":str(output),
                      "error":result.get("error")},ensure_ascii=False),flush=True)
    return rc

if __name__=="__main__":
    raise SystemExit(main())
