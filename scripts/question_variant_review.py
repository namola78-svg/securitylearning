#!/usr/bin/env python3
"""Read-only editorial drift check. No grading, approval, refresh, or network."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
PACKAGE = REPOSITORY / "content/reviews/question-variants-20261025"
BRIDGE = "content/bridges/handbook-v47/"

def sha(data):
    return hashlib.sha256(data).hexdigest()

def value_sha(value):
    return sha(json.dumps(value, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":")).encode())

def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()

def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def normalize(text):
    return " ".join(text.split())

def reject_duplicates(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON key: " + key)
        obj[key] = value
    return obj

def parse_handbook(path):
    raw = Path(path).read_bytes()
    matches = re.findall(
        r'<script\b[^>]*\bid=["\x27]editorial-learning-bundle["\x27][^>]*>([\s\S]*?)</script>',
        raw.decode("utf-8"))
    if len(matches) != 1:
        raise ValueError("expected one editorial-learning-bundle JSON script")
    data = json.loads(matches[0], object_pairs_hook=reject_duplicates)
    entities = {}
    for index, entity in enumerate(data["entities"]):
        if entity["id"] in entities:
            raise ValueError("duplicate handbook entity ID: " + entity["id"])
        entities[entity["id"]] = {
            "pointer": "/entities/" + str(index), "value": entity,
            "valueSha256": value_sha(entity)}
    return sha(raw), entities

def read_current_questions(repo):
    paths = sorted((repo / "content/drafts/info-process-engineer").glob("*/practice.ko.json"))
    current = {}
    for path in paths:
        data = load(path)
        seen_local = set()
        for index, question in enumerate(data["questions"]):
            local_id = question["id"]
            source_id = question["sourceEntityId"]
            if local_id in seen_local or source_id in current:
                raise ValueError("duplicate question ID: " + local_id + "/" + source_id)
            seen_local.add(local_id)
            for key in ["prompt", "modelAnswer", "rationale"]:
                if not isinstance(question[key], str):
                    raise ValueError("non-string question field: " + key)
            current[source_id] = {
                "path": path.relative_to(repo).as_posix(),
                "pointer": "/questions/" + str(index), "question": question}
    return current

def compare(repo, package=PACKAGE, handbook_html=None):
    repo, package = Path(repo), Path(package)
    provenance = load(package / "provenance.json")
    baseline = load(package / "baseline.json")
    analysis = load(package / "analysis.json")
    evidence = load(package / "evidence.json")
    review_sheet = load(package / "review-sheet.json")
    issues, changes, assessment_changes = [], [], []
    def issue(kind, **fields):
        issues.append({"kind": kind, **fields})
    boundary = analysis["boundary"]
    required_boundary = {
        "reviewer": None, "decision": None, "semanticEquivalenceApproved": False,
        "officialMappings": [], "rightsStatus": "UNKNOWN", "publicationDecision": "HOLD",
        "publishable": False, "applied": False}
    if boundary != required_boundary:
        issue("UNAUTHORIZED_APPROVAL_STATE")
    if review_sheet.get("boundary") != required_boundary:
        issue("UNVERIFIED_REVIEW_SHEET_CHANGE")
    if {r.get("reviewId") for r in review_sheet["rows"]} != {r["reviewId"] for r in evidence}:
        issue("REVIEW_SHEET_ID_SET_CHANGED")
    if len(review_sheet["rows"]) != 12:
        issue("REVIEW_SHEET_COUNT_CHANGED")
    for row in review_sheet["rows"]:
        if (any(row.get(key) is not None for key in ["reviewer", "decision", "reason", "reviewedAt"])
                or row.get("state") != "REVIEW_REQUIRED"
                or row.get("semanticEquivalenceApproved") is not False
                or row.get("applied") is not False):
            issue("UNVERIFIED_REVIEW_SHEET_CHANGE", reviewId=row.get("reviewId"))
    for pin in baseline["reviewPins"]:
        path = package / pin["path"]
        if not path.is_file() or sha(path.read_bytes()) != pin["sha256"]:
            issue("REVIEW_INPUT_CHANGED", path=pin["path"])
    if len(evidence) != 12 or len({x["sourceEntityId"] for x in evidence}) != 12:
        issue("INVALID_REVIEW_SET")
    if {x["reviewId"] for x in analysis["rows"]} != {x["reviewId"] for x in evidence}:
        issue("REVIEW_ID_SET_CHANGED")
    for row in analysis["rows"]:
        if row.get("expertRequired") is not True:
            issue("EXPERT_REVIEW_BOUNDARY_CHANGED", reviewId=row["reviewId"])
    for pin in provenance["repositoryPins"]:
        path = repo / pin["path"]
        if not path.is_file():
            issue("INPUT_MISSING", path=pin["path"])
            continue
        raw = path.read_bytes()
        if sha(raw) != pin["sha256"] or git_blob(raw) != pin["gitBlobSha"]:
            issue("INPUT_CHANGED", path=pin["path"])
    extract = load(package / "sources/handbook-v47-extract.json")
    handbook = {}
    for record in extract["records"]:
        entity = record["value"]
        if entity["id"] in handbook or value_sha(entity) != record["valueSha256"]:
            raise ValueError("invalid captured handbook entity")
        handbook[entity["id"]] = record
    if handbook_html is not None:
        raw_sha, handbook = parse_handbook(handbook_html)
        if raw_sha != provenance["rawHtmlSha256Verified"]:
            issue("HANDBOOK_BYTES_CHANGED", actualSha256=raw_sha)
        for record in extract["records"]:
            id = record["value"]["id"]
            if id not in handbook:
                issue("HANDBOOK_ENTITY_MISSING", sourceEntityId=id)
            elif value_sha(handbook[id]["value"]) != record["valueSha256"]:
                issue("HANDBOOK_ENTITY_CHANGED", sourceEntityId=id)
    else:
        # Changed source-values must be read, not silently replaced by the old capture.
        sv = load(repo / (BRIDGE + "source-values.json"))
        seen = set()
        for record in sv["records"]:
            entity = record["value"]
            id = entity.get("id")
            if id:
                if id in seen:
                    raise ValueError("duplicate selected entity ID: " + id)
                seen.add(id)
                if value_sha(entity) != record["valueSha256"]:
                    issue("SELECTED_VALUE_DIGEST_INVALID", sourceEntityId=id)
                handbook[id] = record
    current = read_current_questions(repo)
    expected = {entry["sourceEntityId"]: entry for entry in baseline["questions"]}
    for id in sorted(set(current) - set(expected)):
        issue("QUESTION_ADDED", sourceEntityId=id, path=current[id]["path"])
    for id in sorted(set(expected) - set(current)):
        issue("QUESTION_MISSING", sourceEntityId=id, path=expected[id]["path"])
    counts = dict(questions=0, allFieldsMatch=0, variants=0,
                  promptMatches=0, answerMatches=0, explanationMatches=0)
    variants = []
    for id, old in expected.items():
        if id not in current:
            continue
        new = current[id]
        q = new["question"]
        if new["path"] != old["path"] or q["id"] != old["questionId"]:
            issue("QUESTION_IDENTITY_LOCATION_CHANGED", sourceEntityId=id)
        if id not in handbook:
            issue("HANDBOOK_QUESTION_MISSING", sourceEntityId=id)
            continue
        original = handbook[id]["value"]
        counts["questions"] += 1
        matches = {}
        for field, key in [("prompt", "prompt"), ("answer", "modelAnswer"),
                           ("explanation", "rationale")]:
            if not isinstance(original.get(field), str):
                raise ValueError("invalid handbook text: " + field)
            repository_text, handbook_text = q[key], original[field]
            for side, now, before in [
                ("repository", repository_text, old["repositoryText"][field]),
                ("handbook", handbook_text, old["handbookText"][field])]:
                if now != before:
                    changes.append({
                        "sourceEntityId": id, "questionId": q["id"], "path": new["path"],
                        "side": side, "field": field, "before": before, "after": now,
                        "whitespaceOnly": normalize(now) == normalize(before)})
            matches[field] = normalize(repository_text) == normalize(handbook_text)
            counts[field + "Matches"] += int(matches[field])
        if all(matches.values()):
            counts["allFieldsMatch"] += 1
        else:
            counts["variants"] += 1
            variants.append(id)
        # Answer criteria and links can drift even when all three text fields match.
        if value_sha(q) != old["repositoryQuestionSha256"]:
            issue("QUESTION_RECORD_CHANGED", sourceEntityId=id)
        for key, before in old["assessment"].items():
            if q.get(key) != before:
                assessment_changes.append({
                    "sourceEntityId": id, "questionId": q["id"], "path": new["path"],
                    "field": key, "before": before, "after": q.get(key)})
        if value_sha(original) != old["handbookQuestionSha256"]:
            issue("HANDBOOK_QUESTION_RECORD_CHANGED", sourceEntityId=id)
    if counts != baseline["counts"]:
        issue("RECONCILIATION_COUNTS_CHANGED", before=baseline["counts"], after=counts)
    if sorted(variants) != sorted(baseline["variantSourceIds"]):
        issue("VARIANT_ID_SET_CHANGED")
    if changes:
        issue("QUESTION_TEXT_CHANGED", changedFields=len(changes))
    return {
        "status": "PASS_INPUTS_UNCHANGED_NOT_SEMANTIC_APPROVAL" if not issues else "REVIEW_REQUIRED",
        "counts": counts, "issues": issues, "textChanges": changes,
        "assessmentChanges": assessment_changes,
        "handbookMode": "raw_html" if handbook_html else "selected_captured_values",
        "semanticEquivalenceApproved": False, "reviewer": None, "decision": None,
        "rightsStatus": "UNKNOWN", "publicationDecision": "HOLD", "publishable": False,
        "inputWrites": 0, "canonicalWrites": 0, "learnerEvidenceWrites": 0}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository-root", type=Path, default=REPOSITORY)
    parser.add_argument("--handbook-html", type=Path,
                        help="optional current handbook; compare without refreshing baseline")
    args = parser.parse_args()
    try:
        result = compare(args.repository_root, handbook_html=args.handbook_html)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        result = {"status": "INVALID_INPUT", "error": str(exc),
                  "semanticEquivalenceApproved": False, "inputWrites": 0}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"].startswith("PASS_") else (3 if result["status"] == "INVALID_INPUT" else 2)

if __name__ == "__main__":
    sys.exit(main())
