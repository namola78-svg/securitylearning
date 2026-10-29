#!/usr/bin/env python3
"""Read-only, pinned three-graph and tracked-content Editorial ID audit.

Scopes: PR #141 and #145 immutable checkouts; authoring JSON under content/.
Does not grant Canonical Authority, rights, equivalence or publication approval.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime, timezone
from importlib.metadata import version
import hashlib
import json
from pathlib import Path
import subprocess
import sys

P141 = "a235fecd4ae3bdef25bc8a4300f33ba0663e8db5"
P145 = "5818411334ca541498dbd9f950df77df3c65cad7"
C02_PATH = "content/drafts/info-process-engineer/c02/learning-package.json"
C02_LOCAL = {f"Q{i}-EXPLANATION" for i in range(1, 12)} | {
    "EX1-EXPLANATION", "EX2-EXPLANATION"
}
EIGHT_INDEX = "content/integrations/eight-package-c02-20261029/index.json"


def need(condition, code):
    if not condition:
        raise ValueError(code)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def strict_json(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            need(key not in result, f"DUPLICATE_JSON_KEY:{path}:{key}")
            result[key] = value
        return result
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8")


def commit(root):
    return subprocess.check_output(
        ["git", "-C", str(root), "rev-parse", "HEAD"], text=True
    ).strip()


def pinned(root, expected):
    need(commit(root) == expected, "SOURCE_HEAD_CHANGED:" + str(root))
    dirty = subprocess.check_output(
        ["git", "-C", str(root), "status", "--porcelain", "--untracked-files=no"],
        text=True,
    )
    need(not dirty.strip(), "TRACKED_INPUT_DIRTY:" + str(root))


def tracked_json(root):
    raw = subprocess.check_output(
        ["git", "-C", str(root), "ls-files", "-z", "--", "content"]
    )
    return sorted(name.decode("utf-8") for name in raw.split(b"\0")
                  if name and name.endswith(b".json"))


def valid_local_id(path, entity):
    """Only the original thirteen C02 source-local explanations are allowed."""
    return (path == C02_PATH and entity.get("id") in C02_LOCAL
            and entity.get("kind") == "explanation"
            and entity.get("sourceAssetId") == entity["id"])


def audit_ids(root):
    idx = strict_json(root / EIGHT_INDEX)
    rows = idx["packages"]
    need(idx["independentPackages"] == len(rows) == 8, "EIGHT_PACKAGE_INDEX_DRIFT")
    definitions = {}
    totals = [0, 0]
    programmes = set()
    local_seen = set()
    per_package = []
    unique_paths = set()
    for row in rows:
        rel = row["path"]
        need(rel.startswith("content/drafts/") and rel.endswith("/learning-package.json"),
             "UNSAFE_PACKAGE_REFERENCE")
        need(rel not in unique_paths, "DUPLICATE_PACKAGE_PATH")
        unique_paths.add(rel)
        resolved = (root / rel).resolve(strict=True)
        need(resolved.is_relative_to(root.resolve()) and resolved.is_file(),
             "PACKAGE_PATH_OUTSIDE_REPO")
        package = strict_json(resolved)
        need(package["packageId"] == row["packageId"]
             and package["programme"]["id"] == row["programmeId"],
             "PACKAGE_BINDING_DRIFT:" + rel)
        need(package["canonicalWrites"] == 0
             and package["learnerEvidenceWrites"] == 0
             and package["publicationDecision"] == "HOLD"
             and package["publishable"] is False, "AUTHORITY_PROMOTION:" + rel)
        entities, relations = package["entities"], package["relations"]
        ids = set()
        for i, entity in enumerate(entities):
            uid = entity["id"]
            need(isinstance(uid, str) and uid, "EMPTY_ENTITY_ID")
            if not uid.startswith("editorial:"):
                need(valid_local_id(rel, entity), "UNKNOWN_SOURCE_LOCAL_ID:" + rel + ":" + uid)
                local_seen.add(uid)
            need(uid not in ids and uid not in definitions, "DUPLICATE_PRIMARY_ID:" + uid)
            ids.add(uid)
            need(entity.get("canonicalId") is None
                 and entity.get("reviewState") == "PROPOSED"
                 and entity.get("publishable") is False, "ENTITY_PROMOTION:" + uid)
            definitions[uid] = {"path": rel, "pointer": f"/entities/{i}",
                                "kind": entity["kind"]}
        relations_seen = set()
        for relation in relations:
            key = (relation["source"], relation["predicate"], relation["target"])
            need(key not in relations_seen, "DUPLICATE_RELATION:" + rel)
            relations_seen.add(key)
            need(key[0] in ids and key[2] in ids, "DANGLING_PRIMARY_RELATION:" + rel)
            need(relation["state"] == "PROPOSED"
                 and relation["canonicalRelationId"] is None
                 and relation["officialMapping"] is False,
                 "RELATION_PROMOTION:" + rel)
        totals[0] += len(entities)
        totals[1] += len(relations)
        programmes.add(row["programmeId"])
        per_package.append({"path": rel, "entities": len(entities),
                            "relations": len(relations)})
    need((totals[0], totals[1], len(programmes), len(definitions)) == (303, 911, 7, 303),
         "EIGHT_PACKAGE_COUNTS_DRIFT")
    need(local_seen == C02_LOCAL, "C02_LOCAL_EXPLANATIONS_DRIFT")

    files = tracked_json(root)
    locations = defaultdict(list)
    containers = []
    malformed = []
    checked = 0
    skipped = 0
    for rel in files:
        if any(part in rel for part in (
            "/execution/", "/evidence/", "/fixtures/", "/regressions/", "/test-fixtures/"
        )):
            skipped += 1
            continue
        path = root / rel
        if path.is_symlink() or not path.is_file():
            malformed.append({"path": rel, "error": "NOT_REGULAR_FILE"})
            continue
        try:
            value = strict_json(path)
        except (ValueError, UnicodeError, OSError) as exc:
            malformed.append({"path": rel, "error": str(exc)[:180]})
            continue
        checked += 1
        if not isinstance(value, dict) or not isinstance(value.get("entities"), list):
            continue
        primary = rel in unique_paths
        count = 0
        for i, item in enumerate(value["entities"]):
            if not isinstance(item, dict):
                continue
            uid = item.get("id")
            if not isinstance(uid, str) or not uid.startswith("editorial:"):
                continue
            count += 1
            locations[uid].append({
                "path": rel, "pointer": f"/entities/{i}", "kind": item.get("kind"),
                "classification": "eight-package-primary" if primary else "other-container"
            })
        if count and not primary:
            containers.append({"path": rel, "editorialIds": count,
                               "classification": "UNRESOLVED_ENTITY_CONTAINER"})
    candidates = []
    for uid, occurrences in sorted(locations.items()):
        paths = {o["path"] for o in occurrences}
        if len(paths) > 1:
            candidates.append({
                "id": uid, "occurrences": occurrences,
                "withinEightPackages": uid in definitions,
                "classification": "REUSE_CANDIDATE_NOT_AUTO_COLLISION"
            })
    blocking = [row for row in malformed if row["path"].startswith("content/drafts/")]
    need(not blocking, "MALFORMED_DRAFT_JSON")
    return {
        "status": "PASS_SCOPED",
        "scope": "TRACKED_CONTENT_JSON_ENTITY_ARRAYS_NOT_ALL_REPOSITORY_IDS",
        "trackedJsonFiles": len(files), "inspectedJsonFiles": checked,
        "derivedOrFixtureFilesSkipped": skipped,
        "eightPackageCounts": {"entities": totals[0], "relations": totals[1],
                               "programmes": len(programmes), "uniqueIds": len(definitions)},
        "c02SourceLocalExplanationIds": sorted(local_seen),
        "perPackage": per_package,
        "reuseCandidates": candidates,
        "reuseCandidateCount": len(candidates),
        "unclassifiedContainers": containers,
        "malformedJsonFiles": malformed,
        "limits": [
            "NESTED_JSON_MARKDOWN_TYPESCRIPT_AND_UNKNOWN_ID_SCHEMAS_NOT_COVERED",
            "REUSE_CANDIDATE_IS_NOT_PROVEN_SEMANTIC_COLLISION",
            "CANONICAL_UNIQUENESS_NOT_ESTABLISHED"
        ],
    }


def check_graphs(root141, root145, evidence141, evidence145, output):
    from rdflib import Dataset, Graph, RDF, URIRef
    from rdflib.compare import isomorphic
    from rdflib.namespace import OWL
    from pyshacl import validate
    need(version("rdflib") == "7.1.4" and version("pyshacl") == "0.30.1",
         "RDF_ENGINE_VERSION_DRIFT")
    old = strict_json(evidence141 / "combined-validation.json")
    c02 = strict_json(evidence145 / "result.json")
    need(old["status"] == "PASS_SCOPED"
         and c02["status"] == "PASS_SCOPED"
         and c02["stages"]["shacl"] == "PASS"
         and c02["stages"]["sourceHashes"] == "PASS",
         "PREVIOUS_SOURCE_VALIDATION_NOT_PASS")
    raw141 = (evidence141 / "combined.nq").read_bytes()
    raw145 = (evidence145 / "projection.nq").read_bytes()
    need(digest(raw141) == old["combinedNQuadsSha256"]
         and digest(raw145) == c02["rdfInputSha256"], "PROJECTION_HASH_DRIFT")
    first = Dataset()
    first.parse(data=raw141.decode("utf-8"), format="nquads")
    second = Dataset()
    second.parse(data=raw145.decode("utf-8"), format="nquads")
    editorial = URIRef(old["graphs"]["editorial"])
    declared = URIRef(old["graphs"]["declaredReferences"])
    c02graph = URIRef(c02["counts"]["namedGraph"])
    expected = {editorial, declared, c02graph}
    need(len(expected) == 3, "GRAPH_NAME_COLLISION")
    names = lambda ds: {g.identifier for g in ds.contexts() if len(g)}
    need(names(first) == {editorial, declared}
         and names(second) == {c02graph}
         and len(first.default_context) == len(second.default_context) == 0,
         "SOURCE_GRAPH_SCOPE_DRIFT")
    union = Dataset()
    for source in (first, second):
        for gid in names(source):
            for triple in source.graph(gid):
                union.graph(gid).add(triple)
    need(names(union) == expected and len(union.default_context) == 0,
         "UNEXPECTED_GRAPH_IN_UNION")
    for source, gid in ((first, editorial), (first, declared), (second, c02graph)):
        need(isomorphic(source.graph(gid), union.graph(gid)), "SOURCE_GRAPH_MUTATED")
    serialized = ("\n".join(sorted(line for line in
                  union.serialize(format="nquads").splitlines() if line.strip())) + "\n").encode()
    checked = Dataset()
    checked.parse(data=serialized.decode(), format="nquads")
    need(names(checked) == expected and len(checked.default_context) == 0,
         "NQUADS_GRAPH_ROUNDTRIP_FAIL")
    for gid in expected:
        need(isomorphic(union.graph(gid), checked.graph(gid)),
             "NQUADS_TRIPLES_CHANGED")
    need(not list(checked.quads((None, OWL.sameAs, None, None))),
         "SAMEAS_INJECTION")
    namespace = "urn:securitylearning:editorial-rdf:v1:"
    declared_type = URIRef("urn:securitylearning:declared-reference-rdf:v1:DeclaredReference")
    for predicate in ("usesConcept", "targetsObjective"):
        need(not list(checked.graph(declared).triples(
            (None, URIRef(namespace + predicate), None))),
            "DECLARATION_SEMANTIC_PROMOTION")
    need(not list(checked.graph(editorial).subjects(RDF.type, declared_type))
         and not list(checked.graph(c02graph).subjects(RDF.type, declared_type)),
         "DECLARATION_GRAPH_LEAK")
    entity_type = URIRef(namespace + "Entity")
    editorial_ids = {str(x) for x in checked.graph(editorial).subjects(RDF.type, entity_type)}
    c02_ids = {str(x) for x in checked.graph(c02graph).subjects(RDF.type, entity_type)}
    need(not editorial_ids.intersection(c02_ids), "CROSS_GRAPH_ENTITY_COLLISION")
    need(len(c02_ids) == 53, "C02_ENTITY_COUNT_DRIFT")
    need(len(list(checked.graph(declared).subjects(RDF.type, declared_type))) == 33,
         "DECLARED_REFERENCE_COUNT_DRIFT")

    # Use original #141 source-bound SHACL compiler. It remains in the external
    # pinned checkout rather than being silently merged into #145.
    sys.path.insert(0, str((root141 / "scripts").resolve()))
    import editorial_rdf_declared
    documents = editorial_rdf_declared.load_sources(root141)
    rows, _ = editorial_rdf_declared.expected_metadata(documents)
    shapes = {
        editorial: Graph().parse(root141 / "ontology/editorial-rdf-v1/shapes.ttl",
                                 format="turtle"),
        declared: editorial_rdf_declared.compile_shapes(rows, root141),
        c02graph: Graph().parse(root145 / "ontology/editorial-rdf-c02-v1/shapes.ttl",
                                format="turtle"),
    }
    verified = []
    for gid in (editorial, declared, c02graph):
        conforms, report, _ = validate(
            checked.graph(gid), shacl_graph=shapes[gid],
            inference="none", advanced=False, meta_shacl=True,
            do_owl_imports=False, js=False, allow_warnings=False, allow_infos=False
        )
        violations = list(report.subjects(
            RDF.type, URIRef("http://www.w3.org/ns/shacl#ValidationResult")))
        need(conforms and not violations, "COMBINED_GRAPH_SHACL_VIOLATION:" + str(gid))
        verified.append({"name": str(gid), "triples": len(checked.graph(gid)),
                         "violations": len(violations), "shapesTriples": len(shapes[gid])})
    query = ("SELECT (COUNT(?s) AS ?n) WHERE { GRAPH <" + str(declared) +
             "> { ?s a <" + str(declared_type) + "> } }")
    need(int(next(iter(checked.query(query)))[0].toPython()) == 33,
         "DECLARED_GRAPH_SCOPED_QUERY_DRIFT")
    (output / "combined-three-graphs.nq").write_bytes(serialized)
    return {
        "status": "PASS_SCOPED", "graphs": verified,
        "defaultGraphTriples": len(checked.default_context),
        "declaredReferences": 33, "c02Entities": 53,
        "sourceInputSha256": {"pr141": digest(raw141), "c02": digest(raw145)},
        "combinedNQuadsSha256": digest(serialized),
        "limits": [
            "THREE_GRAPH_LOCAL_SHACL_ONLY_NOT_UNION_INFERENCE",
            "WHOLE_REPOSITORY_SEMANTIC_EQUIVALENCE_NOT_PROVEN",
            "RIGHTS_UNKNOWN_AND_PUBLICATION_HOLD"
        ]
    }


def main():
    parser = argparse.ArgumentParser()
    for key in ("pr141-root", "pr145-root", "pr141-evidence", "c02-evidence", "out"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    root141 = args.pr141_root.resolve(strict=True)
    root145 = args.pr145_root.resolve(strict=True)
    out = args.out.resolve()
    need(not out.exists() and not out.is_relative_to(root141)
         and not out.is_relative_to(root145), "OUTPUT_MUST_BE_NEW_OUTSIDE_REPOS")
    out.mkdir(parents=True)
    record = {"status": "HOLD", "stages": {
        "sourcePreflight": "NOT_RUN", "idAudit": "NOT_RUN",
        "threeGraphSHACL": "NOT_RUN"}, "sourceHeads": {"pr141": P141, "pr145": P145},
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "canonicalApproval": "HOLD", "rightsStatus": "UNKNOWN",
        "publicationDecision": "HOLD", "publishable": False}
    try:
        pinned(root141, P141)
        pinned(root145, P145)
        record["stages"]["sourcePreflight"] = "PASS"
        ids = audit_ids(root145)
        write_json(out / "editorial-id-candidates.json", ids)
        record["stages"]["idAudit"] = "PASS_SCOPED"
        combined = check_graphs(
            root141, root145, args.pr141_evidence, args.c02_evidence, out)
        write_json(out / "three-graph-validation.json", combined)
        record["stages"]["threeGraphSHACL"] = "PASS_SCOPED"
        record["status"] = "PASS_SCOPED_NOT_CANONICAL"
        record["counts"] = {
            "eightPackages": ids["eightPackageCounts"],
            "reuseCandidates": ids["reuseCandidateCount"],
            "namedGraphs": len(combined["graphs"])
        }
    except Exception as exc:
        record["error"] = type(exc).__name__ + ": " + str(exc)
    record["completedAt"] = datetime.now(timezone.utc).isoformat()
    write_json(out / "summary.json", record)
    print(json.dumps({
        "status": record["status"], "stages": record["stages"],
        "error": record.get("error")
    }, ensure_ascii=False))
    return 0 if record["status"] == "PASS_SCOPED_NOT_CANONICAL" else 1


if __name__ == "__main__":
    raise SystemExit(main())
