"""Read-only consistency check for seven editorial source-link proposals.

Reuses the existing technical citation checker. PASS grants no source, rights,
mapping, expert, runtime, or publication approval. No network or file writes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from types import MappingProxyType
from pathlib import Path

import content_integrity as existing

ROOT = Path(__file__).resolve().parents[1]
REVIEW = "content/validation/review/technical-source-reuse-candidates-20261025.json"
BASE = "42ab9212a98aa315b3a24494c505946eabad9dc4"
PR103_BASE = "64f909f440fe2659f18ad149f9bd56e058c648e5"
PR103_REVIEW = "content/validation/review/technical-source-reuse-pr103-20261025.json"
PRIOR_REVIEW_SHA256 = "b359d91b9648ae5e9e0df78b113a0d6b396525c688ba461b84aceb5cfe340b98"
PR103_INPUT_PINS = MappingProxyType({'content/drafts/info-process-engineer/c04/module.json': {'path': 'content/drafts/info-process-engineer/c04/module.json', 'gitBlobSha': 'bf8d9f3a975d4de08f5d516f68062e2292975d2c', 'sha256': '94e84b8acf87b1e42514a600ed86d2ec25cbbde6442225dc73bfa2472e52f24f'}, 'scripts/content_integrity.py': {'path': 'scripts/content_integrity.py', 'gitBlobSha': '87448a89ddd3fd8516a4629d3c531e59f8599647', 'sha256': '0ee70a6ca2f05f529c4e06ba10dbcc45ba4df2abe0273f6d28fb8418f7700fa8'}})
PROFILES = MappingProxyType({"pr97": (BASE, REVIEW, 1), "pr103": (PR103_BASE, PR103_REVIEW, 2)})
COMPARISON = "7b096df3d19ee7e0842b830b59966fe5f968f594"
MODULES = tuple(f"content/drafts/info-process-engineer/c{i:02d}" for i in range(2, 8))
CORE = ("scripts/content_integrity.py", "scripts/integration_contract_validation.py",
        "content/validation/editorial-integrity.schema.json", "content/validation/ontology-catalog.json")
INPUTS = set(CORE) | {f"{base}/{name}" for base in MODULES for name in ("module.json", "source.snapshot.json")}
STATES = {"applyStatus": "PROPOSED_NOT_APPLIED", "rightsStatus": "UNKNOWN",
          "officialMappingApproval": "HOLD", "expertApproval": "HOLD",
          "publicationDecision": "HOLD", "publishable": False}
PAIR_STATES = {**STATES, "relation": "RELATED_EDITORIAL_REFERENCE_NOT_REPLACEMENT",
               "evidenceScope": "EDITORIAL_REFERENCE_ENTITY_ONLY", "recordReplacementAllowed": False,
               "primaryBodyIdentity": "UNPROVEN", "publisherVersionIdentity": "UNPROVEN"}
TOP_KEYS = set(STATES) | {"format", "formatRevision", "repository", "baseCommit", "comparisonCommit",
                        "generatedOn", "timeZone", "reviewState", "inputPins", "pairs", "limits"}
PAIR_KEYS = set(PAIR_STATES) | {"moduleId", "moduleFile", "historical", "sync", "capture", "scopeNotes"}
HISTORY_KEYS = {"localId", "jsonPointer", "semanticSha256", "checkedOn", "inspectionStatus", "snapshotValidation"}
SYNC_KEYS = {"localId", "jsonPointer", "semanticSha256"}
CAPTURE_KEYS = {"snapshotFile", "entityId", "entitySha256", "bundleJsonPointer", "localJsonPointer",
                "libraryFileId", "libraryVersionId", "libraryModifiedAt"}


def _file(root, path, allowed=None):
    if not isinstance(path, str) or not path or "\\" in path:
        raise ValueError("relative POSIX path required")
    parts = path.split("/")
    if any(part in ("", ".", "..") for part in parts) or Path(path).is_absolute():
        raise ValueError("unsafe path")
    if allowed is not None and path not in allowed:
        raise ValueError("path outside review cohort")
    current = root
    for part in parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("symlink is not a fixed review input")
    current.resolve().relative_to(root)
    if not current.is_file():
        raise ValueError("review input missing")
    return current


def check(root=ROOT, review_path=None, *, profile="pr97"):
    root = Path(root).resolve()
    errors, checked, preserved = [], [], {}
    checker = None
    review_sha256 = None
    prior_sha256 = None
    selected = PROFILES.get(profile) if isinstance(profile, str) else None
    selected_base = selected[0] if selected else None
    if review_path is None and selected:
        review_path = selected[1]

    def require(ok, code, at=""):
        if not ok:
            errors.append({"code": code, "at": at})

    def exact_states(value, expected, at):
        require(all(type(value.get(k)) is type(v) and value.get(k) == v for k, v in expected.items()),
                "REVIEW_STATE_PROMOTION_OR_INVALID", at)

    try:
        require(selected is not None, "REVIEW_PROFILE_INVALID")
        if selected is None:
            raise ValueError("unknown explicit profile")
        if profile == "pr103":
            require(review_path == PR103_REVIEW, "REVIEW_PROFILE_PATH_MISMATCH")
        require(isinstance(review_path, str) and review_path.startswith("content/validation/review/")
                and review_path.endswith(".json"), "REVIEW_PATH_INVALID")
        if errors:
            raise ValueError("review path")
        review_file = _file(root, review_path)
        review_sha256 = hashlib.sha256(review_file.read_bytes()).hexdigest()
        packet = existing.strict_json(review_file)
        require(isinstance(packet, dict), "REVIEW_FORMAT_INVALID")
        if not isinstance(packet, dict):
            raise ValueError("review object required")
        require(set(packet) == TOP_KEYS | ({"priorReview"} if profile == "pr103" else set()), "REVIEW_FIELDS_INVALID")
        exact_states(packet, {**STATES, "format": "securitylearning.technical-source-reuse-review",
                             "formatRevision": selected[2], "repository": "namola78-svg/securitylearning",
                             "baseCommit": selected_base, "comparisonCommit": COMPARISON,
                             "reviewState": "NOT_REVIEWED", "generatedOn": "2026-10-25", "timeZone": "Asia/Seoul"}, "")
        require(isinstance(packet.get("limits"), list) and bool(packet["limits"])
                and all(isinstance(v, str) and v.strip() for v in packet["limits"]), "REVIEW_LIMITS_INVALID")
        if profile == "pr103":
            prior_file = _file(root, REVIEW)
            prior_raw = prior_file.read_bytes()
            prior_sha256 = hashlib.sha256(prior_raw).hexdigest()
            require(prior_sha256 == PRIOR_REVIEW_SHA256, "PRIOR_REVIEW_CHANGED")
            prior = existing.strict_json(prior_file)
            require(packet.get("priorReview") == {"path": REVIEW, "sha256": PRIOR_REVIEW_SHA256,
                    "baseCommit": BASE, "head": "6fdca27cd6a623f5c7cde305db39685246a062dc"},
                    "PRIOR_REVIEW_BINDING_INVALID")
            require(packet.get("pairs") == prior.get("pairs"), "PR103_PAIR_BASELINE_CHANGED")
            expected_pins = [dict(PR103_INPUT_PINS[pin["path"]]) if pin["path"] in PR103_INPUT_PINS else pin
                             for pin in prior["inputPins"]]
            require(packet.get("inputPins") == expected_pins, "PR103_PIN_BASELINE_CHANGED")
        pins = packet.get("inputPins")
        require(isinstance(pins, list), "INPUT_PIN_SET_INVALID")
        if not isinstance(pins, list):
            raise ValueError("pins required")
        paths = [p.get("path") if isinstance(p, dict) else None for p in pins]
        require(len(paths) == len(INPUTS) and all(isinstance(p, str) for p in paths)
                and set(paths) == INPUTS, "INPUT_PIN_SET_INVALID")
        for pin in pins:
            if not isinstance(pin, dict):
                raise ValueError("pin object required")
            require(set(pin) == {"path", "gitBlobSha", "sha256"}, "INPUT_PIN_FIELDS_INVALID")
            path = _file(root, pin.get("path"), INPUTS)
            raw = path.read_bytes()
            preserved[pin["path"]] = hashlib.sha256(raw).hexdigest()
            blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
            require(preserved[pin["path"]] == pin.get("sha256") and blob == pin.get("gitBlobSha"),
                    "REVIEW_INPUT_CHANGED", pin["path"])
        # Checker loads its fixed schema/catalog beside the imported code.
        # An alternate --root must provide the same versions, never use a
        # different fixture's schema/catalog as an unnoticed fallback.
        for name in CORE:
            require(_file(root, name, INPUTS).read_bytes() == (ROOT / name).read_bytes(),
                    "CHECKER_INPUT_VERSION_MISMATCH", name)
        checker = existing.Checker(root)
        pairs = packet.get("pairs")
        require(isinstance(pairs, list), "REVIEW_PAIR_SET_INVALID")
        if not isinstance(pairs, list):
            raise ValueError("pairs required")
        expected = set(existing.UNCAPTURED_TECHNICAL_SOURCE_PINS)
        keys = [(r.get("moduleId"), r.get("historical", {}).get("localId"))
                if isinstance(r, dict) and isinstance(r.get("historical"), dict) else (None, None) for r in pairs]
        require(len(keys) == len(expected) and all(isinstance(a, str) and isinstance(b, str) for a, b in keys)
                and set(keys) == expected, "REVIEW_PAIR_SET_INVALID")
        modules, snapshots = {}, {}
        for row_index, row in enumerate(pairs):
            at = f"/pairs/{row_index}"
            require(isinstance(row, dict) and set(row) == PAIR_KEYS, "REVIEW_PAIR_FIELDS_INVALID", at)
            exact_states(row, PAIR_STATES, at)
            old, sync, capture = row["historical"], row["sync"], row["capture"]
            require(isinstance(old, dict) and set(old) == HISTORY_KEYS, "HISTORICAL_LINK_FIELDS_INVALID", at)
            require(isinstance(sync, dict) and set(sync) == SYNC_KEYS, "SYNC_LINK_FIELDS_INVALID", at)
            require(isinstance(capture, dict) and set(capture) == CAPTURE_KEYS, "CAPTURE_LINK_FIELDS_INVALID", at)
            notes = row.get("scopeNotes")
            require(isinstance(notes, dict) and set(notes) == {"pinpointComparison", "publisherVersion", "permittedScope"}
                    and all(isinstance(x, str) and x.strip() for x in notes.values()), "SCOPE_NOTES_INVALID", at)
            path = _file(root, row["moduleFile"], {f"{p}/module.json" for p in MODULES})
            if path not in modules:
                modules[path] = existing.strict_json(path)
                checker.structure(modules[path], "module", path)
                checker.unique(modules[path]["technicalSources"], "id", path, "/technicalSources")
            module = modules[path]
            require(module["moduleId"] == row["moduleId"], "REVIEW_MODULE_ID_MISMATCH", at)
            require(sync["localId"] == "SYNC-" + old["localId"], "REVIEW_SYNC_PAIR_MISMATCH", at)
            records = module["technicalSources"]
            for label, entry in (("historical", old), ("sync", sync)):
                matches = [(i, r) for i, r in enumerate(records) if r.get("id") == entry["localId"]]
                require(len(matches) == 1, "REVIEW_SOURCE_ROW_MISSING_OR_AMBIGUOUS", at + "/" + label)
                if len(matches) != 1:
                    raise ValueError("source row not unique")
                index, record = matches[0]
                require(entry["jsonPointer"] == f"/technicalSources/{index}", "REVIEW_RECORD_POINTER_MISMATCH", at + "/" + label)
                require(entry["semanticSha256"] == existing.semantic_hash(record), "REVIEW_RECORD_HASH_MISMATCH", at + "/" + label)
                checker.technical_source(record, module, path.parent, path, f"/technicalSources/{index}")
            old_record, sync_record = (existing.pointer(module, x["jsonPointer"]) for x in (old, sync))
            exact_states(old, {"snapshotValidation": "NOT_RUN"}, at + "/historical")
            require(old["checkedOn"] == old_record["checkedOn"] and old["inspectionStatus"] == old_record["inspectionStatus"],
                    "HISTORICAL_INSPECTION_REWRITTEN", at)
            ref = sync_record["sourceReference"]
            snap_name = f"{path.parent.relative_to(root).as_posix()}/source.snapshot.json"
            require(ref.get("snapshotFile") == "source.snapshot.json" and capture["snapshotFile"] == snap_name,
                    "REVIEW_SNAPSHOT_LOCATION_MISMATCH", at)
            snapshot_path = _file(root, capture["snapshotFile"], {f"{p}/source.snapshot.json" for p in MODULES})
            if snapshot_path not in snapshots:
                snapshots[snapshot_path] = existing.strict_json(snapshot_path)
                checker.structure(snapshots[snapshot_path], "snapshot", snapshot_path)
            snapshot = snapshots[snapshot_path]
            eid = ref.get("entityId", ref.get("sourceEntityId"))
            entity = existing.pointer(snapshot, capture["localJsonPointer"])
            require(entity.get("id") == eid == capture["entityId"], "REVIEW_ENTITY_MISMATCH", at)
            require(entity.get("kind") == "TechnicalReference", "REVIEW_ENTITY_ROLE_MISMATCH", at)
            require(capture["entitySha256"] == ref.get("entitySha256") == existing.semantic_hash(entity),
                    "REVIEW_CAPTURE_HASH_MISMATCH", at)
            require(snapshot["entitiesSha256"] == existing.semantic_hash(snapshot["entities"]), "REVIEW_SNAPSHOT_HASH_MISMATCH", at)
            require(capture["bundleJsonPointer"] == ref.get("jsonPointer") == snapshot["source"]["entityPointers"][eid],
                    "REVIEW_BUNDLE_POINTER_MISMATCH", at)
            for key, reference_key, source_key in (("libraryFileId", "libraryFileId", "libraryFileId"),
                    ("libraryVersionId", "versionId", "versionId"), ("libraryModifiedAt", "modifiedAt", "modifiedAt")):
                require(capture[key] == ref.get(reference_key) == snapshot["source"].get(source_key),
                        "REVIEW_CAPTURE_VERSION_MISMATCH", at + "/" + key)
            require(old_record["url"] == sync_record["url"] == entity["url"] == entity["originalReference"]["url"],
                    "REVIEW_URL_MISMATCH", at)
            require(entity["sourceCode"] == old["localId"], "REVIEW_SOURCE_CODE_MISMATCH", at)
            require(entity.get("inspectionInThisCompilation") == "SOURCE_AUTHORING_RECORD_READ_NOT_FRESH_WEB_VERIFICATION",
                    "REVIEW_CAPTURE_SCOPE_CHANGED", at)
            checked.append({"moduleId": module["moduleId"], "historicalLocalId": old["localId"],
                            "syncLocalId": sync["localId"], "historicalSnapshotValidation": "NOT_RUN",
                            "primaryBodyIdentity": "UNPROVEN", "publicationDecision": "HOLD"})
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError) as exc:
        errors.append({"code": "REVIEW_INPUT_INVALID", "errorType": type(exc).__name__})
    if checker:
        errors.extend(checker.errors)
    require(len(checked) == len(existing.UNCAPTURED_TECHNICAL_SOURCE_PINS), "REVIEW_PAIR_COVERAGE_INCOMPLETE")
    for name, digest in preserved.items():
        try:
            require(hashlib.sha256(_file(root, name, INPUTS).read_bytes()).hexdigest() == digest,
                    "REVIEW_INPUT_CHANGED_DURING_READ", name)
        except (OSError, ValueError):
            require(False, "REVIEW_INPUT_CHANGED_DURING_READ", name)
    if review_sha256 is not None:
        try:
            require(hashlib.sha256(_file(root, review_path).read_bytes()).hexdigest() == review_sha256,
                    "REVIEW_PACKET_CHANGED_DURING_READ")
        except (OSError, ValueError):
            require(False, "REVIEW_PACKET_CHANGED_DURING_READ")
    if prior_sha256 is not None:
        try:
            require(hashlib.sha256(_file(root, REVIEW).read_bytes()).hexdigest() == prior_sha256,
                    "PRIOR_REVIEW_CHANGED_DURING_READ")
        except (OSError, ValueError):
            require(False, "PRIOR_REVIEW_CHANGED_DURING_READ")
    return {"status": "FAIL" if errors else "PASS", "scope": "EDITORIAL_LINK_CANDIDATE_CONSISTENCY_ONLY",
            "baseCommit": selected_base, "profile": profile, "pairsChecked": len(checked), "inputFilesChecked": len(preserved),
            "reviewSha256": review_sha256,
            "existingTechnicalRecordsChecked": checker.technical_source_count if checker else 0,
            "existingLocalSnapshotReferences": checker.technical_capture_count if checker else 0,
            "historicalCaptureHolds": checker.technical_capture_holds if checker else [],
            "pairs": checked, "errors": errors, "primarySourceFetches": 0, "newSnapshots": 0,
            "fullEditorialValidation": "NOT_RUN", "fullSchemaEngine": "NOT_RUN", "remoteCI": "NOT_RUN",
            "productTests": "NOT_RUN", "notesSemanticValidation": "NOT_ASSESSED",
            "expertApproval": "HOLD", "rightsStatus": "UNKNOWN", "officialMappingApproval": "HOLD",
            "publicationDecision": "HOLD", "publishable": False,
            "limits": "No atomic input snapshot, independent signature, primary-body equivalence, or publisher-version proof."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--profile", choices=tuple(PROFILES), default="pr97", help="Explicit frozen input profile; no automatic fallback")
    parser.add_argument("--review", default=None, help="Relative review JSON path under content/validation/review")
    args = parser.parse_args()
    result = check(args.root, args.review, profile=args.profile)
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
