#!/usr/bin/env python3
"""Read-only V4 policy rehearsal: PR167 source bytes + PR170 Git checkout policy.

Does not merge divergent source histories, approve rights, or supersede V2/V3.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

PR167 = "9d6fae44cf562200e296a7a44f7da352cdee01b4"
PR170 = "2fdc4d28f11ca619463915d46009602494eff53a"
CATALOG_SHA = "f3176948554a07dd5323f19a6444e3532541aa953d5a9842aaf2d4c9d0e8f6a9"
ATTR = ".gitattributes"
INDEX = "content/CANDIDATE_MODULE_INDEX.json"
CATALOG = "content/validation/ontology-catalog.json"
EDITORIAL_TEST = "tests/test_editorial_definition_integrity.py"
SELF = "scripts/verify_portability_policy_v4.py"
TEST = "tests/test_portability_policy_v4.py"
DOC = "ontology/integration-audit-v1/V4_PORTABILITY_POLICY_CANDIDATE.ko.md"
DELTA = {ATTR, EDITORIAL_TEST, SELF, TEST, DOC}

def require(ok, code):
    if not ok: raise ValueError(code)

def blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()

def sha(data):
    return hashlib.sha256(data).hexdigest()

def git(repo, *args):
    p = subprocess.run(["git", "-C", str(repo), *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    require(p.returncode == 0, "GIT_ERROR:" + " ".join(args[:2]) + ":" +
            p.stderr.decode("utf-8", errors="replace")[-200:])
    return p.stdout

def show(repo, ref, path):
    require(isinstance(path, str) and not path.startswith("/") and
            "\\" not in path and ":" not in path and
            all(p not in ("", ".", "..") for p in path.split("/")), "UNSAFE_PATH")
    return git(repo, "show", ref + ":" + path)

def strict_json(data):
    def unique(items):
        out = {}
        for k, v in items:
            require(k not in out, "DUPLICATE_JSON_KEY")
            out[k] = v
        return out
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique,
                      parse_constant=lambda v: (_ for _ in ()).throw(ValueError("NONFINITE_JSON")))

def rules(raw):
    return [s.strip() for s in raw.decode("utf-8").splitlines()
            if s.strip() and not s.lstrip().startswith("#")]

def policy(old, upstream, candidate):
    require(rules(old) == ["content/** -text"], "PR167_POLICY_DRIFT")
    require(rules(upstream) == ["* -text"], "PR170_POLICY_DRIFT")
    require(candidate == upstream, "V4_POLICY_NOT_PINNED_PR170")

def test_contract(old, now):
    before = b'self.assertIn("content/** -text", attrs)'
    after = b'self.assertIn("* -text", attrs)'
    require(old.count(before) == 1 and now == old.replace(before, after),
            "UNEXPECTED_TEST_CONTRACT_DIFF")
    require(b".read_text()" not in now, "IMPLICIT_ENCODING_REINTRODUCED")

def pins(raw):
    obj = strict_json(raw)
    require(isinstance(obj, dict) and isinstance(obj.get("modules"), list)
            and len(obj["modules"]) == 17, "INDEX_MODULES_DRIFT")
    found = {}
    for item in obj["modules"]:
        files = item.get("files")
        require(isinstance(files, dict) and set(files) ==
                {"lesson", "practice", "answers", "metadata"}, "INDEX_ROLES_DRIFT")
        for record in files.values():
            path = record.get("path")
            require(isinstance(path, str) and path and "\\" not in path and ":" not in path
                    and all(v not in ("", ".", "..") for v in path.split("/"))
                    and not path.startswith("/"), "UNSAFE_INDEX_PATH")
            path = "content/" + path
            pin = record.get("blobSha")
            require(isinstance(pin, str) and re.fullmatch(r"[0-9a-f]{40}", pin) is not None,
                    "INDEX_PIN_INVALID")
            require(path not in found, "DUPLICATE_INDEX_PATH")
            found[path] = pin
    require(len(found) == 68, "INDEX_COUNT_DRIFT")
    return found

def check_v3(raw, upstream_attr):
    v = strict_json(raw)
    h = v.get("historicalPins") or {}
    require(v.get("version") == 3 and h.get("count") == 1179 and
            h.get("modifiedHistoricalPinEntries") == 0 and
            h.get("supersedesV2") is False, "V3_HISTORY_DECLARATION_DRIFT")
    require(v.get("newFileHashes", {}).get(".gitattributes", {}).get("gitBlobSha") ==
            blob(upstream_attr), "V3_ATTR_BLOB_DRIFT")
    require(v.get("authority") == {"semanticApproval":"HOLD",
            "officialMappingApproval":"HOLD","rightsStatus":"UNKNOWN",
            "publicationDecision":"HOLD","publishable":False,
            "canonicalWrites":0,"learnerEvidenceWrites":0}, "AUTHORITY_ESCALATION")

def verify(root):
    repo = root.resolve(strict=True)
    require(git(repo, "rev-parse", "--is-inside-work-tree").strip() == b"true", "NOT_GIT_REPO")
    require(subprocess.run(["git","-C",str(repo),"merge-base","--is-ancestor",
            PR167,"HEAD"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0,
            "PR167_NOT_ANCESTOR")
    require(not git(repo, "status", "--porcelain", "--untracked-files=no").strip(),
            "TRACKED_WORKTREE_DIRTY")
    head = git(repo, "rev-parse", "HEAD").decode().strip()
    changed = {x.decode("utf-8") for x in
            git(repo, "diff", "--name-only", "-z", PR167, head, "--").split(b"\0") if x}
    require(changed == DELTA, "UNEXPECTED_V4_DELTA:" + repr(sorted(changed)))
    upstream_attr = show(repo, PR170, ATTR)
    candidate_attr = show(repo, head, ATTR)
    policy(show(repo, PR167, ATTR), upstream_attr, candidate_attr)
    test_contract(show(repo, PR167, EDITORIAL_TEST), show(repo, head, EDITORIAL_TEST))
    check_v3(show(repo, PR170, "ontology/successor-source-contract-v3/manifest.json"), upstream_attr)
    index0 = show(repo, PR167, INDEX)
    require(index0 == show(repo, PR170, INDEX) == show(repo, head, INDEX), "INDEX_BYTES_DRIFT")
    catalog0 = show(repo, PR167, CATALOG)
    require(catalog0 == show(repo, PR170, CATALOG) == show(repo, head, CATALOG)
            and sha(catalog0) == CATALOG_SHA, "CATALOG_BYTES_DRIFT")
    source_pins = pins(index0)
    for path, expected in source_pins.items():
        data = show(repo, head, path)
        require(blob(data) == expected, "SOURCE_GIT_BLOB_DRIFT:" + path)
        require(data == show(repo, PR167, path) == show(repo, PR170, path),
                "CROSS_BRANCH_SOURCE_DRIFT:" + path)
        f = repo / path
        require(f.is_file() and not f.is_symlink() and f.read_bytes() == data,
                "WORKTREE_SOURCE_BYTE_DRIFT:" + path)
    for path in (CATALOG, "scripts/content_integrity.py", EDITORIAL_TEST):
        require(git(repo, "check-attr", "text", "--", path).decode().strip().endswith(": text: unset"),
                "GIT_ATTR_NOT_UNSET:" + path)
    return {"status":"PASS_SCOPED_V4_POLICY_ONLY_NOT_FULL_INTEGRATION",
            "head":head,"parent":PR167,"peer":PR170,"indexedFiles":len(source_pins),
            "catalogSha256":sha(catalog0),"policySha256":sha(candidate_attr),
            "historical1179":"BASELINE_PREVIOUSLY_VERIFIED_NOT_RECHECKED",
            "v3":"PEER_MANIFEST_DECLARATION_ONLY_NOT_FULL_REVALIDATION",
            "authority":{"canonical":"HOLD","rights":"UNKNOWN","publication":"HOLD"},
            "limits":["NO_PR170_V2_V3_CODE_MERGE","NOT_FULL_CROSS_BRANCH_INTEGRATION",
                      "REMOTE_CI_HOLD_ACTIONS_QUOTA"]}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    a = parser.parse_args()
    repo = a.repo.resolve(strict=True)
    out = a.out.resolve()
    require(not out.is_relative_to(repo) and not out.exists(), "OUTPUT_NOT_NEW_OR_OUTSIDE")
    try:
        result = verify(repo)
        code = 0
    except (ValueError,OSError,KeyError,TypeError,UnicodeError) as exc:
        result = {"status":"HOLD","error":type(exc).__name__+":"+str(exc),
                  "authority":{"canonical":"HOLD","rights":"UNKNOWN","publication":"HOLD"}}
        code = 2
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"status":result["status"],"error":result.get("error"),"out":str(out)},
                     ensure_ascii=False))
    return code

if __name__ == "__main__":
    raise SystemExit(main())
