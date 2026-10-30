#!/usr/bin/env python3
"""V5-S3: read-only, fail-closed provenance of the final five portability carries.

PASS proves a narrow source-byte/candidate-tree contract, not review/CI/
historical-1179 correctness, semantic approval, canonical promotion or deployment.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

PARENT = "81eea4a7a43338ee974a6f10628c60a1e2f8f651"
SOURCE = "2fdc4d28f11ca619463915d46009602494eff53a"
MANIFEST = "ontology/integration-audit-v1/v5-s3-final-portability.json"
SCRIPT = "scripts/verify_v5_s3_final_portability.py"
TEST = "tests/test_v5_s3_final_portability.py"
DOC = "ontology/integration-audit-v1/V5_S3_FINAL_PORTABILITY_CANDIDATE.ko.md"
INDEX = "content/CANDIDATE_MODULE_INDEX.json"
CATALOG = "content/validation/ontology-catalog.json"
COPIES = {
    "scripts/process_basics_review.py": (
        "62640d3fed1bfc6d6c4f7214fde8a07e7954b66d",
        "68a53996119e51c7d156e0e3c80d4054c5c9cbf2", 2),
    "scripts/scheduling_basics_review.py": (
        "61234448810607b61a050336b12ccd8740a38c93",
        "ed3c77ac5b2548f2efdde2b287dc7498e33802e0", 2),
    "scripts/seven_package_companion_integration.py": (
        "dbc92123e9995c636285d137f739a669c99e166a",
        "8d982c8350fe8cd4b3aab5bfeeb7e57163e26166", 2),
    "scripts/six_package_sql_integration.py": (
        "d4e9673ee2c1640cb0e08e241f5254bceb1650bb",
        "fcfe10e0978ad1f0cc8b06e7fbf23c2f1dfda2f6", 2),
    "tests/test_editorial_review_handoff.py": (
        "d58570b4d2ffd1c716269e8e7d8d39ce7c4020fe",
        "c32cb5654e7c76050c345922ab5e61c1ba6cee00", 6),
}
ALREADY_CARRIED = {
    "scripts/editorial_input_stability.py": "994d1286fd3a11494bf559231c24563802f65939",
    "scripts/content_integrity.py": "ae46236df255e9a3c0b5ebf6723b961149be19b8",
    "scripts/editorial_review_handoff.py": "4a161e2e81c29e03f1d52f6abde6227493358e77",
    "scripts/security_annotation_review.py": "f6f9e9524496264f4eca41f71f10d9e1ff09e9fb",
}
PRIOR = {
    "ontology/integration-audit-v1/successor-v5-selection-hold.json":
        "4fd72d34e7f91a8fd8030af2bf2c6c6eb566e1d8",
    "ontology/integration-audit-v1/v5-s1-input-stability.json":
        "3a030b7280c6384435664f4eb4c62dc6649f4d62",
    "ontology/integration-audit-v1/v5-s2-review-serialization.json":
        "e8343ca0717235be3f966c81decbc5f0b6b327ca",
}
EXPECTED = set(COPIES) | {MANIFEST, SCRIPT, TEST, DOC}
SHA40 = re.compile(r"[0-9a-f]{40}\Z")

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def git_blob(raw: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()

def strict_json(raw: bytes) -> dict:
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, "DUPLICATE_JSON_KEY")
            result[key] = value
        return result
    result = json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                        parse_constant=lambda n: (_ for _ in ()).throw(ValueError("NONFINITE_JSON")))
    require(isinstance(result, dict), "JSON_ROOT_MUST_BE_OBJECT")
    return result

def safe_path(value) -> str:
    require(isinstance(value, str) and value and not value.startswith(("/", "\\")) and
            ":" not in value and "\\" not in value and "\x00" not in value and
            all(p not in ("", ".", "..") for p in value.split("/")), "UNSAFE_PATH")
    return value

def expected_carries():
    return [{"path": p, "parentGitBlobSha": old, "sourceGitBlobSha": new,
             "changedLines": lines} for p, (old, new, lines) in sorted(COPIES.items())]

def expected_cumulative():
    return [{"path": p, "sourceGitBlobSha": sha}
            for p, sha in sorted({**ALREADY_CARRIED,
                                   **{p: r[1] for p,r in COPIES.items()}}.items())]

def validate_manifest(m: dict) -> None:
    require(set(m) == {"format","version","stage","parentHead181","sourceHead170","carried",
                       "cumulativeSourceBlobs","priorContracts","expectedChangedPaths",
                       "preservation","execution"}, "UNEXPECTED_MANIFEST_FIELDS")
    require(m["format"] == "securitylearning.v5-s3-final-portability-source-contract"
            and m["version"] == "5.3" and m["stage"] == "SCOPED_SOURCE_CARRY_NOT_AUTHORITATIVE"
            and m["parentHead181"] == PARENT and m["sourceHead170"] == SOURCE,
            "MANIFEST_IDENTITY_DRIFT")
    require(isinstance(m["carried"], list) and
            sorted(m["carried"],key=lambda x:x.get("path","")) == expected_carries(),
            "CARRIED_SOURCE_SCOPE_OR_BLOB_DRIFT")
    require(isinstance(m["cumulativeSourceBlobs"],list) and
            sorted(m["cumulativeSourceBlobs"],key=lambda x:x.get("path","")) == expected_cumulative(),
            "CUMULATIVE_SOURCE_OR_BLOB_DRIFT")
    require(m["priorContracts"] == [{"path":p,"gitBlobSha":sha} for p,sha in sorted(PRIOR.items())],
            "HISTORICAL_CONTRACT_DRIFT")
    require(m["expectedChangedPaths"] == sorted(EXPECTED), "EXPECTED_DIFF_DRIFT")
    require(m["preservation"] == {
        "originalContentModified":False,"reviewArtifactsModified":False,
        "historical1179Files":"PREVIOUS_PS14_SEPARATE_BASELINE_NOT_RECHECKED_ON_S3",
        "historicalSourcePinRewritten":False,"previousV2V3ContractsCarried":False,
        "indexedContent68":"MUST_VERIFY_ON_S3",
        "currentSourceCount":9,"remainingV5ReviewSources":0,
        "rightsStatus":"UNKNOWN","publicationDecision":"HOLD",
        "canonicalApproval":"HOLD","publishable":False}, "PRESERVATION_OR_AUTHORITY_ESCALATION")
    require(m["execution"] == {"newHeadWindows":"NOT_RUN","newHeadDocker":"NOT_RUN",
        "fullFeatureIntegration":"NOT_RUN","remoteCI":"HOLD_ACTIONS_QUOTA",
        "canonicalWrites":0,"learnerEvidenceWrites":0}, "UNSUPPORTED_EXECUTION_CLAIM")

def changed_line_count(old: bytes, new: bytes) -> tuple[int,int]:
    a,b=old.decode("utf-8").splitlines(),new.decode("utf-8").splitlines()
    delta=list(difflib.SequenceMatcher(a=a,b=b,autojunk=False).get_opcodes())
    removed=sum(i2-i1 for tag,i1,i2,j1,j2 in delta if tag!="equal")
    added=sum(j2-j1 for tag,i1,i2,j1,j2 in delta if tag!="equal")
    return removed,added

def index_paths(raw: bytes) -> dict[str,str]:
    obj=strict_json(raw)
    modules=obj.get("modules")
    require(isinstance(modules,list) and len(modules)==17,"INDEX_MODULE_COUNT_DRIFT")
    found={}
    for module in modules:
        require(isinstance(module,dict) and isinstance(module.get("files"),dict),"INVALID_INDEX_MODULE")
        require(set(module["files"])=={"lesson","practice","answers","metadata"},"INDEX_ROLES_DRIFT")
        for row in module["files"].values():
            require(isinstance(row,dict),"INVALID_INDEX_FILE")
            path="content/"+safe_path(row.get("path"))
            pin=row.get("blobSha")
            require(isinstance(pin,str) and SHA40.fullmatch(pin) is not None,
                    "INVALID_INDEX_SHA")
            require(path not in found,"DUPLICATE_INDEX_PATH")
            found[path]=pin
    require(len(found)==68,"INDEX_FILE_COUNT_DRIFT")
    return found

def git(root: Path, *args: str, checked=True):
    proc=subprocess.run(["git","-C",str(root),*args],stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,check=False)
    if checked:
        require(proc.returncode==0,"GIT_ERROR:"+" ".join(args[:2])+":"+
                proc.stderr.decode("utf-8",errors="replace")[-200:])
    return proc

def show(root: Path, ref: str, path: str) -> bytes:
    safe_path(path)
    return git(root,"show",ref+":"+path).stdout

def verify(root: Path) -> dict:
    root=root.resolve(strict=True)
    require(git(root,"rev-parse","--is-inside-work-tree").stdout.strip()==b"true","NOT_GIT_REPO")
    head=git(root,"rev-parse","HEAD").stdout.decode().strip()
    require(git(root,"merge-base","--is-ancestor",PARENT,head,checked=False).returncode==0,
            "PARENT_NOT_ANCESTOR")
    require(git(root,"status","--porcelain","--untracked-files=no").stdout==b"",
            "TRACKED_WORKTREE_DIRTY")
    for ref in (PARENT,SOURCE):
        require(git(root,"rev-parse",ref+"^{commit}").stdout.decode().strip()==ref,
                "PINNED_REF_MISSING")
    paths={part.decode("utf-8") for part in
           git(root,"diff","--name-only","-z",PARENT,head).stdout.split(b"\0") if part}
    require(paths==EXPECTED,"UNEXPECTED_CHANGED_PATHS:"+repr(sorted(paths)))
    manifest=(root/MANIFEST).read_bytes()
    require(manifest==show(root,head,MANIFEST),"MANIFEST_WORKTREE_MISMATCH")
    validate_manifest(strict_json(manifest))
    for path,(old_pin,new_pin,lines) in COPIES.items():
        old,upstream,candidate=(show(root,rev,path) for rev in (PARENT,SOURCE,head))
        require(git_blob(old)==old_pin,"OLD_SOURCE_DRIFT:"+path)
        require(git_blob(upstream)==new_pin and candidate==upstream,
                "NEW_SOURCE_DRIFT:"+path)
        require((root/path).read_bytes()==candidate,"CHECKOUT_BYTE_DRIFT:"+path)
        require(changed_line_count(old,candidate)==(lines,lines),
                "UNEXPECTED_SOURCE_LINE_CHANGES:"+path)
    for path,pin in ALREADY_CARRIED.items():
        source,candidate=show(root,SOURCE,path),show(root,head,path)
        require(git_blob(source)==pin and candidate==source,
                "PREVIOUS_SOURCE_DRIFT:"+path)
    for path,pin in PRIOR.items():
        old,new=show(root,PARENT,path),show(root,head,path)
        require(old==new and git_blob(new)==pin,"PRIOR_CONTRACT_DRIFT:"+path)
    require(git(root,"diff","--name-only",PARENT,head,"--","content").stdout.strip()==b"",
            "ORIGINAL_CONTENT_MODIFIED")
    index=show(root,head,INDEX)
    require(index==show(root,PARENT,INDEX),"INDEX_BYTES_CHANGED")
    pins=index_paths(index)
    for path,pin in pins.items():
        raw=show(root,head,path)
        require(git_blob(raw)==pin and raw==show(root,PARENT,path),
                "CONTENT_SOURCE_PIN_DRIFT:"+path)
        local=root/path
        require(local.is_file() and not local.is_symlink() and local.read_bytes()==raw,
                "CONTENT_CHECKOUT_BYTE_DRIFT:"+path)
    require(show(root,head,CATALOG)==show(root,PARENT,CATALOG),
            "CATALOG_SOURCE_DRIFT")
    # The V2/V3 proof objects belong to PR #170 history, and must not be copied.
    for path in ("ontology/successor-source-contract-v2/manifest.json",
                 "ontology/successor-source-contract-v3/manifest.json",
                 "scripts/successor_source_contract_v2.py",
                 "scripts/verify_portability_successor_v3.py"):
        require(git(root,"cat-file","-e",head+":"+path,checked=False).returncode!=0,
                "REFERENCE_ONLY_V2_V3_CARRIED:"+path)
    return {"status":"PASS_SCOPED_V5_S3_NINE_SOURCE_BLOBS_NOT_FULL_INTEGRATION",
            "head":head,"source":SOURCE,"parent":PARENT,
            "newSourceFiles":5,"cumulativeSourceFiles":9,"verifiedContentBlobs":68,
            "historical1179":"NOT_RECHECKED_ON_THIS_HEAD",
            "reviewArtifactsModified":False,
            "authority":{"rights":"UNKNOWN","canonical":"HOLD","publication":"HOLD",
                         "publishable":False,"canonicalWrites":0,"learnerEvidenceWrites":0},
            "remoteCI":"HOLD_ACTIONS_QUOTA","fullProductApproval":"HOLD"}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo",required=True,type=Path)
    parser.add_argument("--out",required=True,type=Path)
    args=parser.parse_args()
    repo=args.repo.resolve(strict=True)
    out=args.out.resolve()
    require(not out.exists() and not out.is_relative_to(repo),
            "OUTPUT_MUST_BE_NEW_AND_OUTSIDE_REPO")
    try:
        result,code=verify(repo),0
    except (ValueError,OSError,UnicodeError,KeyError,TypeError) as exc:
        result,code={"status":"HOLD","error":type(exc).__name__+":"+str(exc)},2
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"status":result["status"],"out":str(out),
                      "error":result.get("error")},ensure_ascii=False))
    return code

if __name__=="__main__":
    raise SystemExit(main())
