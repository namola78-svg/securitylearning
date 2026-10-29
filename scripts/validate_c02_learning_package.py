"""Read-only structural validation for the proposed C02 package."""
from __future__ import annotations
import copy
import hashlib
import json
from collections import Counter
from pathlib import Path
import re
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "content/drafts/info-process-engineer/c02"
SOURCE_FILES = {"module.json", "lesson.ko.md", "practice.ko.json", "answers.ko.md", "learning-guide.json", "learning-guide.source.json"}

def source_sha(data: bytes) -> str:
    # Git pins are for LF blobs; tolerate checkout CRLF while preserving every
    # other byte so content drift still fails closed.
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()

def source_hash_audit(base: Path, package):
    base = base.resolve(strict=True)
    fail({item["path"] for item in package["files"]} == SOURCE_FILES and len(package["files"]) == len(SOURCE_FILES), "source file set drift")
    rows = []
    for declared in package["files"]:
        candidate = base / declared["path"]
        path = candidate.resolve(strict=True)
        fail(path.is_relative_to(base) and path.is_file() and not candidate.is_symlink(), "unsafe source file: " + declared["path"])
        actual = source_sha(path.read_bytes())
        rows.append({"path": declared["path"], "expectedSha256": declared["sha256"], "actualSha256": actual, "matches": actual == declared["sha256"]})
    return rows

def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))

def pointer(root, ptr):
    value = root
    for token in ptr.lstrip("/").split("/"):
        if token:
            token = token.replace("~1", "/").replace("~0", "~")
            value = value[int(token)] if isinstance(value, list) else value[token]
    return value

def fail(condition, message):
    if not condition:
        raise AssertionError(message)

def validate(root: Path = ROOT, package=None):
    base = root / "content/drafts/info-process-engineer/c02"
    package = copy.deepcopy(package) if package is not None else load(base / "learning-package.json")
    module = load(base / "module.json")
    practice = load(base / "practice.ko.json")
    guide = load(base / "learning-guide.json")
    guide_source = load(base / "learning-guide.source.json")
    answer_text = (base / "answers.ko.md").read_text(encoding="utf-8")
    lesson_text = (base / "lesson.ko.md").read_text(encoding="utf-8")
    schema = load(base / "package.schema.json")

    # Check the package schema contract with stdlib so this validator remains
    # runnable in the repository's dependency-free read-only job. Full
    # Draft2020-12 engine validation is a separate optional CI check.
    fail(schema.get("$schema") == "https://json-schema.org/draft/2020-12/schema", "schema dialect mismatch")
    pkg_schema = schema["$defs"]["package"]
    required = set(pkg_schema["required"])
    fail(required <= set(package), "package required fields missing")
    fail(set(package) == set(pkg_schema["properties"]), "package fields differ from schema")
    fail(package["format"] == "securitylearning.programme-authoring-package" and package["formatRevision"] == 1, "package format mismatch")
    fail(package["schemaStatus"] == "PROPOSED_EDITORIAL_AUTHORING_NOT_RUNTIME_DTO", "package schema status mismatch")
    fail(package["programme"]["bindingKind"] == "EDITORIAL_AUDIENCE_ONLY" and package["programme"]["officialCriterionVersion"] is None, "programme boundary mismatch")
    for field in ("objectives", "concepts", "scenarioEvidence", "references", "files", "entities", "relations", "assetReviewRecords"):
        fail(isinstance(package[field], list), "array field required: " + field)
    entity_required = set(schema["$defs"]["entity"]["required"])
    for node in package["entities"]:
        fail(entity_required <= set(node), "entity required fields missing")
        fail(node["kind"] in schema["$defs"]["entity"]["properties"]["kind"]["enum"], "entity kind unsupported")
        fail(node["canonicalId"] is None and node["reviewState"] == "PROPOSED" and node["rightsStatus"] == "UNKNOWN" and node["publicationDecision"] == "HOLD" and node["publishable"] is False, "entity authority boundary mismatch")
    relation_required = set(schema["$defs"]["relation"]["required"])
    for edge in package["relations"]:
        fail(relation_required <= set(edge), "relation required fields missing")
        fail(edge["predicate"] in schema["$defs"]["relation"]["properties"]["predicate"]["enum"], "relation predicate unsupported")

    fail(package["programme"]["id"] == "cred:info_process_engineer", "wrong programme ID")
    fail(package["packageId"].startswith("editorial:package:"), "package ID namespace")
    nodes = package["entities"]
    ids = [n["id"] for n in nodes]
    fail(len(ids) == len(set(ids)), "duplicate entity ID")
    by_id = {n["id"]: n for n in nodes}
    raw_triples = [(r["source"], r["predicate"], r["target"]) for r in package["relations"]]
    fail(len(raw_triples) == len(set(raw_triples)), "duplicate relation")
    fail(package["counts"]["entities"] == len(nodes), "declared entity count mismatch")
    fail(package["counts"]["relations"] == len(package["relations"]), "declared relation count mismatch")
    fail(Counter(n["kind"] for n in nodes) == Counter({
        "objective": 4, "concept": 2, "block": 14, "flashcard": 7,
        "question": 11, "explanation": 13, "practice": 2}), "entity-kind counts mismatch")

    # Pins preserve the input files as received from the stated Git source revision.
    for audit in source_hash_audit(base, package):
        fail(audit["matches"], "source SHA-256 mismatch: " + audit["path"])

    # Source IDs and local asset IDs are retained; no ID is silently reissued.
    objectives = {x["sourceEntityId"]: x["text"] for x in module["learningObjectives"]}
    objective_ids = {x["id"]: x["sourceEntityId"] for x in module["learningObjectives"]}
    objective_nodes = {n["id"]: n for n in nodes if n["kind"] == "objective"}
    fail(set(objective_nodes) == set(objectives), "objective IDs were changed")
    for source_id, text in objectives.items():
        fail(objective_nodes[source_id]["labelKo"] == text, "objective wording changed")
    q_nodes = {n["sourceAssetId"]: n for n in nodes if n["kind"] == "question"}
    p_nodes = {n["sourceAssetId"]: n for n in nodes if n["kind"] == "practice"}
    ex_nodes = {n["sourceAssetId"]: n for n in nodes if n["kind"] == "explanation"}
    fail(set(q_nodes) == {q["id"] for q in practice["questions"]}, "question asset IDs changed")
    fail(set(p_nodes) == {x["id"] for x in practice["exercises"]}, "exercise asset IDs changed")
    fail(set(ex_nodes) == {a["id"] for a in module["assetReviewRecords"] if a["id"].endswith("-EXPLANATION") and a["id"].split("-")[0] in {f"Q{i}" for i in range(1,12)} | {"EX1","EX2"}}, "explanation asset IDs changed")
    for q in practice["questions"]:
        fail(q_nodes[q["id"]]["id"] == q["sourceEntityId"], "question editorial ID changed: " + q["id"])
        exp = ex_nodes[q["id"] + "-EXPLANATION"]
        fail(exp["id"] == q["id"] + "-EXPLANATION" and exp.get("sourceEntityId") == q["sourceEntityId"], "explanation local/source ID mapping changed")
        answer_anchor = q["answerRef"].split("#", 1)[1]
        html_anchors = set(re.findall(r'<a id="([^"]+)"', answer_text))
        heading_anchors = {re.sub(r"[^a-z0-9 -]", "", heading.strip().lower()).replace(" ", "-") for heading in re.findall(r"^#{1,6}\\s+(.+?)\\s*$", answer_text, re.M)}
        if answer_anchor not in (html_anchors | heading_anchors):
            # The pinned source has this mismatch: Q11.answerRef names a
            # missing q11 anchor, while its existing answer is inline.
            q11_explanation = next(n for n in nodes if n.get("sourceAssetId") == "Q11-EXPLANATION")
            fail(q["id"] == "Q11" and q["answerRef"] == "answers.ko.md#q11" and
                 q11_explanation["locator"] == {"file": "practice.ko.json", "jsonPointer": "/questions/10"} and
                 bool(q["modelAnswer"]) and bool(q["rationale"]) and
                 "answers.ko.md#q11" in package["sourceProvenance"]["q11ExplanationResolution"],
                 "question answer target missing without source-backed inline resolution")
        else:
            fail(q["answerRef"].startswith("answers.ko.md#"), "question answer file mismatch")
        fail(q["conceptCandidateRef"] == "C02", "question concept candidate changed")
    for ex in practice["exercises"]:
        fail(p_nodes[ex["id"]]["id"] == ex["sourceEntityId"], "practice editorial ID changed: " + ex["id"])
        anchor = ex["answerRef"].split("#", 1)[1]
        fail(anchor in re.findall(r'<a id="([^"]+)"', answer_text), "practice explanation anchor missing")

    triples = [(r["source"], r["predicate"], r["target"]) for r in package["relations"]]
    fail(len(triples) == len(set(triples)), "duplicate relation")
    allowed = {
        "usesConcept": ({"block", "question", "practice"}, "concept"),
        "targetsObjective": ({"block", "question", "practice"}, "objective"),
        "hasExplanation": ({"question"}, "explanation"),
    }
    for src, pred, tgt in triples:
        fail(src in by_id and tgt in by_id, "dangling relation endpoint")
        fail(pred in allowed, "unsupported relation predicate")
        domains, range_kind = allowed[pred]
        fail(by_id[src]["kind"] in domains and by_id[tgt]["kind"] == range_kind, "relation domain/range or direction mismatch")
        edge = next(r for r in package["relations"] if r["source"] == src and r["predicate"] == pred and r["target"] == tgt)
        fail(edge["state"] == "PROPOSED" and edge["canonicalRelationId"] is None and edge["officialMapping"] is False, "relation authority was promoted")

    # Concept -> objective routes are read-only reverse queries over preserved
    # content -> concept and content -> objective assertions; inverse triples are not stored.
    c02 = next(c for c in package["concepts"] if c["code"] == "C02")
    used_by = {src for src, pred, tgt in triples if pred == "usesConcept" and tgt == c02["id"]}
    reached_objectives = {tgt for src, pred, tgt in triples if pred == "targetsObjective" and src in used_by}
    fail(reached_objectives == set(objectives), "C02 concept does not reach all four existing objectives")
    guide_routes = {x["id"]: x for x in guide["objectiveRoutes"]}
    for lo, objective_id in ((x["id"], x["sourceEntityId"]) for x in module["learningObjectives"]):
        route = guide_routes[lo]
        block_sources = {b["sourceEntityId"] for b in route["supportingBlocks"]}
        fail(bool(block_sources), "objective lacks a source-anchored body route: " + lo)
        for block_id in block_sources:
            fail(block_id in by_id, "objective body route references unknown block")
            fail((block_id, "targetsObjective", objective_id) in triples, "body target relation missing")
        # Only curated objective question IDs in the existing guide count as reviewed navigation.
        for local_q in route["guideQuestionIds"]:
            qid = q_nodes[local_q]["id"]
            fail((qid, "targetsObjective", objective_id) in triples, "guide-selected question path missing")
        for local_ex in route["localPracticeIds"]:
            ex = next(x for x in practice["exercises"] if x["id"] == local_ex)
            practice_objectives = {objective_ids[local_lo] for local_lo in ex["objectiveIds"]}
            fail(objective_id in practice_objectives, "guide practice route not supported by module")

    for q in practice["questions"]:
        qid = q_nodes[q["id"]]["id"]
        existing = {tgt for src, pred, tgt in triples if src == qid and pred == "targetsObjective"}
        expected = {objective_ids[lo] for lo in q["objectiveIds"]}
        fail(existing == expected, "question objective links differ from source: " + q["id"])
        fail(sum(1 for src, pred, _ in triples if src == qid and pred == "hasExplanation") == 1, "question explanation link cardinality")
    for aid in ("EX1-EXPLANATION", "EX2-EXPLANATION"):
        exp = ex_nodes[aid]
        anchor = "ex1" if aid.startswith("EX1") else "ex2"
        fail(exp["locator"] == {"file": "answers.ko.md", "fragment": anchor}, "exercise explanation anchor changed")
    degree = Counter()
    for src, _, tgt in triples:
        degree[src] += 1
        degree[tgt] += 1
    allowed_unlinked = {n["id"] for n in nodes if n["kind"] == "flashcard"}
    allowed_unlinked |= {ex_nodes["EX1-EXPLANATION"]["id"], ex_nodes["EX2-EXPLANATION"]["id"]}
    fail({n["id"] for n in nodes if degree[n["id"]] == 0} <= allowed_unlinked, "unexplained isolated editorial entity")
    fail({n["id"] for n in nodes if n["kind"] == "flashcard" and degree[n["id"]] == 0} == allowed_unlinked & {n["id"] for n in nodes if n["kind"] == "flashcard"}, "flashcard provenance boundary changed")
    # Q6 remains a source-linked scope question, not a curated objective-alignment approval.
    q6 = next(q for q in practice["questions"] if q["id"] == "Q6")
    fail(q6["id"] in guide["scopeBoundaryQuestionIds"], "Q6 boundary status dropped")
    fail(package["sourceProvenance"]["scopeBoundaryQuestionIds"] == guide["scopeBoundaryQuestionIds"], "Q6 provenance boundary changed")
    fail(not guide_routes["LO1"]["guideQuestionIds"].count("Q6") and not guide_routes["LO3"]["guideQuestionIds"].count("Q6"), "Q6 was promoted into curated routes")

    # Rights and provenance remain held at package, entity, and module levels.
    fail(len(package["assetReviewRecords"]) == len(nodes), "rights record count mismatch")
    fail({r["entityId"] for r in package["assetReviewRecords"]} == set(by_id), "rights record entity IDs mismatch")
    for r in package["assetReviewRecords"]:
        fail(r["status"] == "UNKNOWN" and r["verificationDecision"] == "HOLD", "rights state promoted")
        fail(r["rightsholder"] is None and r["licenseOrPermissionBasis"] is None, "rights evidence invented")
        fail(all(v is None for v in r["allowedActions"].values()), "rights action granted")
    source = package["sourceProvenance"]
    fail(source["conceptBinding"] == module["conceptBinding"], "C02 source binding changed")
    fail(source["mappingReferences"] == module["mappingReferences"], "official mapping candidates changed")
    fail(source["officialSourceRecords"] == module["officialSourceRecords"], "official source verification records changed")
    fail(source["authorityBoundary"] == module["authorityBoundary"], "authority boundary changed")
    q11_original = next(x for x in source["sourceAssetLocators"] if x["id"] == "Q11-EXPLANATION")
    fail(q11_original["file"] == "answers.ko.md" and q11_original["fragment"] == "q11", "original Q11 locator was not preserved")
    fail(package["officialMappings"] == [] and package["canonicalWrites"] == 0 and package["learnerEvidenceWrites"] == 0, "approval or evidence write added")
    fail(package["rightsStatus"] == "UNKNOWN" and package["publicationDecision"] == "HOLD" and package["publishable"] is False, "publication boundary changed")
    fail(len(guide_source["records"]) == 92 and lesson_text.startswith("# 소프트웨어 요구사항 검토"), "pinned source context malformed")
    return {"status": "PASS", "schema": "Draft 2020-12", "programmeId": package["programme"]["id"],
        "entities": len(nodes), "relations": len(triples), "objectiveRoutes": len(objectives),
        "questions": len(practice["questions"]), "questionExplanations": 11, "practiceExercises": len(practice["exercises"]),
        "exerciseExplanationAnchors": len(practice["exercises"]), "rightsRecords": len(package["assetReviewRecords"]),
        "sourceFilesHashChecked": len(package["files"]), "Q6BoundaryPreserved": True,
        "q11MissingAnswerAnchorResolvedFromExistingInlineAnswer": True,
        "officialMappings": 0, "canonicalWrites": 0, "learnerEvidenceWrites": 0,
        "rightsStatus": "UNKNOWN", "publicationDecision": "HOLD", "publishable": False}

if __name__ == "__main__":
    print(json.dumps(validate(), ensure_ascii=False, indent=2))
