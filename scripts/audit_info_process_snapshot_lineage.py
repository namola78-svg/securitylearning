#!/usr/bin/env python3
"""Fail-closed read-only audit of 12 original/versioned info-processing snapshots.

External Library file bytes and parent bundle hashes are declared evidence,
not independently verified external files in this scoped audit.
"""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

PIN_HEAD = "5818411334ca541498dbd9f950df77df3c65cad7"
ROOT = "content/drafts/info-process-engineer"
CASES = (
    ("c14", 13, 38, 43), ("c13", 13, 23, 41),
    ("c09-a", 11, 23, 38), ("c09-b", 11, 25, 42),
    ("c12", 13, 26, 42), ("c03", 15, 41, 56),
    ("c15", 13, 43, 48), ("c16", 10, 27, 48),
    ("c11", 12, 44, 49), ("c08", 10, 26, 48),
    ("c02", 15, 38, 42), ("c10", 12, 28, 65),
)
EXPECTED_FOREIGN_ID = "editorial:objective:6085299c-5ff2-5dd2-9673-54732001031c"
LEGACY_REVISION_ABSENT = frozenset({"c09-a", "c09-b", "c08", "c16"})
ALLOWED_LESSON_EDITS = frozenset({
    "objectiveIds", "contentBlockIds", "questionIds", "flashcardIds",
    "practiceIds", "referenceIds", "scopeLimit",
})
SHA256 = re.compile(r"[a-f0-9]{64}\Z")


def require(value, reason):
    if not value:
        raise ValueError(reason)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def sha(value):
    return hashlib.sha256(value).hexdigest()


def strict(raw):
    def pairs(values):
        data = {}
        for key, value in values:
            require(key not in data, "DUPLICATE_JSON_KEY:" + key)
            data[key] = value
        return data
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
                      parse_constant=lambda s: (_ for _ in ()).throw(
                          ValueError("NON_FINITE_JSON:" + s)))


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args])


def read_immutable(root, rel, tracked):
    require(rel in tracked and rel.startswith(ROOT + "/") and
            rel.endswith(".json") and ".." not in rel.split("/"),
            "UNTRACKED_OR_UNSAFE_SOURCE:" + rel)
    path = root / rel
    real = path.resolve(strict=True)
    require(real.is_relative_to(root) and real.is_file() and
            not path.is_symlink(), "SOURCE_PATH_UNSAFE:" + rel)
    actual = path.read_bytes()
    committed = git(root, "show", "HEAD:" + rel)
    require(actual == committed or actual.replace(b"\r\n", b"\n") == committed,
            "WORKTREE_BLOB_CHANGED:" + rel)
    return strict(committed), {"path": rel, "gitBlobSha": git(
        root, "rev-parse", "HEAD:" + rel).decode().strip(),
        "fileSha256": sha(committed)}


def check_source(data, path):
    require(data["rightsStatus"] == "UNKNOWN" and
            data["publicationDecision"] == "HOLD" and
            data["publishable"] is False,
            "SNAPSHOT_AUTHORITY_DRIFT:" + path)
    require(data["format"] == "securitylearning.editorial-source-snapshot" and
            data["formatRevision"] == 1,
            "SNAPSHOT_FORMAT_DRIFT:" + path)
    require(data["canonicalHashEncoding"] ==
            "UTF-8 JSON sort_keys=true ensure_ascii=false separators=comma-colon",
            "UNEXPECTED_CANONICAL_HASH_CONTRACT:" + path)
    entities = data["entities"]
    require(isinstance(entities, list) and
            sha(canonical(entities)) == data["entitiesSha256"],
            "ENTITY_LIST_HASH_DRIFT:" + path)
    ids = [e["id"] for e in entities]
    require(len(ids) == len(set(ids)), "DUPLICATE_SNAPSHOT_ID:" + path)
    require(all(isinstance(x, str) and x.startswith("editorial:") for x in ids),
            "UNEXPECTED_SNAPSHOT_ID:" + path)
    return {e["id"]: e for e in entities}


def check_expansion(entity, source, chapter):
    require(isinstance(entity.get("additionKind"), str) and
            bool(entity["additionKind"].strip()),
            "ADDITION_KIND_MISSING:" + entity["id"])
    prov = entity.get("provenance")
    require(isinstance(prov, dict) and
            prov.get("kind") == "ORIGINAL_EDITORIAL_EXPANSION" and
            prov.get("parentLibraryFileId") == source["libraryFileId"] and
            isinstance(prov.get("parentBundleSha256"), str) and
            SHA256.fullmatch(prov["parentBundleSha256"]) is not None and
            prov.get("existingSourceFileModified") is False and
            isinstance(prov.get("expansionKey"), str) and
            prov["expansionKey"].strip(),
            "EXPANSION_PROVENANCE_INVALID:" + entity["id"])
    return {"kind": "ORIGINAL_EDITORIAL_EXPANSION",
            "parentBundleHashDeclaredOnly": prov["parentBundleSha256"],
            "origin": "SHAPE_VERIFIED_EXTERNAL_PARENT_BYTES_NOT_VERIFIED"}


def check_foreign_source(entity, chapter):
    require(chapter == "c03" and entity["id"] == EXPECTED_FOREIGN_ID and
            entity["kind"] == "LearningObjective", "UNKNOWN_FOREIGN_SOURCE_ENTITY")
    prov = entity.get("provenance")
    require(isinstance(prov, dict) and
            isinstance(prov.get("libraryFileId"), str) and
            prov["libraryFileId"].startswith("libfile_") and
            isinstance(prov.get("filename"), str) and prov["filename"].endswith(".html") and
            isinstance(prov.get("sourceJsonPointer"), str) and
            prov["sourceJsonPointer"].startswith("/lessons/") and
            isinstance(prov.get("readTextSha256"), str) and
            SHA256.fullmatch(prov["readTextSha256"]) is not None,
            "FOREIGN_SOURCE_PROVENANCE_INVALID")
    return {"kind": "CROSS_LIBRARY_SOURCE_REFERENCE",
            "libraryFileId": prov["libraryFileId"],
            "libraryFilename": prov["filename"],
            "sourceJsonPointer": prov["sourceJsonPointer"],
            "declaredReadTextSha256": prov["readTextSha256"],
            "origin": "STRUCTURE_VERIFIED_EXTERNAL_LIBRARY_BYTES_NOT_VERIFIED"}


def inspect_pair(old, new, chapter, version, expected_old, expected_new):
    base = f"{chapter}:v{version}"
    old_ids = check_source(old, base + ":old")
    new_ids = check_source(new, base + ":new")
    require((len(old_ids), len(new_ids)) == (expected_old, expected_new),
            "SNAPSHOT_COUNTS_DRIFT:" + base)
    a, b = old["source"], new["source"]
    require(a["libraryFileId"] == b["libraryFileId"] and
            a["filename"] == b["filename"] and
            a["format"] == b["format"] and
            int(a["versionId"]) < int(b["versionId"]) == version,
            "SOURCE_VERSION_LINEAGE_DRIFT:" + base)
    require(a["modifiedAt"] <= b["modifiedAt"], "SOURCE_MODIFIED_AT_REGRESSED:" + base)
    oldkeys, newkeys = set(old_ids), set(new_ids)
    removed = sorted(oldkeys - newkeys)
    require(not removed, "REMOVED_SOURCE_ENTITY:" + base)
    changed = sorted(k for k in oldkeys & newkeys
                     if canonical(old_ids[k]) != canonical(new_ids[k]))
    require(len(changed) == 1 and changed[0] == old["entities"][0]["id"]
            == new["entities"][0]["id"], "SHARED_ENTITY_DRIFT:" + base)
    lesson_old, lesson_new = old_ids[changed[0]], new_ids[changed[0]]
    require(lesson_old["kind"] == lesson_new["kind"] == "Lesson" and
            canonical(lesson_old["provenance"]) == canonical(lesson_new["provenance"]) and
            canonical(lesson_old["sourcePayload"]) == canonical(lesson_new["sourcePayload"]),
            "LESSON_ORIGINAL_PROVENANCE_CHANGED:" + base)
    fields = sorted(set(lesson_old) | set(lesson_new))
    changed_fields = [k for k in fields if lesson_old.get(k) != lesson_new.get(k)]
    require(set(changed_fields).issubset(ALLOWED_LESSON_EDITS) and
            "scopeLimit" in changed_fields,
            "LESSON_UNAPPROVED_FIELD_CHANGED:" + base)
    added_ids = sorted(newkeys - oldkeys)
    require(len(added_ids) == expected_new - expected_old,
            "ADDITION_COUNT_DRIFT:" + base)
    kinds = Counter()
    origins = Counter()
    details = []
    for uid in added_ids:
        e = new_ids[uid]
        require(e["rightsStatus"] == "UNKNOWN" and
                e["publicationDecision"] == "HOLD" and
                e["canonicalId"] is None and
                e["reviewState"] == "NOT_REVIEWED",
                "ADDED_ENTITY_APPROVAL_ESCALATION:" + uid)
        if chapter == "c03" and uid == EXPECTED_FOREIGN_ID:
            origin = check_foreign_source(e, chapter)
        else:
            origin = check_expansion(e, b, chapter)
        kinds[e["kind"]] += 1
        origins[origin["kind"]] += 1
        details.append({"id": uid, "kind": e["kind"],
                        "entitySha256": sha(canonical(e)),
                        "provenance": origin})
    original_revision = a.get("contentRevision")
    later_revision = b.get("contentRevision")
    require(isinstance(later_revision, str) and bool(later_revision.strip()),
            "LATER_CONTENT_REVISION_MISSING:" + base)
    if original_revision is None:
        require(chapter in LEGACY_REVISION_ABSENT,
                "UNEXPECTED_LEGACY_REVISION_ABSENCE:" + base)
    else:
        require(isinstance(original_revision, str) and bool(original_revision.strip())
                and chapter not in LEGACY_REVISION_ABSENT,
                "LEGACY_CONTENT_REVISION_CONTRACT_DRIFT:" + base)
    return {"chapter": chapter, "baseVersion": int(a["versionId"]),
            "laterVersion": version, "libraryFileId": b["libraryFileId"],
            "filename": b["filename"],
            "contentRevisions": [original_revision, later_revision],
            "originalContentRevisionPresent": original_revision is not None,
            "counts": {"before": expected_old, "after": expected_new,
                       "added": len(added_ids), "removed": len(removed),
                       "changedShared": len(changed)},
            "lessonId": lesson_new["id"],
            "lessonChangedFields": changed_fields,
            "newKinds": dict(sorted(kinds.items())),
            "newProvenanceTypes": dict(sorted(origins.items())),
            "addedEntities": details,
            "sourceLibraryBytesVerified": False}


def audit(root):
    root = root.resolve(strict=True)
    require(git(root, "rev-parse", "HEAD").decode().strip() == PIN_HEAD,
            "PR145_SOURCE_HEAD_CHANGED")
    require(not git(root, "status", "--porcelain", "--untracked-files=no").strip(),
            "TRACKED_INPUT_DIRTY")
    files = set(x.decode("utf-8") for x in git(root, "ls-files", "-z", "--", ROOT).split(b"\0") if x)
    reports, receipts, external = [], [], []
    totals = Counter()
    all_added = defaultdict(list)
    for chapter, version, expected_old, expected_new in CASES:
        paths = [f"{ROOT}/{chapter}/source.snapshot.json",
                 f"{ROOT}/{chapter}/source.snapshot.v{version}.json"]
        old, r1 = read_immutable(root, paths[0], files)
        new, r2 = read_immutable(root, paths[1], files)
        record = inspect_pair(old, new, chapter, version, expected_old, expected_new)
        reports.append(record)
        receipts.extend([r1, r2])
        totals.update(record["newProvenanceTypes"])
        for item in record["addedEntities"]:
            all_added[item["id"]].append(chapter)
            if item["provenance"]["kind"] == "CROSS_LIBRARY_SOURCE_REFERENCE":
                external.append({"chapter": chapter, "id": item["id"],
                                 "source": item["provenance"]})
    counts = {"before": sum(r["counts"]["before"] for r in reports),
              "after": sum(r["counts"]["after"] for r in reports),
              "added": sum(r["counts"]["added"] for r in reports),
              "removed": sum(r["counts"]["removed"] for r in reports),
              "changedShared": sum(r["counts"]["changedShared"] for r in reports)}
    require(counts == {"before": 382, "after": 562, "added": 180,
                       "removed": 0, "changedShared": 12},
            "AGGREGATE_COUNTS_DRIFT")
    require(dict(totals) == {"ORIGINAL_EDITORIAL_EXPANSION": 179,
                             "CROSS_LIBRARY_SOURCE_REFERENCE": 1} and
            len(external) == 1 and external[0]["id"] == EXPECTED_FOREIGN_ID,
            "PROVENANCE_CLASS_COUNTS_DRIFT")
    duplicate_new = {k: v for k, v in all_added.items() if len(v) > 1}
    return {"status": "PASS_SCOPED_LINEAGE_NOT_CANONICAL",
            "scope": "12_PINNED_SNAPSHOT_PAIRS_AND_180_ADDED_OCCURRENCES",
            "sourceHead": PIN_HEAD, "counts": counts,
            "provenanceClasses": dict(totals),
            "distinctAddedIds": len(all_added),
            "crossChapterNewIdReuses": duplicate_new,
            "unverifiedExternalLibraryReferences": external,
            "unverifiedSourceBundleHashes": 179,
            "fileReceipts": receipts,
            "chapters": reports,
            "limits": ["EXTERNAL_LIBRARY_CONTENT_BYTES_NOT_READ_OR_HASH_VERIFIED",
                       "RIGHTS_STATUS_UNKNOWN", "OFFICIAL_MAPPING_AND_CANONICAL_APPROVAL_HOLD",
                       "NO_RUNTIME_OR_LEARNER_EVIDENCE_WRITES"],
            "canonicalApproval": "HOLD", "rightsStatus": "UNKNOWN",
            "publicationDecision": "HOLD", "publishable": False}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--check-only", action="store_true")
    args = ap.parse_args()
    try:
        root = args.root.resolve(strict=True)
        result = audit(root)
        if args.check_only:
            print(json.dumps({"status": "CHECK_ONLY_READY",
                              "sourceHead": result["sourceHead"],
                              "counts": result["counts"],
                              "provenanceClasses": result["provenanceClasses"]},
                             ensure_ascii=False))
            return 0
        require(args.out is not None, "OUTPUT_REQUIRED")
        out = args.out.resolve()
        require(not out.exists() and not out.is_relative_to(root),
                "OUTPUT_MUST_BE_NEW_OUTSIDE_REPO")
        out.mkdir(parents=True)
        result["recordedAt"] = datetime.now(timezone.utc).isoformat()
        (out / "snapshot-lineage-evidence.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
        summary = {k: result[k] for k in ("status", "sourceHead", "counts",
                                           "provenanceClasses", "distinctAddedIds",
                                           "unverifiedExternalLibraryReferences",
                                           "limits", "canonicalApproval",
                                           "rightsStatus", "publicationDecision")}
        (out / "summary.json").write_text(json.dumps(
            summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"status": result["status"], "counts": result["counts"],
                          "provenanceClasses": result["provenanceClasses"],
                          "output": str(out)}, ensure_ascii=False))
        return 0
    except Exception as exc:
        print(json.dumps({"status": "HOLD",
                          "error": type(exc).__name__ + ": " + str(exc)},
                         ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
