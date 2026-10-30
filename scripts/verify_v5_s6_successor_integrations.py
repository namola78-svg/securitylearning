#!/usr/bin/env python3
"""Modern seven/six successor-aware read-only integration validation.

Independent of the untouched legacy validate() entrypoints. A PASS requires
source-lineage authenticity PLUS rebuilt index, schema, Markdown and local
links at current bytes; it is not a historical-validator PASS or approval.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys

SCRIPTS=Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0,str(SCRIPTS))
import verify_v5_s4_branch_lineage as history
import six_package_sql_integration as six
import seven_package_companion_integration as seven
from content_integrity import Checker, markdown_links
from content_schema_validation import dependencies, reject_external_refs, deny_retrieval

PARENT="1c6f84f51cd5cb8824fdec9338a34c4619191dfc"
SOURCE="2fdc4d28f11ca619463915d46009602494eff53a"
MANIFEST="ontology/integration-audit-v1/v5-s6-successor-evaluation.json"
S3="ontology/integration-audit-v1/v5-s3-final-portability.json"
S3_BLOB="9764b9316e8e5dac813218edf71ac6e3529b370b"
S4="ontology/integration-audit-v1/v5-s4-branch-lineage.json"
S4_BLOB="720bd8c4773f651faf26e1f3789c0a7ff6a3ffa1"
DOC="ontology/integration-audit-v1/V5_S6_MODERN_SUCCESSOR_EVALUATION_HOLD.ko.md"
TEST="tests/test_v5_s6_successor_integrations.py"
SCRIPT="scripts/verify_v5_s6_successor_integrations.py"
EXPECTED={MANIFEST,DOC,TEST,SCRIPT}
S7_PARENT="cb18053ea51845e1ce0cc30bfecae4e7d83a2fc1"
S7_MANIFEST="ontology/integration-audit-v1/v5-s7-windows-markdown.json"
S7_DOC="ontology/integration-audit-v1/V5_S7_SIX_READING_LINK_PORTABILITY.ko.md"
S7_TEST="tests/test_v5_s7_six_reading_links.py"
S7_CHANGED={SCRIPT,S7_MANIFEST,S7_DOC,S7_TEST}
S6_GATE_BLOB="a6b6b0ff64981e211aae4adbfd3b442aed4943fd"
S6_MANIFEST_BLOB="45c3d38a6dfbe2b54cad40631d1db51b679b49e1"
S7_NORMALIZATION={"module":"six-package-sql","field":"sqlSequence","entries":3,
    "pattern":"ONLY_EXACT_THREE_READING_MARKDOWN_TABLE_ROWS",
    "allowGlobalSlashReplacement":False,"preserveOtherMarkdownExactly":True,
    "sevenModuleUnmodified":True}
S7_EVIDENCE={"windowsAtNewHead":"NOT_RUN","dockerAtNewHead":"NOT_RUN",
    "historicalSevenSixOnModernTree":"HOLD_4_ERRORS",
    "historicalFixture":"PS27_39_OF_39_PASS","rights":"UNKNOWN",
    "canonical":"HOLD","publication":"HOLD","publishable":False,"ci":"HOLD_QUOTA"}
S7_FORBIDDEN={"historicalPins":0,"priorV5Contracts":0,"content":0,
    "legacyValidators":0,"production":0,"learnerEvidence":0}

def check_s7_contract(m):
    require(set(m)=={"format","version","parentHead187","priorS6GateBlob",
        "priorS6ManifestBlob","sourceRef170","changedPaths",
        "normalizationScope","expectedEvidence","forbiddenWrites"},
        "S7_UNEXPECTED_MANIFEST_FIELDS")
    require(m["format"]=="securitylearning.v5-s7-windows-reading-link-normalization"
        and type(m["version"]) is int and m["version"]==1
        and m["parentHead187"]==S7_PARENT and m["priorS6GateBlob"]==S6_GATE_BLOB
        and m["priorS6ManifestBlob"]==S6_MANIFEST_BLOB and m["sourceRef170"]==SOURCE,
        "S7_IDENTITY_OR_PARENT_BLOB_DRIFT")
    require(m["changedPaths"]==sorted(S7_CHANGED),"S7_CHANGED_FILE_SCOPE_DRIFT")
    require(m["normalizationScope"]==S7_NORMALIZATION,"S7_SCOPE_WIDENED")
    require(m["expectedEvidence"]==S7_EVIDENCE,"S7_FALSE_PASS_CLAIM")
    require(m["forbiddenWrites"]==S7_FORBIDDEN,"S7_FORBIDDEN_WRITE_OR_APPROVAL")

def canonicalize_six_reading_rows(rendered,model,*,native_path_class=Path):
    """Normalize ONLY the exact three table-row link prefixes used by six.render.

    Intentionally not a global '\\' to '/' replacement. All other text remains
    subject to the unrelaxed exact stored-Markdown comparison.
    """
    rows=model.get("sqlSequence")
    require(isinstance(rendered,str) and isinstance(rows,list) and len(rows)==3,
            "S7_THREE_SQL_READING_ROWS_REQUIRED")
    normalized=rendered
    seen=set()
    for number,row in enumerate(rows,1):
        require(isinstance(row,dict) and type(row.get("order")) is int
                and row["order"]==number,"S7_SQL_ROW_ORDER_DRIFT")
        path=history.safe_path(row.get("path"))
        require(path.startswith("content/") and path.endswith(".md"),
                "S7_SQL_PATH_OUTSIDE_CONTENT")
        canonical=PurePosixPath(path).relative_to("content").as_posix()
        native=str(native_path_class(path).relative_to("content"))
        title=row.get("titleKo")
        require(isinstance(title,str) and title and "\n" not in title
                and "|" not in title and "]" not in title,
                "S7_SQL_ROW_TITLE_UNSAFE")
        require(path not in seen,"S7_SQL_DUPLICATE_PATH")
        seen.add(path)
        before=f"| {number} | [{title}](../../{native}) |"
        after=f"| {number} | [{title}](../../{canonical}) |"
        require(normalized.count(before)==1,"S7_SQL_READING_ROW_MISSING_OR_AMBIGUOUS")
        normalized=normalized.replace(before,after,1)
    return normalized
SCOPES=[
 {"label":"seven-package","historicalManifest":"content/integrations/seven-package-companions-20261026/inputs.json",
  "total":1179,"historical":1169,"v5Successor":7,"branchLineage":3},
 {"label":"six-package-sql","historicalManifest":"content/integrations/six-package-sql-20261026/inputs.json",
  "total":1080,"historical":1072,"v5Successor":5,"branchLineage":3}
]
LIMITS={"modernWindows":"NOT_RUN","modernDocker":"NOT_RUN",
        "modernSourceByteLineage":"TO_VERIFY",
        "legacyModernTreeValidators":"HOLD_4_ERRORS_PRESERVED",
        "historicalReplays":"PS27_SEPARATE_PINNED_HEAD",
        "sourcePinsRewritten":False,"contentModified":False,
        "legacyValidatorsModified":False,"fullSemanticApproval":False,
        "rightsStatus":"UNKNOWN","canonicalAuthority":"HOLD",
        "publication":"HOLD","publishable":False,
        "remoteCI":"HOLD_ACTIONS_QUOTA"}
HISTORY={"ps26":"PASS_SCOPED_LOCAL_V5_S4_LINEAGE_CLASSIFIED_LEGACY_VALIDATORS_HOLD",
         "ps27":"PASS_SCOPED_HISTORICAL_INPUT_FIXTURE_BASELINE_REPLAY",
         "sevenFixtureTests":18,"sixFixtureTests":21}

def require(test,code):
    if not test: raise ValueError(code)

def check_contract(m):
    require(set(m)=={"format","stage","parentHead185","sourceHead170","historicalEvidence",
                     "priorContracts","scopes","expectedChangedPaths","limits"},
            "CONTRACT_UNEXPECTED_FIELDS")
    require(m["format"]=="securitylearning.v5-s6-modern-successor-evaluation-v1"
            and m["stage"]=="NEW_MODERN_INTEGRATION_GATE_LEGACY_BASELINES_REMAIN_SEPARATE"
            and m["parentHead185"]==PARENT and m["sourceHead170"]==SOURCE,
            "CONTRACT_AUTHORITY_OR_SOURCE_ESCALATION")
    require(m["historicalEvidence"]==HISTORY,"HISTORICAL_EVIDENCE_INFLATED")
    require(m["priorContracts"]==[
        {"path":S3,"blob":S3_BLOB},{"path":S4,"blob":S4_BLOB}],
        "PRIOR_CONTRACT_DRIFT")
    require(m["scopes"]==SCOPES,"LEGACY_SOURCE_SCOPE_DRIFT")
    require(m["expectedChangedPaths"]==sorted(EXPECTED),"CANDIDATE_CHANGED_PATH_DRIFT")
    require(m["limits"]==LIMITS,"APPROVAL_OR_TEST_INFLATION")

def git(root,*args,checked=True):
    r=subprocess.run(["git","-C",str(root),*args],capture_output=True,check=False)
    if checked:
        require(r.returncode==0,"GIT_ERROR:"+repr(args[:2])+":"+
                r.stderr.decode("utf-8",errors="replace")[-200:])
    return r

def snapshot(root,paths):
    result={}
    for path in sorted(paths):
        history.safe_path(path)
        local=root/path
        require(local.is_file() and not local.is_symlink() and local.resolve().is_relative_to(root),
                "MISSING_OR_LINKED_SOURCE:"+path)
        value=local.read_bytes()
        result[path]=hashlib.sha256(value).hexdigest()
    return result

def check_source_tree(root):
    head=git(root,"rev-parse","HEAD").stdout.decode().strip()
    require(head!=PARENT and git(root,"merge-base","--is-ancestor",PARENT,head,checked=False).returncode==0,
            "INCORRECT_S6_PARENT")
    current=history.tree(root,head)
    base=history.tree(root,PARENT)
    old=history.tree(root,SOURCE)
    require(head!=S7_PARENT and
            git(root,"merge-base","--is-ancestor",S7_PARENT,head,checked=False).returncode==0,
            "S7_PARENT_NOT_ANCESTOR")
    original={p.decode("utf-8") for p in
              git(root,"diff","--name-only","-z",PARENT,S7_PARENT).stdout.split(b"\0") if p}
    require(original==EXPECTED,"S6_ORIGINAL_DIFF_DRIFT")
    changed={p.decode("utf-8") for p in
             git(root,"diff","--name-only","-z",S7_PARENT,head).stdout.split(b"\0") if p}
    require(changed==S7_CHANGED,"S7_UNEXPECTED_CHANGED_FILES:"+repr(sorted(changed)))
    old_gate=git(root,"show",S7_PARENT+":"+SCRIPT).stdout
    require(history.blob_bytes(old_gate)==S6_GATE_BLOB,
            "S6_GATE_SOURCE_BLOB_DRIFT")
    require(history.tree(root,S7_PARENT).get(MANIFEST,{}).get("blob")==S6_MANIFEST_BLOB,
            "S6_MANIFEST_SOURCE_BLOB_DRIFT")
    s7_bytes=(root/S7_MANIFEST).read_bytes()
    require(history.blob_bytes(s7_bytes)==current[S7_MANIFEST]["blob"],
            "S7_MANIFEST_WORKTREE_DRIFT")
    check_s7_contract(history.strict_json(s7_bytes))
    require(git(root,"status","--porcelain","--untracked-files=no").stdout==b"",
            "DIRTY_TRACKED_WORKTREE")
    for path,sha in [(S3,S3_BLOB),(S4,S4_BLOB)]:
        require(base.get(path,{}).get("blob")==sha and current.get(path)==base.get(path),
                "PREVIOUS_CONTRACT_CHANGED:"+path)
    require(not git(root,"diff","--name-only",PARENT,head,"--","content").stdout.strip(),
            "ORIGINAL_CONTENT_CHANGED")
    raw=(root/MANIFEST).read_bytes()
    require(history.blob_bytes(raw)==current[MANIFEST]["blob"],"MANIFEST_BYTES_DRIFT")
    check_contract(history.strict_json(raw))
    s3=history.strict_json((root/S3).read_bytes())
    s4=history.strict_json((root/S4).read_bytes())
    history.check_manifest(s4)
    require(s3.get("sourceHead170")==SOURCE and s3.get("parentHead181")==
            "81eea4a7a43338ee974a6f10628c60a1e2f8f651","S3_IDENTITY_DRIFT")
    succ={}
    for row in s3["cumulativeSourceBlobs"]:
        path=history.safe_path(row["path"])
        sha=row["sourceGitBlobSha"]
        require(path not in succ and old.get(path,{}).get("blob")==sha and
                base.get(path,{}).get("blob")==sha and current.get(path,{}).get("blob")==sha,
                "V5_SOURCE_DRIFT:"+path)
        succ[path]=sha
    require(len(succ)==9,"NINE_SUCCESSOR_SOURCES_REQUIRED")
    lineage={}
    for item in s4["nonV5Lineage"]:
        path=history.safe_path(item["path"])
        sha=item["currentBlob"]
        origin=item["introducingCommit"]
        require(path not in succ and old.get(path,{}).get("blob")==item["historicalBlob"]
                and base.get(path,{}).get("blob")==sha and current.get(path,{}).get("blob")==sha
                and git(root,"merge-base","--is-ancestor",origin,head,checked=False).returncode==0,
                "BRANCH_LINEAGE_DRIFT:"+path)
        require(git(root,"rev-parse",origin+":"+path).stdout.decode().strip()==sha,
                "BRANCH_ORIGIN_NOT_EXACT:"+path)
        lineage[path]=sha
    require(len(lineage)==3,"THREE_EXTERNAL_LINEAGE_SOURCES_REQUIRED")
    counts={}
    union=set()
    for spec in SCOPES:
        manifest=spec["historicalManifest"]
        require(base.get(manifest)==current.get(manifest),"LEGACY_MANIFEST_MODIFIED")
        data=(root/manifest).read_bytes()
        require(history.blob_bytes(data)==current[manifest]["blob"],"LEGACY_MANIFEST_BYTES_DRIFT")
        rows=history.strict_json(data)["files"]
        require(len(rows)==spec["total"],"LEGACY_MANIFEST_COUNT_DRIFT")
        values,unknown,_=history.historical_counts(rows,current,succ,lineage,root)
        require(not unknown,"UNCLASSIFIED_SUCCESSOR_DRIFT:"+repr(unknown[:6]))
        for field in ("historical","v5Successor","branchLineage"):
            require(values[field]==spec[field],"HISTORICAL_LINEAGE_TALLY_DRIFT:"+manifest+":"+field)
        union.update(row["path"] for row in rows)
        counts[spec["label"]]=values
    return head,counts,union

def validate_published_draft(root,label,module):
    expected=module.model(root)
    directory=root/module.DIRECTORY
    index=module.read(root,module.DIRECTORY/"index.json")
    require(index==expected,label+":GENERATED_INDEX_DRIFT")
    schema=module.read(root,module.DIRECTORY/"integration.schema.json")
    from jsonschema import Draft202012Validator
    from referencing import Registry
    reject_external_refs(schema)
    Draft202012Validator.check_schema(schema)
    errors=list(Draft202012Validator(schema,registry=Registry(retrieve=deny_retrieval)).iter_errors(index))
    require(not errors,label+":SCHEMA_INVALID")
    page=directory/"README.ko.md"
    rendered=module.render(expected)
    if label=="six-package-sql":
        rendered=canonicalize_six_reading_rows(rendered,expected)
    require(page.read_text(encoding="utf-8")==rendered,label+":GENERATED_MARKDOWN_DRIFT")
    checker=Checker(root)
    links=markdown_links(page.read_text(encoding="utf-8"))
    for link in links:
        checker.local(page.parent,link,page,label+"-link")
    require(not checker.errors,label+":BROKEN_LOCAL_LINKS:"+repr(checker.errors[:3]))
    for key,value in (("publishable",False),("rightsStatus","UNKNOWN"),
                      ("publicationDecision","HOLD"),("canonicalWrites",0),
                      ("learnerEvidenceWrites",0),("officialMappings",[]),
                      ("semanticEquivalenceApproved",False)):
        require(expected.get(key)==value,label+":AUTHORITY_ESCALATION:"+key)
    require(expected.get("reviewer") is None and expected.get("decision") is None,
            label+":HUMAN_DECISION_ESCALATION")
    if label=="seven-package":
        require(expected["counts"]["independentPackages"]==7 and
                expected["counts"]["packageObjectivePaths"]==26 and
                expected["counts"]["scopedUniqueEditorialIds"]==346 and
                expected["counts"]["completedProgrammes"]==0 and
                expected["preservedHolds"]["learnerAchievement"]=="NOT_OBSERVED",
                label+":PACKAGE_OR_EVIDENCE_COUNT_DRIFT")
    else:
        require(expected["additionalScopes"]["scopedUniqueDefinitionIds"]==284
                and len(expected["packageObjectivePaths"])==24 and
                len(expected["selectObjectivePaths"])==4 and
                len(expected["boundaryCandidateRefs"])==10,
                label+":SCOPE_OR_BOUNDARY_COUNT_DRIFT")
    return {"status":"PASS_SCOPED_MODERN_READ_ONLY_INDEX_SCHEMA_MARKDOWN_LINKS",
            "schemaErrors":0,"linksChecked":len(links),
            "rightsStatus":"UNKNOWN","publicationDecision":"HOLD","publishable":False}

def verify(root):
    root=root.resolve(strict=True)
    head,counts,files=check_source_tree(root)
    before=snapshot(root,files)
    package_results={}
    for label,module in (("six-package-sql",six),("seven-package",seven)):
        package_results[label]=validate_published_draft(root,label,module)
    after=snapshot(root,files)
    require(before==after,"SOURCE_CHANGED_DURING_MODERN_VALIDATION")
    require(not git(root,"status","--porcelain","--untracked-files=no").stdout.strip(),
            "TRACKED_SOURCE_MODIFIED")
    return {"status":"PASS_SCOPED_V5_S6_MODERN_SUCCESSOR_INTEGRATION_LEGACY_HOLD",
            "head":head,"parent185":PARENT,
            "modern":{"sourcePathsChecked":len(files),"lineageCounts":counts,
                      "sevenAndSix":package_results},
            "historical":{"PS26":"PASS_SCOPED_LINEAGE_AUDIT",
                          "PS27":"PASS_SCOPED_ISOLATED_HISTORICAL_FIXTURE",
                          "legacyValidatorsOnModernTree":"HOLD_4_RECORDED_ERRORS"},
            "authority":{"rightsStatus":"UNKNOWN","canonical":"HOLD",
                         "publication":"HOLD","publishable":False},
            "remoteCI":"HOLD_ACTIONS_QUOTA","scope":"NOT_FULL_SEMANTIC_OR_PRODUCT_APPROVAL"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    repo=args.repo.resolve(strict=True)
    out=args.out.resolve()
    require(not out.exists() and not out.is_relative_to(repo),
            "OUTPUT_MUST_BE_NEW_AND_EXTERNAL")
    try:
        result,status=verify(repo),0
    except (ValueError,OSError,KeyError,IndexError,TypeError,UnicodeError) as exc:
        result,status={"status":"HOLD","error":type(exc).__name__+":"+str(exc),
                       "legacyValidatorsOnModernTree":"HOLD"},2
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"status":result["status"],"out":str(out),
                      "modern":result.get("modern"),
                      "error":result.get("error")},ensure_ascii=False),flush=True)
    return status

if __name__=="__main__":
    raise SystemExit(main())
