#!/usr/bin/env python3
"""Read-only, provenance-limited reconciliation of module sourceEntityId references.

A match proves only that tracked repository snapshot JSON preserves the claimed
semantic JSON entity bytes. It does not prove the original library file's raw
bytes, rights, semantic equivalence, canonical authority or publication.
"""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import repository_editorial_id_audit as inventory

SNAPSHOT_NAME = re.compile(r"^source\.snapshot(?:\.v[0-9]+)?\.json$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
MODULE_SUFFIX = "/module.json"


def require(ok, code):
    if not ok:
        raise ValueError(code)


def digest(value):
    raw = json.dumps(value, sort_keys=True, ensure_ascii=False,
                     separators=(",", ":"), allow_nan=False).encode("utf-8")
    return sha256(raw).hexdigest()


def snapshot_records(root, tracked, directory):
    """Resolve only Git-tracked snapshots within this exact module directory."""
    candidates = sorted(p for p in tracked if p.startswith(directory + "/")
                        and PurePosixPath(p).parent.as_posix() == directory
                        and SNAPSHOT_NAME.fullmatch(PurePosixPath(p).name))
    records = {}
    by_id = {}
    for path in candidates:
        doc = inventory._load(root, path)
        require(doc.get("publishable") is False and
                doc.get("publicationDecision") == "HOLD" and
                doc.get("rightsStatus") == "UNKNOWN",
                "SNAPSHOT_AUTHORITY_ESCALATION:" + path)
        entities = doc.get("entities")
        require(isinstance(entities, list), "SNAPSHOT_ENTITIES_INVALID:" + path)
        expected = doc.get("entitiesSha256")
        require(isinstance(expected, str) and SHA256.fullmatch(expected),
                "SNAPSHOT_HASH_MISSING:" + path)
        require(digest(entities) == expected, "SNAPSHOT_COLLECTION_HASH_MISMATCH:" + path)
        unique = set()
        for index, value in enumerate(entities):
            identity = value.get("id") if isinstance(value, dict) else None
            require(isinstance(identity, str) and identity,
                    "SNAPSHOT_ID_MISSING:" + path)
            require(identity not in unique, "SNAPSHOT_DUPLICATE_ID:" + path)
            unique.add(identity)
            row = {"path": path, "pointer": "/entities/" + str(index),
                   "hash": digest(value)}
            by_id.setdefault(identity, []).append(row)
        records[path] = len(entities)
    return records, by_id


def resolve_module(root, tracked, path, local_ids=()):
    """Verify module claim against local versioned snapshots without redefining IDs."""
    doc = inventory._load(root, path)
    directory = path.rsplit("/", 1)[0]
    snapshots, by_id = snapshot_records(root, tracked, directory)
    require(snapshots, "NO_TRACKED_SOURCE_SNAPSHOT:" + path)
    results = []
    for kind, rows in (("learningObjectives", doc.get("learningObjectives", [])),
                       ("contentBlocks", doc.get("contentBlocks", []))):
        require(isinstance(rows, list), "INVALID_MODULE_ROWS:" + path)
        for index, row in enumerate(rows):
            sid = row.get("sourceEntityId")
            if sid is None:
                continue
            require(isinstance(sid, str) and sid.startswith("editorial:"),
                    "INVALID_SOURCE_ENTITY_ID:" + path)
            claims = []
            pointer_claims = 0
            for source_name in ("sourceReference", "currentSourceReference"):
                source = row.get(source_name)
                if source is None:
                    continue
                require(isinstance(source, dict), "INVALID_SOURCE_REFERENCE:" + path)
                claimed_id = source.get("entityId") or source.get("sourceEntityId")
                require(claimed_id is None or claimed_id == sid,
                        "SOURCE_REFERENCE_ID_CONFLICT:" + path)
                file_name = source.get("snapshotFile")
                if source_name == "currentSourceReference":
                    require(file_name is not None and
                            source.get("entitySha256") is not None,
                            "CURRENT_SOURCE_PIN_REQUIRED:" + path)
                if file_name is not None:
                    require(isinstance(file_name, str) and
                            SNAPSHOT_NAME.fullmatch(file_name),
                            "SOURCE_REFERENCE_SNAPSHOT_PATH_INVALID:" + path)
                    require(directory + "/" + file_name in tracked,
                            "CLAIMED_SNAPSHOT_NOT_TRACKED:" + path)
                pointer = source.get("jsonPointer")
                if pointer is not None:
                    require(isinstance(pointer, str) and
                            pointer.startswith("/entities/"),
                            "INVALID_SOURCE_POINTER:" + path)
                    pointer_claims += 1
                entity_hash = source.get("entitySha256")
                require(file_name is None or entity_hash is not None,
                        "PINNED_SOURCE_HASH_MISSING:" + path)
                if entity_hash is not None:
                    require(isinstance(entity_hash, str) and
                            SHA256.fullmatch(entity_hash),
                            "INVALID_CLAIMED_ENTITY_SHA:" + path)
                    claims.append({"source": source_name, "sha": entity_hash,
                                   "snapshot": file_name, "pointer": pointer})
            require(claims, "SOURCE_ENTITY_HASH_CLAIM_MISSING:" + path)
            candidates = by_id.get(sid, [])
            matched = [(candidate, claim) for candidate in candidates
                       for claim in claims if candidate["hash"] == claim["sha"]]
            # Every explicit snapshot+hash claim must match that named
            # snapshot. A successful hash match in another version must
            # never hide drift in the version the module actually pinned.
            def pinned_match(claim):
                return any(
                    cand["path"] == directory + "/" + claim["snapshot"]
                    and cand["hash"] == claim["sha"]
                    for cand in candidates
                )

            current_claims = [c for c in claims
                              if c["source"] == "currentSourceReference"
                              and c["snapshot"] is not None]
            legacy_claims = [c for c in claims
                             if c["source"] == "sourceReference"
                             and c["snapshot"] is not None]
            if not candidates:
                verdict = "MISSING_SNAPSHOT_ID"
            elif not all(pinned_match(c) for c in current_claims):
                verdict = "CURRENT_SNAPSHOT_PIN_CONFLICT"
            elif not all(pinned_match(c) for c in legacy_claims):
                verdict = "LEGACY_SNAPSHOT_PIN_CONFLICT"
            elif not matched:
                verdict = "SNAPSHOT_HASH_CONFLICT"
            else:
                verdict = "REPOSITORY_SNAPSHOT_ID_AND_HASH_MATCH"
            # A library-level /entities/N pointer can legitimately differ from
            # the selected repository snapshot's index. Do not invent a local
            # pointer equivalence; report exact matches only when observed.
            explicit_pointer_match = any(
                claim.get("pointer") == cand["pointer"]
                and (claim["snapshot"] is None or
                     cand["path"].endswith("/" + claim["snapshot"]))
                for cand, claim in matched
            )
            current_pin_match = any(
                claim["source"] == "currentSourceReference" and
                claim.get("snapshot") is not None and
                cand["path"].endswith("/" + claim["snapshot"])
                for cand, claim in matched
            )
            results.append({
                "kind": kind, "index": index, "id": sid,
                "scope": "LOCAL_PACKAGE_ID_REUSE" if sid in local_ids
                         else "EXTERNALLY_SCOPED_SOURCE_REFERENCE",
                "status": verdict,
                "snapshotMatches": len({cand["path"] for cand, _ in matched}),
                "matchedSnapshotPaths": sorted({cand["path"] for cand, _ in matched}),
                "currentSnapshotPinMatched": current_pin_match,
                "snapshotPointerExact": explicit_pointer_match,
                "pointerClaims": pointer_claims,
                "externalRawLibraryBytesVerified": False,
            })
    return {"path": path, "snapshots": snapshots, "references": results}


def reconcile(root, tracked, *, expected_external=284, expected_total=302,
              enforce_baseline=True):
    tracked = set(tracked)
    modules = sorted(p for p in tracked if p.startswith("content/drafts/")
                     and p.endswith(MODULE_SUFFIX))
    if enforce_baseline:
        require(len(modules) == 17, "MODULE_DISCOVERY_COUNT_DRIFT")
    outcomes = []
    for path in modules:
        directory = path.rsplit("/", 1)[0]
        package_path = directory + "/learning-package.json"
        local_ids = ()
        if package_path in tracked:
            package = inventory._load(root, package_path)
            local_ids = {e["id"] for e in package["entities"]}
        outcomes.append(resolve_module(root, tracked, path, local_ids))

    ref_rows = [r for module in outcomes for r in module["references"]]
    categories = Counter(r["status"] for r in ref_rows)
    scopes = Counter(r["scope"] for r in ref_rows)
    local = scopes["LOCAL_PACKAGE_ID_REUSE"]
    external = scopes["EXTERNALLY_SCOPED_SOURCE_REFERENCE"]
    if enforce_baseline:
        require(len(ref_rows) == expected_total and external == expected_external
                and local == expected_total - expected_external,
                "SOURCE_REFERENCE_COUNTS_DRIFT")
    problems = [r for r in ref_rows
                if r["status"] != "REPOSITORY_SNAPSHOT_ID_AND_HASH_MATCH"]
    result = {
        "status": "PASS_SCOPED" if not problems else "HOLD_UNRESOLVED",
        "scope": "TRACKED_MODULE_SOURCE_SNAPSHOTS_ONLY",
        "modules": len(modules),
        "snapshotFiles": sum(len(m["snapshots"]) for m in outcomes),
        "referenceOccurrences": len(ref_rows),
        "localPackageIdReuses": local,
        "externallyScopedReferences": external,
        "sourceBindingsByStatus": dict(sorted(categories.items())),
        "matchedExternalRepositorySnapshots": sum(
            r["status"] == "REPOSITORY_SNAPSHOT_ID_AND_HASH_MATCH"
            and r["scope"] == "EXTERNALLY_SCOPED_SOURCE_REFERENCE"
            for r in ref_rows),
        "matchedLocalRepositorySnapshots": sum(
            r["status"] == "REPOSITORY_SNAPSHOT_ID_AND_HASH_MATCH"
            and r["scope"] == "LOCAL_PACKAGE_ID_REUSE"
            for r in ref_rows),
        "currentSnapshotPinsMatched": sum(r["currentSnapshotPinMatched"]
                                         for r in ref_rows),
        "exactSnapshotPointerMatches": sum(r["snapshotPointerExact"]
                                           for r in ref_rows),
        "issues": [{"module": module["path"], **row}
                   for module in outcomes for row in module["references"]
                   if row["status"] != "REPOSITORY_SNAPSHOT_ID_AND_HASH_MATCH"][:25],
        "modulesByCount": [{"path": m["path"], "references": len(m["references"]),
                            "snapshotFiles": len(m["snapshots"])}
                           for m in outcomes],
        "boundaries": {
            "sourceOriginalLibraryRawBytes": "NOT_VERIFIED",
            "historicalLibraryPointerEquivalence": "NOT_ASSUMED",
            "semanticEquivalenceApproved": False,
            "rightsStatus": "UNKNOWN",
            "canonicalAuthority": "HOLD",
            "publicationDecision": "HOLD",
            "publishable": False,
            "canonicalWrites": 0,
            "learnerEvidenceWrites": 0,
            "wholeRepositorySemanticAuthority": "NOT_RUN",
            "remoteCI": "NOT_RUN",
        },
    }
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    try:
        root = args.root.resolve()
        result = reconcile(root, inventory.tracked_content_paths(root))
    except Exception as exc:
        print(json.dumps({"status": "FAIL", "reason": str(exc),
                          "publishable": False}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "PASS_SCOPED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
