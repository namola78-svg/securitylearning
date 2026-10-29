#!/usr/bin/env python3
"""Classify residual tracked content JSON and check typed editorial reference contracts.

Does not interpret historical exports as owned definitions. Unknown ownership
shapes are explicitly reported, never promoted into Canonical Authority.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import repository_editorial_id_audit as base

CATALOG = "content/validation/ontology-catalog.json"
CANDIDATE_INDEX = "content/CANDIDATE_MODULE_INDEX.json"
CONNECTION = re.compile(
    r"^content/drafts/info-process-industrial-engineer/"
    r"(process-basics|scheduling-basics|tables-keys)/concept-connections\.json$"
)
POINTER = re.compile(r"^/selectedValues/(0|[1-9][0-9]*)/value$")
MODULE = re.compile(r"^content/drafts/[^/]+/[^/]+/module\.json$")


def require(value, code):
    if not value:
        raise ValueError(code)


def digest(value):
    return hashlib.sha256(json.dumps(
        value, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")).hexdigest()


def residual_paths(paths):
    paths = {p for p in paths if p.startswith("content/") and p.endswith(".json")}
    omitted = {
        base.INDEX, base.OVERLAY, base.JOIN, base.VALUES,
    }
    return sorted(
        p for p in paths
        if not base._is_package(p) and
        not (p.startswith("content/drafts/") and p.endswith("/module.json"))
        and p not in omitted
    )


def role_of(path):
    if CONNECTION.fullmatch(path):
        return "TYPED_CONTEXT_CONNECTION"
    if path == CATALOG:
        return "TYPED_CANDIDATE_ONTOLOGY_CATALOG"
    if path == CANDIDATE_INDEX:
        return "TYPED_CANDIDATE_MODULE_INDEX"
    if path.endswith(".schema.json") or path.endswith("/package.schema.json"):
        return "JSON_SCHEMA"
    if re.search(r"/source\.snapshot(?:\.v[0-9]+)?\.json$", path):
        return "HISTORICAL_SOURCE_SNAPSHOT_MIRROR"
    if path.startswith("content/validation/evidence/") or path.startswith("content/evidence/"):
        return "VALIDATION_EVIDENCE_OR_RECEIPT"
    if path.startswith("content/integrations/"):
        return "HISTORICAL_INTEGRATION_OR_RECEIPT"
    if path.startswith("content/reviews/"):
        return "EDITORIAL_REVIEW_OR_RECEIPT"
    if path.startswith("content/bridges/") or path.startswith("content/reused/"):
        return "SOURCE_BRIDGE_OR_MIRROR"
    if path.startswith("content/validation/"):
        return "VALIDATION_METADATA"
    if path.startswith("content/drafts/"):
        return "DRAFT_SOURCE_OR_TEST_FIXTURE"
    return "TOP_LEVEL_CONTENT_METADATA"


def check_catalog(doc):
    require(doc.get("format") == "securitylearning.pinned-editorial-ontology-catalog",
            "CATALOG_FORMAT_DRIFT")
    require(doc.get("rightsStatus") == "UNKNOWN"
            and doc.get("publicationDecision") == "HOLD"
            and doc.get("publishable") is False,
            "CATALOG_AUTHORITY_ESCALATION")
    concepts = doc.get("concepts", [])
    sources = doc.get("sources", [])
    mappings = doc.get("mappings", [])
    ids = [x.get("candidateId") for x in concepts]
    origins = [x.get("sourceId") for x in sources]
    mapping_ids = [x.get("mappingCandidateId") for x in mappings]
    require(all(isinstance(x, str) and x for x in ids + origins + mapping_ids),
            "CATALOG_CANDIDATE_ID_MISSING")
    require(len(ids) == len(set(ids)) and len(origins) == len(set(origins))
            and len(mapping_ids) == len(set(mapping_ids)),
            "CATALOG_DUPLICATE_CANDIDATE_ID")
    for concept in concepts:
        require(concept.get("canonicalConceptId") is None and
                concept.get("definitionReviewState") == "PROPOSED",
                "CATALOG_CONCEPT_PROMOTION")
    for mapping in mappings:
        require(mapping.get("candidateConceptRef") in ids
                and mapping.get("sourceId") in origins,
                "CATALOG_DANGLING_CANDIDATE_MAPPING")
        require(mapping.get("canonicalConceptId") is None and
                mapping.get("officialExamItemId") is None and
                mapping.get("mappingStage") == "PROPOSED"
                and mapping.get("publicationDecision") == "HOLD",
                "CATALOG_MAPPING_PROMOTION")
    return {"conceptCandidates": len(ids), "mappingCandidates": len(mapping_ids),
            "officialSourcesReferenced": len(origins), "danglingMappings": 0,
            "canonicalConceptIdsCreated": 0}


def check_candidate_index(root, path, paths, *, expect_count=None):
    doc = base._load(root, path)
    modules = doc.get("modules")
    require(isinstance(modules, list), "CANDIDATE_MODULE_INDEX_INVALID")
    if expect_count is not None:
        require(len(modules) == expect_count, "CANDIDATE_INDEX_COUNT_DRIFT")
    mids = set()
    candidates = set()
    for row in modules:
        mid, cid = row.get("moduleId"), row.get("candidateId")
        require(isinstance(mid, str) and isinstance(cid, str) and mid and cid,
                "CANDIDATE_MODULE_ID_MISSING")
        require(mid not in mids and cid not in candidates,
                "CANDIDATE_MODULE_ID_DUPLICATE")
        mids.add(mid)
        candidates.add(cid)
        rel = row.get("files", {}).get("metadata", {}).get("path")
        require(isinstance(rel, str) and rel.startswith("drafts/"),
                "CANDIDATE_MODULE_METADATA_PATH_INVALID")
        full = "content/" + rel
        require(full in paths and MODULE.fullmatch(full),
                "CANDIDATE_MODULE_FILE_MISSING:" + full)
        module = base._load(root, full)
        require(module.get("moduleId") == mid,
                "CANDIDATE_MODULE_BINDING_MISMATCH:" + full)
        require(row.get("publishable") is False and
                row.get("publicationDecision") == "HOLD",
                "CANDIDATE_MODULE_AUTHORITY_ESCALATION")
    require(doc.get("publishable") is False and
            doc.get("publicationDecision") == "HOLD",
            "CANDIDATE_MODULE_INDEX_AUTHORITY_ESCALATION")
    return {"indexedModules": len(mids), "distinctCandidateIds": len(candidates),
            "danglingModuleBindings": 0}


def check_connection(root, path, paths, *, expected_connections=None):
    require(CONNECTION.fullmatch(path), "UNSUPPORTED_CONNECTION_PROFILE")
    doc = base._load(root, path)
    require(doc.get("format") == "securitylearning.editorial-concept-connections"
            and doc.get("rightsStatus") == "UNKNOWN"
            and doc.get("publicationDecision") == "HOLD"
            and doc.get("publishable") is False
            and doc.get("officialMappings") == [],
            "CONNECTION_AUTHORITY_ESCALATION:" + path)
    directory = str(PurePosixPath(path).parent)
    snapshot_name = doc.get("snapshot")
    require(isinstance(snapshot_name, str)
            and "/" not in snapshot_name and "\\" not in snapshot_name
            and snapshot_name.endswith(".json"),
            "CONNECTION_SNAPSHOT_NAME_INVALID:" + path)
    snapshot_path = directory + "/" + snapshot_name
    require(snapshot_path in paths, "CONNECTION_SNAPSHOT_MISSING:" + path)
    snapshot = base._load(root, snapshot_path)
    selected = snapshot.get("selectedValues")
    require(isinstance(selected, list), "CONNECTION_SNAPSHOT_VALUES_INVALID:" + path)
    package_paths = [p for p in paths if p in
                     (directory + "/learning-package.json",
                      directory + "/learning-supplement.json")]
    require(len(package_paths) == 1, "CONNECTION_LOCAL_PACKAGE_MISSING:" + path)
    package = base._load(root, package_paths[0])
    owner_ids = {entity["id"] for entity in package["entities"]
                 if entity.get("kind") == "concept"}
    edges = doc.get("connections")
    require(isinstance(edges, list), "CONNECTION_RELATIONS_INVALID:" + path)
    if expected_connections is not None:
        require(len(edges) == expected_connections, "CONNECTION_COUNT_DRIFT:" + path)
    seen = set()
    for edge in edges:
        source, target, predicate = (edge.get(k) for k in
                                     ("source", "target", "predicate"))
        require(source in owner_ids, "CONNECTION_UNOWNED_LOCAL_SOURCE:" + path)
        require(isinstance(target, str) and target.startswith("editorial:"),
                "CONNECTION_TARGET_ID_INVALID:" + path)
        require(predicate == "relatedEditorialContext" and
                edge.get("state") == "PROPOSED" and
                edge.get("canonicalRelationId", "UNSET") is None and
                edge.get("officialMapping") is False,
                "CONNECTION_SEMANTIC_PROMOTION:" + path)
        key = (source, predicate, target)
        require(key not in seen, "CONNECTION_DUPLICATE_CONTEXT_EDGE:" + path)
        seen.add(key)
        ptr = edge.get("targetSnapshotPointer", "")
        m = POINTER.fullmatch(ptr)
        require(m is not None, "CONNECTION_SNAPSHOT_POINTER_INVALID:" + path)
        i = int(m.group(1))
        require(i < len(selected), "CONNECTION_SNAPSHOT_POINTER_MISSING:" + path)
        entry = selected[i]
        value = entry.get("value")
        require(isinstance(value, dict), "CONNECTION_TARGET_VALUE_MISSING:" + path)
        sha = digest(value)
        require(entry.get("valueSha256") == sha and
                edge.get("targetValueSha256") == sha,
                "CONNECTION_TARGET_HASH_DRIFT:" + path)
        id_key = (edge.get("targetEntityIdField")
                  or entry.get("entityIdField") or "id")
        require(id_key in ("id", "sourceEntityId")
                and value.get(id_key) == target,
                "CONNECTION_TARGET_ID_UNBOUND:" + path)
        if entry.get("entityId") is not None:
            require(entry["entityId"] == target,
                    "CONNECTION_SELECTED_ENTITY_ID_DRIFT:" + path)
    return {"sourcePackage": package_paths[0], "snapshot": snapshot_path,
            "connections": len(edges), "validatedTargetPins": len(edges),
            "promotedRelations": 0}


def audit(root, paths, *, enforce_baseline=True):
    root = Path(root).resolve()
    paths = set(paths)
    residual = residual_paths(paths)
    if enforce_baseline:
        require(len(residual) == 549, "UNCLASSIFIED_DISCOVERY_DRIFT")
        require(CATALOG in paths and CANDIDATE_INDEX in paths,
                "TYPED_CANDIDATE_SOURCE_MISSING")
    classified = Counter()
    role_samples = defaultdict(list)
    suspected_definition_files = []
    suspected_relation_files = []
    for path in residual:
        role = role_of(path)
        classified[role] += 1
        if len(role_samples[role]) < 5:
            role_samples[role].append(path)
        # Scan every remaining JSON for undisclosed top-level entity/edge
        # collections, without interpreting mirrored IDs as owned definitions.
        obj = base._load(root, path)
        if isinstance(obj, dict):
            if (isinstance(obj.get("entities"), list)
                    and obj["entities"]
                    and role != "HISTORICAL_SOURCE_SNAPSHOT_MIRROR"):
                suspected_definition_files.append(path)
            if isinstance(obj.get("relations"), list) and obj["relations"]:
                suspected_relation_files.append(path)
    profiles = {}
    if CATALOG in paths:
        profiles["candidateCatalog"] = check_catalog(base._load(root, CATALOG))
    if CANDIDATE_INDEX in paths:
        profiles["candidateModules"] = check_candidate_index(
            root, CANDIDATE_INDEX, paths,
            expect_count=17 if enforce_baseline else None,
        )
    connections = sorted(p for p in residual if CONNECTION.fullmatch(p))
    if enforce_baseline:
        require(len(connections) == 3, "CONNECTION_PROFILE_DISCOVERY_DRIFT")
    profiles["contextConnections"] = {
        "files": len(connections),
        "details": [dict({"path": path}, **check_connection(
            root, path, paths, expected_connections=4 if enforce_baseline else None,
        )) for path in connections],
    }
    return {
        "status": "PASS_SCOPED",
        "scope": "RESIDUAL_CONTENT_JSON_DISCOVERY_AND_TYPED_REFERENCE_PROFILES",
        "unclassifiedBaseline": len(residual),
        "classification": dict(sorted(classified.items())),
        "sampleFilesByRole": dict(sorted(role_samples.items())),
        "typedProfiles": profiles,
        "unadjudicatedStructuralCandidates": {
            "topLevelEntities": suspected_definition_files[:100],
            "topLevelRelations": suspected_relation_files[:100],
            "topLevelEntitiesCount": len(suspected_definition_files),
            "topLevelRelationsCount": len(suspected_relation_files),
            "interpretation": "NOT_NEW_OWNED_DEFINITIONS_UNTIL_SOURCE_AUTHORITY_PROVEN",
        },
        "boundaries": {
            "allResidualJsonSemanticsValidated": False,
            "historicalMirrorIdsAreNewDefinitions": False,
            "canonicalAuthority": "HOLD", "rightsStatus": "UNKNOWN",
            "publicationDecision": "HOLD", "publishable": False,
            "canonicalWrites": 0, "learnerEvidenceWrites": 0,
            "remoteCI": "NOT_RUN", "wholeRepositorySemanticAuthority": "NOT_RUN",
        },
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    try:
        root = args.root.resolve()
        result = audit(root, base.tracked_content_paths(root))
    except Exception as exc:
        print(json.dumps({"status": "FAIL", "reason": str(exc),
                          "publishable": False}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
