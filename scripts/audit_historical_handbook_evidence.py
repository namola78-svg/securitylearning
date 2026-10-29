#!/usr/bin/env python3
"""Audit historical integrated-handbook snapshots without inventing raw versions.

This is source-provenance inventory, not raw-library-file verification.
Do not infer historical v1-v15 raw bytes from preserved JSON snapshots or v47.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "content/drafts/info-process-engineer/"
SOURCE_LIBRARY_ID = "libfile_338e64b2139c8191918a1ccc58525ba9"
SNAPSHOT = re.compile(
    r"^content/drafts/info-process-engineer/[^/]+/"
    r"source\.snapshot(?:\.v[0-9]+)?\.json$"
)
VERSIONED = re.compile(r"source\.snapshot\.v([0-9]+)\.json$")
RAW_REQUESTED = range(7, 16)
MANIFEST = "ontology/original-source-v1/manifest.json"


def require(ok, code):
    if not ok:
        raise ValueError(code)


def canonical(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest()


def strict(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, "DUPLICATE_JSON_KEY:" + key)
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=unique,
                      parse_constant=lambda x: (_ for _ in ()).throw(
                          ValueError("NON_FINITE_JSON_VALUE:" + x)))


def tracked_snapshots(root):
    out = subprocess.run(
        ["git", "ls-files", "-z", "--", PREFIX],
        cwd=root, capture_output=True, check=True,
    ).stdout
    return sorted(path.decode("utf-8") for path in out.split(b"\0")
                  if path and SNAPSHOT.fullmatch(path.decode("utf-8")))


def read_snapshot(root, relative):
    require(SNAPSHOT.fullmatch(relative), "UNSUPPORTED_SNAPSHOT_PATH")
    candidate = (root / relative).resolve()
    require(candidate.is_relative_to(root), "SOURCE_PATH_ESCAPE")
    source = strict(candidate.read_bytes())
    require(source.get("format") == "securitylearning.editorial-source-snapshot",
            "NOT_EDITORIAL_SNAPSHOT:" + relative)
    require(source.get("rightsStatus") == "UNKNOWN" and
            source.get("publicationDecision") == "HOLD" and
            source.get("publishable") is False,
            "SNAPSHOT_PUBLICATION_ESCALATION:" + relative)
    origin = source.get("source")
    require(isinstance(origin, dict) and
            origin.get("libraryFileId") == SOURCE_LIBRARY_ID,
            "HISTORICAL_LIBRARY_ID_DRIFT:" + relative)
    version = origin.get("versionId")
    require(isinstance(version, (str, int)) and str(version).isdigit()
            and int(version) > 0, "SNAPSHOT_VERSION_MISSING:" + relative)
    version = int(version)
    match = VERSIONED.fullmatch(PurePosixPath(relative).name)
    if match:
        require(int(match.group(1)) == version,
                "SNAPSHOT_FILENAME_VERSION_DRIFT:" + relative)
    entities = source.get("entities")
    pointers = origin.get("entityPointers")
    require(isinstance(entities, list) and entities,
            "SNAPSHOT_ENTITIES_MISSING:" + relative)
    require(isinstance(pointers, dict), "SNAPSHOT_ORIGIN_POINTERS_MISSING:" + relative)
    ids = [row.get("id") if isinstance(row, dict) else None
           for row in entities]
    require(all(isinstance(i, str) and i for i in ids),
            "SNAPSHOT_ENTITY_ID_MISSING:" + relative)
    require(len(set(ids)) == len(ids), "SNAPSHOT_DUPLICATE_ENTITY_ID:" + relative)
    require(set(ids) == set(pointers), "SNAPSHOT_ORIGIN_POINTER_ID_DRIFT:" + relative)
    require(all(isinstance(ptr, str) and
                re.fullmatch(r"/entities/(0|[1-9][0-9]*)", ptr)
                for ptr in pointers.values()),
            "SNAPSHOT_ORIGIN_POINTER_MALFORMED:" + relative)
    require(len(set(pointers.values())) == len(pointers),
            "SNAPSHOT_ORIGIN_POINTER_DUPLICATE:" + relative)
    require(canonical(entities) == source.get("entitiesSha256"),
            "SNAPSHOT_ENTITY_COLLECTION_HASH_DRIFT:" + relative)
    return {
        "path": relative,
        "reportedSourceVersion": version,
        "preservedEntities": len(ids),
        "collectionSha256": source["entitiesSha256"],
        "reportedRawFileSha256": origin.get("fixedRawFileSha256"),
        "rawHtmlBytesVerifiedHere": False,
        "state": "SNAPSHOT_SEMANTIC_JSON_SHA_VERIFIED_RAW_NOT_VERIFIED",
    }


def audit(root, paths, *, min_expected_snapshots=30):
    root = Path(root).resolve()
    paths = sorted(set(paths))
    require(len(paths) >= min_expected_snapshots,
            "HISTORICAL_SNAPSHOT_DISCOVERY_SHRANK")
    records = [read_snapshot(root, p) for p in paths]
    by_version = defaultdict(list)
    for entry in records:
        by_version[entry["reportedSourceVersion"]].append(entry)
    raw_ver = strict((root / MANIFEST).read_bytes())
    candidates = [entry for entry in raw_ver.get("sources", [])
                  if entry.get("libraryFileId") == SOURCE_LIBRARY_ID]
    require(len(candidates) == 1, "FIXED_V47_ORIGIN_MANIFEST_NOT_UNIQUE")
    v47 = candidates[0]
    require(v47.get("contentRevision", "").startswith("1.47-")
            and re.fullmatch(r"[0-9a-f]{64}", v47.get("rawSha256", "")),
            "FIXED_V47_ORIGIN_PIN_CHANGED")
    # A version claim is not an authenticated historical raw byte hash.
    # Never assign the fixed v47 raw SHA to any earlier snapshot.
    requested = []
    for version in RAW_REQUESTED:
        snaps = by_version.get(version, [])
        requested.append({
            "version": version,
            "trackedSnapshotCount": len(snaps),
            "preservedEntityRecords": sum(r["preservedEntities"] for r in snaps),
            "snapshotJsonIntegrity": "PASS_SCOPED" if snaps else "NO_TRACKED_SNAPSHOT",
            "historicalRawHtmlByteVerification": "NOT_VERIFIED",
            "rawSha256": None,
        })
    return {
        "status": "PASS_SCOPED",
        "scope": "TRACKED_HISTORICAL_SNAPSHOT_INTEGRITY_AND_RAW_EVIDENCE_GAPS",
        "sourceLibraryFileId": SOURCE_LIBRARY_ID,
        "trackedSnapshotsValidated": len(records),
        "reportedHistoricalVersions": sorted(by_version),
        "requestedRawVersions": requested,
        "historicalRawVersionsVerified": 0,
        "fixedV47Origin": {
            "sourceRevision": v47["contentRevision"],
            "recordedSha256": v47["rawSha256"],
            "status": "PRIOR_RAW_VERIFICATION_SEPARATE_NOT_REPLAYED",
        },
        "boundaries": {
            "snapshotVersionsAreSourceReported": True,
            "historicalRawBytes": "NOT_VERIFIED",
            "sourceSnapshotEquivalenceToRaw": "NOT_ASSUMED",
            "allRepositoryJsonSemantics": "NOT_RUN",
            "canonicalAuthority": "HOLD",
            "rightsStatus": "UNKNOWN",
            "publicationDecision": "HOLD",
            "publishable": False,
            "canonicalWrites": 0,
            "learnerEvidenceWrites": 0,
            "remoteCI": "NOT_RUN",
        },
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    try:
        root = args.root.resolve()
        result = audit(root, tracked_snapshots(root))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        print(json.dumps({"status": "FAIL", "reason": str(exc),
                          "publishable": False}, ensure_ascii=False),
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
