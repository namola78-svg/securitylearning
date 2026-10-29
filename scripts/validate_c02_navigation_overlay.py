#!/usr/bin/env python3
"""Read-only validation for the pinned C02 navigation overlay.
Run in a checkout that includes PR #137 and PR #143 content; this script never
copies content, creates canonical records, or writes to the source tree.
"""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREFIX = Path("content/integrations/c02-navigation-overlay-20261029")
def load(root, relative):
    path = root / relative
    return json.loads(path.read_text(encoding="utf-8"))
def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def git_blob_sha1(path):
    data = path.read_bytes()
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()
def check(root):
    overlay = load(root, PREFIX / "index.json")
    # Keep all source reads inside the supplied checkout; an overlay must not
    # redirect validation to an unrelated file elsewhere on disk.
    def source_path(key):
        relative = Path(overlay[key])
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError(f"UNSAFE_SOURCE_PATH:{key}")
        return root / relative
    base_path = source_path("baseIndexPath")
    c02_path = source_path("c02PackagePath")
    old = load(root, overlay["baseIndexPath"])
    source = load(root, overlay["c02PackagePath"])
    issues = []
    def expect(value, label):
        if not value:
            issues.append(label)
    expect(len(old["preservedNavigation"]["packages"]) == 7, "PRESERVED_PACKAGE_COUNT")
    expect(len(old["preservedNavigation"]["packageObjectivePaths"]) == 26, "PRESERVED_OBJECTIVE_PATHS")
    expect(source["packageId"] == overlay["c02PackageId"], "PACKAGE_ID")
    expect(source["programme"]["id"] == overlay["programmeId"], "PROGRAMME_ID")
    expect(overlay["c02SourceRef"] == overlay["sourceHeads"]["pr143"], "SOURCE_REF_DRIFT")
    expect(git_blob_sha1(c02_path) == overlay["sourceBlobShas"]["c02Package"], "C02_SOURCE_BLOB_DRIFT")
    expect(git_blob_sha1(base_path) == overlay["sourceBlobShas"]["priorIndex"], "BASE_INDEX_BLOB_DRIFT")
    expect(len(source["entities"]) == 53 and len(source["relations"]) == 95, "C02_COUNTS")
    nodes = {e["id"]: e for e in source["entities"]}
    expect(len(nodes) == len(source["entities"]), "DUPLICATE_C02_ID")
    relation_keys = set()
    domains = {"usesConcept": {"block","question","flashcard","practice"},
               "targetsObjective": {"block","question","flashcard","practice"},
               "hasExplanation": {"question"}}
    ranges = {"usesConcept":"concept","targetsObjective":"objective","hasExplanation":"explanation"}
    for relation in source["relations"]:
        s,p,t = relation["source"],relation["predicate"],relation["target"]
        key = (s,p,t)
        expect(key not in relation_keys, "DUPLICATE_RELATION")
        relation_keys.add(key)
        expect(s in nodes and t in nodes, "DANGLING")
        if p in domains and s in nodes and t in nodes:
            expect(nodes[s]["kind"] in domains[p] and nodes[t]["kind"] == ranges[p], "WRONG_DIRECTION")
        else:
            expect(False, "UNSUPPORTED_RELATION")
        expect(relation["state"] == "PROPOSED" and relation["canonicalRelationId"] is None
               and relation["officialMapping"] is False, "RELATION_ESCALATION")
    expect(source["officialMappings"] == [] and source["canonicalWrites"] == 0
           and source["learnerEvidenceWrites"] == 0 and source["publishable"] is False, "PUBLICATION_ESCALATION")
    def incoming(predicate, target):
        return sorted({s for s,p,t in relation_keys if p == predicate and t == target})
    def outgoing(predicate, subject):
        return sorted({t for s,p,t in relation_keys if p == predicate and s == subject})
    for cp in overlay["c02ConceptPaths"]:
        expect(cp["conceptId"] in nodes, "MISSING_CONCEPT")
        actual = incoming("usesConcept", cp["conceptId"])
        expect(actual == sorted(row["entityId"] for row in cp["linkedEvidence"]), "CONCEPT_REVERSE_QUERY_DRIFT")
        for row in cp["linkedEvidence"]:
            expect(sorted(row["objectiveIds"]) == outgoing("targetsObjective",row["entityId"]), "OBJECTIVE_LOOKUP_DRIFT")
            expect(sorted(row["explanationIds"]) == outgoing("hasExplanation",row["entityId"]), "EXPLANATION_LOOKUP_DRIFT")
            expect(row["locator"] == nodes[row["entityId"]]["locator"], "LOCATOR_DRIFT")
    expect(len(overlay["c02ObjectivePaths"]) == 4, "C02_OBJECTIVE_PATH_COUNT")
    for path in overlay["c02ObjectivePaths"]:
        actual = incoming("targetsObjective",path["objectiveId"])
        for field,kind in (("block","block"),("question","question"),("flashcard","flashcard"),("practice","practice")):
            expect(path[field] == sorted(i for i in actual if nodes[i]["kind"] == kind), "PATH_DRIFT_"+field)
        explanations = sorted({e for q in path["question"] for e in outgoing("hasExplanation",q)})
        expect(path["explanationViaQuestion"] == explanations, "EXPLANATION_PATH_DRIFT")
    old_path_ids = set()
    for path in old["preservedNavigation"]["packageObjectivePaths"]:
        old_path_ids.add(path["objectiveId"])
        for key in ("block", "question", "flashcard", "practice", "explanationViaQuestion"):
            old_path_ids.update(path.get(key, []))
    expect(not set(nodes).intersection(old_path_ids), "PRESERVED_PATH_ENTITY_COLLISION")
    expect(not set(nodes).intersection({x["packageId"] for x in old["preservedNavigation"]["packages"]}), "PACKAGE_ID_COLLISION")
    expect(overlay["originalIndexMutation"] is False and overlay["canonicalWrites"] == 0
           and overlay["publishable"] is False, "OVERLAY_ESCALATION")
    return {"status":"PASS_SCOPED" if not issues else "FAIL", "issues":sorted(set(issues)),
            "sourceSha256":sha256(c02_path),
            "indexSha256":sha256(base_path),
            "limitations":["Whole-repository ID audit not implied by objective-only collision check",
                           "Combined RDF/SHACL requires separate execution",
                           "Origin source-assets SHA audit requires all source files"]}
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root",type=Path,default=ROOT)
    args=parser.parse_args()
    try:
        result=check(args.root)
    except (OSError,KeyError,ValueError,TypeError) as error:
        result={"status":"NOT_RUN","reason":str(error)}
    print(json.dumps(result,ensure_ascii=False,indent=2))
    raise SystemExit(0 if result["status"]=="PASS_SCOPED" else 1)
