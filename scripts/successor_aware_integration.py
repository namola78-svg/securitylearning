#!/usr/bin/env python3
"""Read-only successor-aware integration; historical pin verification is separate.

Run preflight on two clean Git checkouts (PR184, successor), and native on
a Linux-native extraction of a Git archive from the checked successor HEAD.
Legacy validation results are not relabelled PASS.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import successor_source_contract_v3 as v3

PARENT_HEAD = "f19076434df49a63cdfd1b7d8a0a14b35cdcc691"
V3_HEAD = "90c436937a76c5b93b1d87211b1330558eb3e489"
SELF = "scripts/successor_aware_integration.py"
TEST = "tests/test_successor_aware_integration.py"
ALLOWED_DIFF = {SELF, TEST}
LEGACY = (
    ("SixPackageSQL", "six-package-sql-20261026", "six_package_sql_integration"),
    ("SevenPackageCompanions", "seven-package-companions-20261026",
     "seven_package_companion_integration"),
    ("SchedulingNavigation", "scheduling-navigation-20261027",
     "scheduling_navigation_integration"),
)
HOLD = {"rightsStatus": "UNKNOWN", "publicationDecision": "HOLD",
        "publishable": False, "canonicalWrites": 0,
        "learnerEvidenceWrites": 0, "officialMappings": []}


def require(ok: bool, error: str) -> None:
    if not ok:
        raise ValueError(error)


def git(root: Path, *args: str) -> bytes:
    return v3.git(root, *args)


def clean_checkout(root: Path) -> None:
    require(root.is_dir(), "MISSING_CHECKOUT")
    require(Path(git(root, "rev-parse", "--show-toplevel").decode("utf-8").strip()).resolve()
            == root, "INVALID_CHECKOUT_ROOT")
    require(not git(root, "status", "--porcelain", "--untracked-files=all").strip(),
            "DIRTY_CHECKOUT")


def authoritative_pins(root: Path) -> dict:
    union = {}
    counts = []
    for path, count, digest, blob in v3.HISTORY:
        raw = v3.read_source(root, path)
        require(v3.sha256(raw) == digest and v3.blob_sha(raw) == blob,
                "HISTORICAL_MANIFEST_CHANGED:" + path)
        document = v3.strict_json(raw)
        rows = document["files"]
        require(type(rows) is list and len(rows) == count, "MANIFEST_COUNT_DRIFT:" + path)
        seen = set()
        for row in rows:
            name = v3.safe_path(row["path"])
            require(name not in seen, "DUPLICATE_MANIFEST_PATH:" + name)
            seen.add(name)
            original = {k: row[k] for k in ("sha256", "gitBlobSha", "mode")}
            require(original["mode"] == "100644", "UNEXPECTED_HISTORICAL_EXECUTABLE:" + name)
            require(name not in union or union[name] == original,
                    "CONFLICTING_ORIGINAL_IDENTITY:" + name)
            union[name] = original
        counts.append(len(rows))
    require(counts == [1080, 1179, 1230] and len(union) == 1230,
            "HISTORICAL_UNION_DRIFT")
    require(set(v3.CANDIDATE_BLOBS) <= set(union), "UNBOUND_SUCCESSOR_FILE")
    return union


def expected_blob(name: str, original: dict) -> str:
    return v3.CANDIDATE_BLOBS.get(name, original["gitBlobSha"])


def verify_git_candidate(candidate: Path, source: Path) -> dict:
    candidate, source = candidate.resolve(strict=True), source.resolve(strict=True)
    require(candidate != source, "CANDIDATE_EQUALS_SOURCE")
    clean_checkout(candidate)
    clean_checkout(source)
    require(git(source, "rev-parse", "HEAD").decode("ascii").strip() == V3_HEAD,
            "WRONG_PR184_SOURCE_HEAD")
    git(candidate, "merge-base", "--is-ancestor", PARENT_HEAD, "HEAD")
    diff = {v.decode("utf-8") for v in git(
        candidate, "diff", "--name-only", "--no-renames", "-z", PARENT_HEAD, "HEAD"
    ).split(b"\0") if v}
    require(diff == ALLOWED_DIFF, "UNEXPECTED_CANDIDATE_DIFF:" + repr(sorted(diff)))
    prior = v3.verify_repository(source)
    require(prior["status"] == "PASS_SCOPED_HISTORY_AND_SUCCESSOR_IDENTITY"
            and prior["verifiedHead"] == V3_HEAD, "SOURCE_V3_FAILED")
    pins = authoritative_pins(source)
    tree = v3.tree_inventory(candidate)
    for name, original in pins.items():
        expected = expected_blob(name, original)
        require(tree.get(name) == ("100644", "blob", expected),
                "GIT_TREE_SOURCE_CHANGED:" + name)
        raw = v3.read_source(candidate, name)
        require(v3.blob_sha(raw) == expected, "CHECKOUT_BYTES_CHANGED:" + name)
        if name not in v3.CANDIDATE_BLOBS:
            require(v3.sha256(raw) == original["sha256"],
                    "PRESERVED_SHA_CHANGED:" + name)
    for name in ALLOWED_DIFF:
        require(tree.get(name) is not None and tree[name][:2] == ("100644", "blob"),
                "NEW_GATE_FILE_MISSING:" + name)
        require(v3.blob_sha(v3.read_source(candidate, name)) == tree[name][2],
                "NEW_GATE_FILE_UNCOMMITTED:" + name)
    # The historic pin union omits some later integration modules and indexes.
    # Seal every Git-tracked file, including those outside the original 1,230.
    for name, (mode, kind, oid) in tree.items():
        require(kind == "blob" and mode in ("100644", "100755"),
                "UNSUPPORTED_GIT_FILE_MODE:" + name)
        require(v3.blob_sha(v3.read_source(candidate, name)) == oid,
                "UNPINNED_CANDIDATE_TREE_DRIFT:" + name)
    committed = [{"path": name, "mode": tree[name][0], "gitBlobSha": tree[name][2]}
                 for name in sorted(tree)]
    return {
        "status": "PASS_SCOPED_SUCCESSOR_GIT_PREFLIGHT",
        "sourceV3Head": V3_HEAD, "sourceHead": v3.SOURCE_HEAD,
        "candidateHead": git(candidate, "rev-parse", "HEAD").decode("ascii").strip(),
        "candidateVerifierBlob": tree[SELF][2],
        "committedFiles": committed,
        "committedFileCount": len(committed),
        "historicalPathsChecked": len(pins),
        "successorChangesChecked": len(v3.CANDIDATE_BLOBS),
        "manifestCounts": [1080, 1179, 1230],
        "historicalPinsRewritten": False, "legacyValidatorsModified": False,
        "legacyDirectPass": False, "rightsStatus": "UNKNOWN",
        "publicationDecision": "HOLD", "publishable": False,
        "canonicalWrites": 0, "learnerEvidenceWrites": 0,
    }


def verify_native_archive(root: Path, preflight: dict) -> dict:
    require(preflight.get("status") == "PASS_SCOPED_SUCCESSOR_GIT_PREFLIGHT",
            "PREFLIGHT_MISSING_OR_FAILED")
    require(preflight.get("sourceV3Head") == V3_HEAD and
            preflight.get("sourceHead") == v3.SOURCE_HEAD and
            preflight.get("historicalPathsChecked") == 1230 and
            preflight.get("successorChangesChecked") == 10 and
            preflight.get("manifestCounts") == [1080, 1179, 1230] and
            preflight.get("historicalPinsRewritten") is False and
            preflight.get("legacyValidatorsModified") is False and
            preflight.get("legacyDirectPass") is False and
            preflight.get("rightsStatus") == "UNKNOWN" and
            preflight.get("publicationDecision") == "HOLD" and
            preflight.get("publishable") is False and
            preflight.get("canonicalWrites") == 0 and
            preflight.get("learnerEvidenceWrites") == 0,
            "PREFLIGHT_INTEGRITY_OR_APPROVAL_ESCALATION")
    head = preflight.get("candidateHead")
    require(type(head) is str and len(head) == 40 and
            all(c in "0123456789abcdef" for c in head), "BAD_CANDIDATE_HEAD")
    require(v3.blob_sha(v3.read_source(root, SELF)) == preflight.get("candidateVerifierBlob"),
            "NATIVE_VERIFIER_BYTES_CHANGED")
    # Compare the native extraction to the entire pinned Git commit tree, not
    # only to old manifests that predate Scheduling Navigation's own files.
    files = preflight.get("committedFiles")
    require(type(files) is list and len(files) == preflight.get("committedFileCount")
            and len(files) > 1230, "INCOMPLETE_COMMITTED_FILE_INVENTORY")
    paths = set()
    for row in files:
        require(type(row) is dict and set(row) == {"path", "mode", "gitBlobSha"},
                "INVALID_COMMITTED_FILE_RECORD")
        name = v3.safe_path(row["path"])
        require(name not in paths, "DUPLICATE_COMMITTED_FILE:" + name)
        paths.add(name)
        require(row["mode"] in ("100644", "100755") and
                type(row["gitBlobSha"]) is str and
                len(row["gitBlobSha"]) == 40 and
                all(c in "0123456789abcdef" for c in row["gitBlobSha"]),
                "INVALID_COMMITTED_FILE_IDENTITY:" + name)
        raw = v3.read_source(root, name)
        require(v3.blob_sha(raw) == row["gitBlobSha"],
                "NATIVE_COMMITTED_TREE_BLOB_CHANGED:" + name)
        mode = "100755" if (root / name).stat().st_mode & 0o111 else "100644"
        require(mode == row["mode"], "NATIVE_COMMITTED_TREE_MODE_CHANGED:" + name)
    found = set()
    for file in root.rglob("*"):
        require(not file.is_symlink(), "NATIVE_EXTRA_SYMLINK:" + str(file))
        if file.is_file():
            rel = file.relative_to(root).as_posix()
            require(rel not in found, "NATIVE_DUPLICATE_FILE:" + rel)
            found.add(rel)
    require(found == paths, "NATIVE_UNEXPECTED_OR_MISSING_FILES")
    pins = authoritative_pins(root)
    for name, original in pins.items():
        raw = v3.read_source(root, name)
        require(v3.blob_sha(raw) == expected_blob(name, original),
                "NATIVE_BLOB_CHANGED:" + name)
        if name not in v3.CANDIDATE_BLOBS:
            require(v3.sha256(raw) == original["sha256"],
                    "NATIVE_SHA_CHANGED:" + name)
        mode = "100755" if (root / name).stat().st_mode & 0o111 else "100644"
        require(mode == original["mode"], "NATIVE_FILE_MODE_CHANGED:" + name)
    return {"status": "PASS_SCOPED_NATIVE_CANDIDATE_IDENTITY",
            "historicalPathsChecked": len(pins),
            "successorChangesChecked": len(v3.CANDIDATE_BLOBS),
            "candidateHead": head}


def check_held_model(data: dict) -> None:
    require(type(data) is dict, "INVALID_MODEL")
    for field, val in HOLD.items():
        require(data.get(field) == val, "MODEL_APPROVAL_ESCALATION:" + field)
    for field in ("expertApproval", "officialMappingApproval", "canonicalApproval"):
        if field in data:
            require(data[field] == "HOLD", "MODEL_APPROVAL_ESCALATION:" + field)
    require(data.get("reviewer") is None and data.get("decision") is None and
            data.get("semanticEquivalenceApproved") is False,
            "MODEL_REVIEW_OR_SEMANTIC_ESCALATION")


def validate_candidate_models(root: Path) -> list[dict]:
    from content_integrity import Checker, markdown_links
    from content_schema_validation import dependencies, reject_external_refs, deny_retrieval
    from jsonschema import Draft202012Validator
    from referencing import Registry
    import six_package_sql_integration as six
    import seven_package_companion_integration as seven
    import scheduling_navigation_integration as scheduling

    dependencies()
    result = []
    modules = (six, seven, scheduling)
    for (name, folder, _), module in zip(LEGACY, modules):
        directory = root / "content" / "integrations" / folder
        expected = module.model(root)
        check_held_model(expected)
        index = v3.strict_json(v3.read_source(root,
                       "content/integrations/" + folder + "/index.json"))
        check_held_model(index)
        require(expected == index, "SUCCESSOR_INDEX_DRIFT:" + name)
        schema = v3.strict_json(v3.read_source(root,
                       "content/integrations/" + folder + "/integration.schema.json"))
        reject_external_refs(schema)
        Draft202012Validator.check_schema(schema)
        errors = list(Draft202012Validator(
            schema, registry=Registry(retrieve=deny_retrieval)).iter_errors(index))
        require(not errors, "SUCCESSOR_SCHEMA_INVALID:" + name)
        require(module.render(expected) ==
                (directory / "README.ko.md").read_text(encoding="utf-8"),
                "SUCCESSOR_READER_DRIFT:" + name)
        pages = [directory / "README.ko.md"]
        if name == "SchedulingNavigation":
            pages.append(directory / "semantic-review.ko.md")
        checker = Checker(root)
        links = 0
        for page in pages:
            for href in markdown_links(page.read_text(encoding="utf-8")):
                checker.local(page.parent, href, page, name)
                links += 1
        require(not checker.errors, "SUCCESSOR_LINKS_INVALID:" + name)
        result.append({"name": name, "status": "PASS",
                       "index": "PASS", "schema": "PASS", "render": "PASS",
                       "links": "PASS", "linkCount": links, "approval": "HOLD",
                       "legacyDirectPass": False})
    return result


def validate_native(root: Path, preflight: dict) -> dict:
    root = root.resolve(strict=True)
    native = verify_native_archive(root, preflight)
    checks = validate_candidate_models(root)
    require(len(checks) == 3 and all(x["status"] == "PASS" for x in checks),
            "INCOMPLETE_SUCCESSOR_VALIDATION")
    return {
        "status": "PASS_SCOPED_SUCCESSOR_AWARE_READ_ONLY",
        "scope": "NEW_SOURCE_IDENTITY_INDEX_SCHEMA_RENDER_LINKS_NOT_LEGACY_DIRECT_PASS",
        "nativeSource": native, "checks": checks,
        "candidateHead": preflight["candidateHead"],
        "historicalV3Head": V3_HEAD,
        "historicalDirectLinux3of3": "SEPARATE_USER_REPORTED_EVIDENCE",
        "legacyDirectAllPass": False, "legacyGatesBypassed": False,
        "historicalPinsRewritten": False, "remoteCI": "NOT_ASSESSED",
        "productTests": "NOT_RUN", "canonicalApproval": "HOLD",
        "expertApproval": "HOLD", "officialMappingApproval": "HOLD",
        "rightsStatus": "UNKNOWN", "publicationDecision": "HOLD",
        "publishable": False, "canonicalWrites": 0,
        "learnerEvidenceWrites": 0,
    }


def save(report: dict, output: Path, roots: list[Path]) -> None:
    dest = output.resolve()
    require(not dest.exists(), "OUTPUT_ALREADY_EXISTS")
    for root in roots:
        abs_root = root.resolve(strict=True)
        require(dest != abs_root and abs_root not in dest.parents,
                "OUTPUT_MUST_BE_OUTSIDE_SOURCE_ROOT")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action", choices=("preflight", "native"))
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--source-root", type=Path)
    ap.add_argument("--preflight", type=Path)
    ap.add_argument("--output", type=Path)
    args = ap.parse_args()
    try:
        if args.action == "preflight":
            require(args.source_root is not None and args.preflight is None,
                    "PRECHECK_ARGUMENT_ERROR")
            report = verify_git_candidate(args.root, args.source_root)
            roots = [args.root, args.source_root]
        else:
            require(args.preflight is not None and args.source_root is None,
                    "NATIVE_ARGUMENT_ERROR")
            report = validate_native(args.root,
                                     v3.strict_json(args.preflight.read_bytes()))
            roots = [args.root]
        if args.output is not None:
            save(report, args.output, roots)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, OSError, KeyError, TypeError, RuntimeError) as exc:
        print(json.dumps({"status": "FAIL_CLOSED", "errorType": type(exc).__name__,
                          "error": str(exc), "publishable": False}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
