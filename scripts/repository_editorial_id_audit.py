#!/usr/bin/env python3
"""Read-only repository-wide discovery with schema-bound editorial ID integrity.

Unlike an inferred Canonical Authority index, this audits owned definitions only
in tracked learning-package/learning-supplement JSON; module source bindings,
navigation indexes, and JOIN source references remain separately classified.
All other tracked content JSON is discovered but NOT semantically adjudicated.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PACK_NAMES = {"learning-package.json", "learning-supplement.json"}
INDEX = "content/integrations/eight-package-c02-20261029/index.json"
OVERLAY = "content/integrations/c02-navigation-overlay-20261029/index.json"
JOIN = "content/reused/handbook-v47/sql-join/reference-projection.json"
VALUES = "content/reused/handbook-v47/sql-join/source-values.json"
C02 = "content/drafts/info-process-engineer/c02/learning-package.json"
BASELINE_MIN_PACKAGES = 11
BASELINE_MIN_MODULES = 17
EDIT_TOKEN = re.compile(r"editorial:[A-Za-z0-9_.:-]+")


def require(ok, code):
    if not ok:
        raise ValueError(code)


def tracked_content_paths(root):
    result = subprocess.run(
        ["git", "ls-files", "-z", "--", "content"],
        cwd=root, capture_output=True, check=True
    )
    return sorted(p.decode("utf-8") for p in result.stdout.split(b"\0") if p)


def _safe_file(root, relative):
    posix = PurePosixPath(relative)
    require(not posix.is_absolute() and ".." not in posix.parts
            and relative.startswith("content/"), "PATH_OUTSIDE_CONTENT:" + relative)
    target = (root / relative).resolve()
    require(target.is_relative_to(root.resolve()), "PATH_ESCAPE:" + relative)
    require(target.is_file(), "TRACKED_FILE_MISSING:" + relative)
    return target


def _load(root, path):
    def unique_pairs(pairs):
        out = {}
        for key, val in pairs:
            require(key not in out, "DUPLICATE_JSON_KEY:" + path + ":" + key)
            out[key] = val
        return out
    return json.loads(_safe_file(root, path).read_text(encoding="utf-8-sig"),
                      object_pairs_hook=unique_pairs)


def _is_package(path):
    return path.startswith("content/drafts/") and PurePosixPath(path).name in PACK_NAMES


def _held(doc, path):
    require(doc.get("canonicalWrites") == 0 and
            doc.get("learnerEvidenceWrites") == 0 and
            doc.get("officialMappings") == [] and
            doc.get("publishable") is False and
            doc.get("publicationDecision") == "HOLD" and
            doc.get("rightsStatus") == "UNKNOWN",
            "PACKAGE_AUTHORITY_ESCALATION:" + path)


def _owned_packages(root, paths):
    definitions = {}
    owners = {}
    package_ids = {}
    relation_count = 0
    relation_ids = set()
    count_by_kind = Counter()
    for path in sorted(p for p in paths if _is_package(p)):
        package = _load(root, path)
        _held(package, path)
        package_id = package.get("packageId")
        require(isinstance(package_id, str) and package_id.startswith("editorial:package:"),
                "PACKAGE_ID_INVALID:" + path)
        require(package_id not in package_ids, "PACKAGE_ID_COLLISION:" + package_id)
        package_ids[package_id] = path
        entities = package.get("entities")
        relations = package.get("relations")
        require(isinstance(entities, list) and isinstance(relations, list),
                "PACKAGE_STRUCTURE_INVALID:" + path)
        local = set()
        for position, item in enumerate(entities):
            identity = item.get("id")
            require(isinstance(identity, str) and identity,
                    "ENTITY_ID_MISSING:" + path + ":" + str(position))
            require(identity not in local, "DUPLICATE_LOCAL_ENTITY_ID:" + identity)
            require(identity not in definitions,
                    "CROSS_PACKAGE_DEFINITION_COLLISION:" + identity)
            require(item.get("canonicalId", "MISSING") is None and
                    item.get("reviewState") == "PROPOSED" and
                    item.get("rightsStatus") == "UNKNOWN" and
                    item.get("publicationDecision") == "HOLD" and
                    item.get("publishable") is False,
                    "ENTITY_AUTHORITY_ESCALATION:" + identity)
            local.add(identity)
            definitions[identity] = {"path": path, "index": position,
                                     "kind": item.get("kind")}
            owners[identity] = path
            count_by_kind[item.get("kind")] += 1
        signatures = set()
        for relation in relations:
            s, pred, t = (relation.get(k) for k in ("source", "predicate", "target"))
            require(s in local and t in local,
                    "DANGLING_OR_EXTERNAL_INTERNAL_RELATION:" + path)
            sig = (s, pred, t)
            require(sig not in signatures, "DUPLICATE_LOCAL_RELATION:" + path)
            require(relation.get("state") == "PROPOSED" and
                    relation.get("canonicalRelationId", "MISSING") is None and
                    relation.get("officialMapping") is False,
                    "RELATION_AUTHORITY_ESCALATION:" + path)
            signatures.add(sig)
            relation_ids.add(sig)
            relation_count += 1
    return definitions, owners, package_ids, relation_count, count_by_kind


def _modules(root, paths, owners):
    module_ids = {}
    mirror_bindings = 0
    unresolved_external = 0
    local_resolved = 0
    for path in sorted(p for p in paths if p.startswith("content/drafts/")
                       and p.endswith("/module.json")):
        doc = _load(root, path)
        mid = doc.get("moduleId")
        require(isinstance(mid, str) and mid, "MODULE_ID_MISSING:" + path)
        require(mid not in module_ids, "MODULE_ID_COLLISION:" + mid)
        module_ids[mid] = path
        # sourceEntityId is an intentionally reused source reference, never
        # treated as a new globally owned definition. Unintegrated modules may
        # refer to source material outside the eleven package definitions.
        candidate = path.rsplit("/", 1)[0] + "/learning-package.json"
        local_ids = {id for id, source in owners.items() if source == candidate}
        for key in ("learningObjectives", "contentBlocks"):
            for row in doc.get(key, []):
                sid = row.get("sourceEntityId")
                if sid is None:
                    continue
                require(isinstance(sid, str) and sid.startswith("editorial:"),
                        "MODULE_SOURCE_REFERENCE_INVALID:" + path)
                mirror_bindings += 1
                if sid in local_ids:
                    local_resolved += 1
                elif local_ids:
                    raise ValueError("MODULE_LOCAL_SOURCE_UNRESOLVED:" + path + ":" + sid)
                else:
                    unresolved_external += 1
    return module_ids, mirror_bindings, local_resolved, unresolved_external


def _integration(root, paths, definitions, package_ids):
    if INDEX not in paths:
        return {"status": "NOT_CHECKED", "reason": "NO_EIGHT_PACKAGE_INDEX"}
    idx = _load(root, INDEX)
    entries = idx["packages"]
    require(len(entries) == len({p["path"] for p in entries}),
            "INDEX_DUPLICATE_PACKAGE_PATH")
    require(len(entries) == len({p["packageId"] for p in entries}),
            "INDEX_DUPLICATE_PACKAGE_ID")
    for entry in entries:
        path, pid = entry["path"], entry["packageId"]
        require(path in paths and package_ids.get(pid) == path,
                "INDEX_PACKAGE_BINDING_DRIFT:" + path)
        doc = _load(root, path)
        require(doc["programme"]["id"] == entry["programmeId"],
                "INDEX_PROGRAMME_MISMATCH:" + path)
    require(idx.get("publishable") is False and idx.get("publicationDecision") == "HOLD"
            and idx.get("canonicalWrites") == idx.get("learnerEvidenceWrites") == 0,
            "INDEX_AUTHORITY_ESCALATION")
    result = {"status": "PASS_SCOPED", "indexedPackages": len(entries)}
    if OVERLAY in paths:
        overlay = _load(root, OVERLAY)
        c02_id = overlay["c02PackagePath"]
        require(c02_id == idx["c02PackagePath"] == C02, "C02_INDEX_PATH_DRIFT")
        c02_ids = {sid for sid, obj in definitions.items() if obj["path"] == C02}
        require(overlay.get("publishable") is False and
                overlay.get("publicationDecision") == "HOLD" and
                overlay.get("canonicalWrites") == overlay.get("learnerEvidenceWrites") == 0,
                "C02_OVERLAY_AUTHORITY_ESCALATION")
        for path in overlay["c02ObjectivePaths"]:
            require(path["objectiveId"] in c02_ids,
                    "C02_OVERLAY_OBJECTIVE_UNRESOLVED")
            for key in ("block", "question", "flashcard", "practice", "explanationViaQuestion"):
                require(all(sid in c02_ids for sid in path.get(key, [])),
                        "C02_OVERLAY_REFERENCE_UNRESOLVED:" + key)
        for path in overlay["c02ConceptPaths"]:
            require(path["conceptId"] in c02_ids,
                    "C02_OVERLAY_CONCEPT_UNRESOLVED")
            for entry in path["linkedEvidence"]:
                require(entry["entityId"] in c02_ids and
                        all(x in c02_ids for x in entry.get("objectiveIds", [])) and
                        all(x in c02_ids for x in entry.get("explanationIds", [])),
                        "C02_OVERLAY_REVERSE_REFERENCE_UNRESOLVED")
        result["c02Overlay"] = "PASS_SCOPED"
    return result


def _declared_refs(root, paths):
    if JOIN not in paths or VALUES not in paths:
        return {"status": "NOT_CHECKED", "reason": "JOIN_FILES_NOT_IN_INVENTORY"}
    doc = _load(root, JOIN)
    values = _load(root, VALUES)
    preserved = doc["preservedEditorialIds"]
    require(len(preserved) == len(set(preserved)), "JOIN_PRESERVED_ID_DUPLICATE")
    observed = {record["value"]["id"] for record in values["records"]}
    require(len(observed) == len(values["records"]),
            "JOIN_SOURCE_VALUE_ID_DUPLICATE")
    require(observed <= set(preserved), "JOIN_SOURCE_VALUE_UNBOUND")
    refs = doc["projectedReferences"]
    require(len(refs) == 33, "JOIN_DECLARATION_COUNT_DRIFT")
    sigs = set()
    for row in refs:
        require(row["source"] in preserved and row["target"] in preserved,
                "JOIN_REFERENCE_UNBOUND")
        sig = (row["source"], row["predicate"], row["target"], row["sourcePointer"])
        require(sig not in sigs, "JOIN_DECLARATION_DUPLICATE")
        require(row.get("projectionState") == "PROPOSED" and
                row.get("semanticApproval") is False and
                row.get("canonicalRelationId", "MISSING") is None,
                "JOIN_DECLARATION_PROMOTION")
        sigs.add(sig)
    require(doc.get("publishable") is False and doc.get("publicationDecision") == "HOLD" and
            doc.get("canonicalWrites") == doc.get("learnerEvidenceWrites") == 0,
            "JOIN_AUTHORITY_ESCALATION")
    return {"status": "PASS_SCOPED", "preservedIds": len(preserved),
            "sourceValueRecords": len(observed), "declaredReferences": len(refs),
            "canonicalRelationsCreated": 0}


def audit(root, paths, require_baseline=False):
    root = Path(root).resolve()
    paths = set(paths)
    json_paths = sorted(p for p in paths if p.startswith("content/") and p.endswith(".json"))
    definition_paths = {p for p in json_paths if _is_package(p)}
    module_paths = {p for p in json_paths if p.startswith("content/drafts/")
                    and p.endswith("/module.json")}
    if require_baseline:
        require(len(definition_paths) >= BASELINE_MIN_PACKAGES, "PACKAGE_DISCOVERY_SHRANK")
        require(len(module_paths) >= BASELINE_MIN_MODULES, "MODULE_DISCOVERY_SHRANK")
        require(INDEX in json_paths and OVERLAY in json_paths and JOIN in json_paths
                and VALUES in json_paths, "REQUIRED_REUSE_REFERENCE_MISSING")
    definitions, owners, package_ids, rel_count, kinds = _owned_packages(root, paths)
    modules, mirror_count, local_matches, external = _modules(root, paths, owners)
    idx = _integration(root, paths, definitions, package_ids)
    join = _declared_refs(root, paths)
    if require_baseline:
        require(idx["status"] == join["status"] == "PASS_SCOPED",
                "REQUIRED_REFERENCE_CONTRACT_NOT_CHECKED")
    # Discovery, not an authority assertion: other JSON files can contain
    # versioned source snapshots, serialized reports and mirrored IDs.
    tag_files = 0
    for path in json_paths:
        if EDIT_TOKEN.search(_safe_file(root, path).read_text(encoding="utf-8-sig")):
            tag_files += 1
    classified = definition_paths | module_paths | {INDEX, OVERLAY, JOIN, VALUES}
    return {
        "status": "PASS_SCOPED",
        "scope": "TRACKED_CONTENT_JSON_DISCOVERY_AND_TYPED_ID_CONTRACTS",
        "inventory": {"trackedContentJsonFiles": len(json_paths),
                      "editorialTokenBearingJsonFiles": tag_files,
                      "definitionPackages": len(definition_paths),
                      "moduleDrafts": len(module_paths),
                      "unclassifiedJsonFiles": len(set(json_paths) - classified)},
        "owned": {"packageIds": len(package_ids), "entityIds": len(definitions),
                  "internalRelations": rel_count,
                  "duplicateDefinitionIds": 0, "danglingInternalRelations": 0,
                  "entityKinds": dict(sorted(kinds.items()))},
        "modules": {"uniqueModuleIds": len(modules),
                    "preservedSourceReferences": mirror_count,
                    "locallyResolved": local_matches,
                    "externallyScopedNotAdjudicated": external},
        "integration": idx,
        "declaredJOIN": join,
        "boundaries": {"allJsonSemanticallyClassified": False,
                       "otherSourceSnapshotsAdjudicated": False,
                       "canonicalAuthority": "HOLD",
                       "rightsVerification": "HOLD",
                       "publicationDecision": "HOLD",
                       "publishable": False,
                       "canonicalWrites": 0,
                       "learnerEvidenceWrites": 0,
                       "remoteCI": "NOT_RUN",
                       "wholeRepositorySemanticAuthority": "NOT_RUN"},
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    try:
        report = audit(args.root, tracked_content_paths(args.root), require_baseline=True)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        print(json.dumps({"status": "FAIL", "reason": str(exc),
                          "publishable": False, "canonicalWrites": 0},
                         ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
