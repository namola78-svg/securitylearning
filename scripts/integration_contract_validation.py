"""Dependency-free validation for the candidate canonical integration DTO v1."""

from __future__ import annotations

import json
import re
from datetime import date, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "ontology" / "integration-contract-v1.schema.json"
FIXTURE_PATH = ROOT / "ontology" / "fixtures" / "integration-contract-v1.json"

EXPECTED_PROGRAMMES = {
    "cred:isms_p_auditor": "credential",
    "cred:cppg": "credential",
    "cred:info_sec_engineer": "credential",
    "cred:info_sec_industrial_engineer": "credential",
    "prog:sw_weakness_diagnostician": "program",
    "cred:info_process_engineer": "credential",
    "cred:info_process_industrial_engineer": "credential",
}


def load_schema() -> dict[str, Any]:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def load_fixture() -> dict[str, Any]:
    return json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


def _resolve_ref(ref: str, root: dict[str, Any]) -> dict[str, Any]:
    if not ref.startswith("#/"):
        raise ValueError(f"External schema reference is unsupported: {ref}")
    result: Any = root
    for token in ref[2:].split("/"):
        result = result[token.replace("~1", "/").replace("~0", "~")]
    if not isinstance(result, dict):
        raise ValueError(f"Schema reference did not resolve to an object: {ref}")
    return result


def _matches_type(value: Any, expected: str | list[str]) -> bool:
    names = [expected] if isinstance(expected, str) else expected
    checks = {
        "object": lambda v: isinstance(v, dict),
        "array": lambda v: isinstance(v, list),
        "string": lambda v: isinstance(v, str),
        "boolean": lambda v: isinstance(v, bool),
        "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
        "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
        "null": lambda v: v is None,
    }
    return any(checks[name](value) for name in names)


def _valid_format(value: str, fmt: str) -> bool:
    try:
        if fmt == "date":
            date.fromisoformat(value)
            return True
        if fmt == "date-time":
            datetime.fromisoformat(value.replace("Z", "+00:00"))
            return "T" in value
        if fmt == "uri":
            parsed = urlparse(value)
            return bool(parsed.scheme and parsed.netloc)
    except (TypeError, ValueError):
        return False
    return True


def _schema_errors(value: Any, spec: dict[str, Any], root: dict[str, Any], path: str) -> list[str]:
    if "$ref" in spec:
        return _schema_errors(value, _resolve_ref(spec["$ref"], root), root, path)

    errors: list[str] = []
    if "type" in spec and not _matches_type(value, spec["type"]):
        return [f"{path}:type"]
    if "const" in spec and value != spec["const"]:
        errors.append(f"{path}:const")
    if "enum" in spec and value not in spec["enum"]:
        errors.append(f"{path}:enum")

    if isinstance(value, str):
        if "pattern" in spec and re.fullmatch(spec["pattern"], value) is None:
            errors.append(f"{path}:pattern")
        if len(value) < spec.get("minLength", 0):
            errors.append(f"{path}:minLength")
        if "format" in spec and not _valid_format(value, spec["format"]):
            errors.append(f"{path}:format")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in spec and value < spec["minimum"]:
            errors.append(f"{path}:minimum")
        if "maximum" in spec and value > spec["maximum"]:
            errors.append(f"{path}:maximum")
    if isinstance(value, list):
        if len(value) < spec.get("minItems", 0):
            errors.append(f"{path}:minItems")
        if spec.get("uniqueItems") and len({json.dumps(item, sort_keys=True) for item in value}) != len(value):
            errors.append(f"{path}:uniqueItems")
        if "items" in spec:
            for index, item in enumerate(value):
                errors.extend(_schema_errors(item, spec["items"], root, f"{path}[{index}]"))
    if isinstance(value, dict):
        missing = set(spec.get("required", [])) - value.keys()
        errors.extend(f"{path}.{key}:required" for key in sorted(missing))
        properties = spec.get("properties", {})
        for key, child in value.items():
            child_schema = properties.get(key)
            if child_schema is None:
                extra = spec.get("additionalProperties", True)
                if extra is False:
                    errors.append(f"{path}.{key}:additionalProperties")
                elif isinstance(extra, dict):
                    errors.extend(_schema_errors(child, extra, root, f"{path}.{key}"))
            else:
                errors.extend(_schema_errors(child, child_schema, root, f"{path}.{key}"))
    return errors


def schema_errors(value: Any, spec: dict[str, Any]) -> list[str]:
    """Validate a local schema without loading or changing the canonical DTO schema."""
    return _schema_errors(value, spec, spec, "$")


def validate_dto(record: dict[str, Any], definition: str) -> list[str]:
    schema = load_schema()
    spec = schema.get("$defs", {}).get(definition)
    if not isinstance(spec, dict):
        return ["UNKNOWN_DTO_DEFINITION"]
    errors = _schema_errors(record, spec, schema, "$")
    if definition in {"credentialSummary", "credentialDetail"}:
        if record.get("id") not in EXPECTED_PROGRAMMES:
            errors.append("CREDENTIAL_ID_UNKNOWN")
        expected_kind = "program" if record.get("id", "").startswith("prog:") else "credential"
        if record.get("kind") != expected_kind:
            errors.append("$:CREDENTIAL_ID_KIND_MISMATCH")
    return ["SCHEMA_VALIDATION_FAILED" if errors else ""] if errors else []


def validate_fixture(fixture: dict[str, Any] | None = None) -> list[str]:
    fixture = fixture if fixture is not None else load_fixture()
    errors: list[str] = []
    if fixture.get("fixtureStatus") != "SYNTHETIC":
        errors.append("SYNTHETIC_FIXTURE_REQUIRED")
    if fixture.get("schemaVersion") != "1":
        errors.append("UNSUPPORTED_FIXTURE_VERSION")

    records = [
        (fixture.get("credentialSummaries", []), "credentialSummary"),
        ([fixture.get("credentialDetail", {})], "credentialDetail"),
        (fixture.get("examStandardVersions", []), "examStandardVersion"),
        ([fixture.get("conceptSummary", {})], "conceptSummary"),
        ([fixture.get("conceptDetail", {})], "conceptDetail"),
        ([fixture.get("conceptRelation", {})], "conceptRelation"),
        ([fixture.get("learningContent", {})], "learningContent"),
        ([fixture.get("question", {})], "question"),
        ([fixture.get("explanation", {})], "explanation"),
        ([fixture.get("learningEvidence", {})], "learningEvidence"),
        ([fixture.get("conceptMasteryProjection", {})], "conceptMasteryProjection"),
        ([fixture.get("skillStateProjection", {})], "skillStateProjection"),
        ([fixture.get("userCredentialProgress", {})], "userCredentialProgress"),
    ]
    for values, definition in records:
        for record in values:
            errors.extend(validate_dto(record, definition))

    summaries = fixture.get("credentialSummaries", [])
    observed = {item.get("id"): item.get("kind") for item in summaries}
    if len(summaries) != 7 or observed != EXPECTED_PROGRAMMES:
        errors.append("CREDENTIAL_ID_UNKNOWN_OR_CATALOGUE_MISMATCH")
    credential_ids = set(observed)
    standards = fixture.get("examStandardVersions", [])
    standard_ids = {item.get("id") for item in standards}
    for version in standards:
        if version.get("programmeId") not in credential_ids:
            errors.append("UNKNOWN_CREDENTIAL_REFERENCE")
        start = date.fromisoformat(version["validFrom"])
        end = date.fromisoformat(version["validTo"]) if version.get("validTo") else None
        if end is not None and start >= end:
            errors.append("INVALID_STANDARD_VERSION_INTERVAL")
    if find_standard_version_overlaps(standards):
        errors.append("STANDARD_VERSION_OVERLAP")
    concept_ids = set(fixture.get("conceptReferences", []))
    concept_ids.update((fixture.get("conceptSummary") or {}).get("id"), (fixture.get("conceptDetail") or {}).get("id"))
    content = fixture.get("learningContent", {})
    question = fixture.get("question", {})
    explanation = fixture.get("explanation", {})
    for record in (content, question, explanation):
        programme_id = record.get("programmeId")
        if programme_id is not None and programme_id not in credential_ids:
            errors.append("UNKNOWN_CREDENTIAL_REFERENCE")
        version_id = record.get("examStandardVersionId")
        if version_id is not None and version_id not in standard_ids:
            errors.append("UNKNOWN_EXAM_STANDARD_VERSION_REFERENCE")
        if version_id in standard_ids and programme_id != next(item["programmeId"] for item in standards if item["id"] == version_id):
            errors.append("EXAM_STANDARD_CREDENTIAL_MISMATCH")
    for concept_id in question.get("conceptIds", []):
        if concept_id not in concept_ids:
            errors.append("UNKNOWN_CONCEPT_REFERENCE")
    if explanation.get("questionId") != question.get("id") or explanation.get("learningContentId") != question.get("learningContentId"):
        errors.append("EXPLANATION_QUESTION_REFERENCE_MISMATCH")
    relation = fixture.get("conceptRelation", {})
    for concept_id in (relation.get("subjectId"), relation.get("objectId")):
        if concept_id not in concept_ids:
            errors.append("UNKNOWN_CONCEPT_REFERENCE")
    for mapping in question.get("examItemMappings", []):
        if mapping.get("conceptId") not in concept_ids:
            errors.append("UNKNOWN_CONCEPT_REFERENCE")
        if mapping.get("programmeVersionId") not in standard_ids:
            errors.append("UNKNOWN_EXAM_STANDARD_VERSION_REFERENCE")
    evidence = fixture.get("learningEvidence", {})
    if evidence.get("conceptId") not in concept_ids:
        errors.append("UNKNOWN_CONCEPT_REFERENCE")
    if evidence.get("programmeId") not in credential_ids:
        errors.append("UNKNOWN_CREDENTIAL_REFERENCE")
    if evidence.get("programmeVersionId") not in standard_ids:
        errors.append("UNKNOWN_EXAM_STANDARD_VERSION_REFERENCE")
    for key in ("conceptMasteryProjection", "userCredentialProgress"):
        record = fixture.get(key, {})
        for concept_id in record.get("completedConceptIds", [record.get("conceptId")]):
            if concept_id is not None and concept_id not in concept_ids:
                errors.append("UNKNOWN_CONCEPT_REFERENCE")
        if record.get("programmeId") not in credential_ids:
            errors.append("UNKNOWN_CREDENTIAL_REFERENCE")
        version_id = record.get("programmeVersionId")
        if version_id not in standard_ids:
            errors.append("UNKNOWN_EXAM_STANDARD_VERSION_REFERENCE")
        elif next(item["programmeId"] for item in standards if item["id"] == version_id) != record.get("programmeId"):
            errors.append("EXAM_STANDARD_CREDENTIAL_MISMATCH")
    errors.extend(validate_relation_orientation(relation))
    progress = fixture.get("userCredentialProgress", {})
    errors.extend(validate_progress_record(progress))
    return sorted(set(errors))


def validate_relation_orientation(relation: dict[str, Any]) -> list[str]:
    if relation.get("direction") == "OUTGOING":
        valid = relation.get("subjectId") == relation.get("anchorConceptId") and relation.get("objectId") == relation.get("relatedConceptId")
    elif relation.get("direction") == "INCOMING":
        valid = relation.get("subjectId") == relation.get("relatedConceptId") and relation.get("objectId") == relation.get("anchorConceptId")
    else:
        return ["INVALID_RELATION_DIRECTION"]
    return [] if valid else ["RELATION_DIRECTION_REVIEW_REQUIRED"]


def find_standard_version_overlaps(versions: list[dict[str, Any]]) -> list[tuple[str, str]]:
    """Detect overlapping half-open periods within a credential/programme."""
    overlaps: list[tuple[str, str]] = []
    by_credential: dict[str, list[dict[str, Any]]] = {}
    for version in versions:
        by_credential.setdefault(version.get("programmeId", ""), []).append(version)
    for group in by_credential.values():
        ordered = sorted(group, key=lambda item: item["validFrom"])
        for index, left in enumerate(ordered):
            left_end = left.get("validTo")
            for right in ordered[index + 1 :]:
                if left_end is None or right["validFrom"] < left_end:
                    overlaps.append((left["id"], right["id"]))
    return overlaps


def validate_progress_record(progress: dict[str, Any]) -> list[str]:
    expected_key = "|".join((progress.get("learnerId", ""), progress.get("programmeId", ""), progress.get("programmeVersionId", "")))
    errors = []
    if progress.get("scopeKey") != expected_key:
        errors.append("PROGRESS_SCOPE_KEY_MISMATCH")
    if progress.get("completedCount") != len(progress.get("completedConceptIds", [])):
        errors.append("PROGRESS_COUNT_MISMATCH")
    if progress.get("completedCount", 0) > progress.get("totalConceptCount", 0):
        errors.append("PROGRESS_COUNT_OUT_OF_RANGE")
    return errors


def validate_progress_scope(rows: list[dict[str, Any]], learner_id: str, programme_id: str, version_id: str) -> list[str]:
    if any(
        row.get("learnerId") != learner_id
        or row.get("programmeId") != programme_id
        or row.get("programmeVersionId") != version_id
        for row in rows
    ):
        return ["CREDENTIAL_SCOPE_MISMATCH"]
    return []


def public_relation_errors(record: dict[str, Any], source_is_current: bool) -> list[str]:
    if record.get("dataLane") != "OPERATIONAL":
        return ["SYNTHETIC_PUBLICATION_BLOCKED"]
    if any(source.get("sourceKind") == "SYNTHETIC" for source in record.get("sourceRefs", [])):
        return ["SYNTHETIC_PUBLICATION_BLOCKED"]
    return relation_review_gate_errors(record, source_is_current)


def relation_review_gate_errors(record: dict[str, Any], source_is_current: bool) -> list[str]:
    errors = validate_relation_orientation(record)
    if record.get("reviewState") != "PUBLISHABLE" or not source_is_current:
        errors.append("PUBLIC_RELATION_GATE_BLOCKED")
    return sorted(set(errors))


def rights_gate_errors(record: dict[str, Any], rights_are_current: bool) -> list[str]:
    if (
        record.get("publicationStatus") != "PUBLISHABLE"
        or record.get("rightsStatus") != "AUTHORIZED"
        or record.get("reviewState") != "PUBLISHABLE"
        or not rights_are_current
    ):
        return ["PUBLIC_CONTENT_GATE_BLOCKED"]
    return []


def question_mapping_errors(record: dict[str, Any], mapping_sources_current: bool) -> list[str]:
    if record.get("dtoType") != "Question" or record.get("examItemId") is None:
        return []
    mappings = [item for item in record.get("examItemMappings", []) if item.get("examItemId") == record["examItemId"]]
    if not mappings or not mapping_sources_current:
        return ["UNREVIEWED_MAPPING_NOT_PUBLISHABLE"]
    for mapping in mappings:
        if (
            mapping.get("conceptId") not in record.get("conceptIds", [])
            or mapping.get("programmeVersionId") != record.get("examStandardVersionId")
            or mapping.get("mappingState") != "PUBLISHABLE"
            or mapping.get("dataLane") != "OPERATIONAL"
            or not mapping.get("reviewerId")
            or not mapping.get("reviewRationale")
            or (mapping.get("mappingOrigin") == "automated" and not mapping.get("humanApprovalId"))
            or any(source.get("sourceKind") == "SYNTHETIC" for source in mapping.get("sourceRefs", []))
        ):
            return ["UNREVIEWED_MAPPING_NOT_PUBLISHABLE"]
    return []


def public_content_errors(
    record: dict[str, Any],
    source_is_current: bool,
    rights_are_current: bool,
    mapping_sources_current: bool = False,
) -> list[str]:
    if record.get("dataLane") != "OPERATIONAL":
        return ["SYNTHETIC_PUBLICATION_BLOCKED"]
    if any(source.get("sourceKind") == "SYNTHETIC" for source in record.get("sourceRefs", [])):
        return ["SYNTHETIC_PUBLICATION_BLOCKED"]
    errors = rights_gate_errors(record, rights_are_current)
    if not source_is_current or not record.get("sourceRefs"):
        errors.append("PUBLIC_CONTENT_GATE_BLOCKED")
    errors.extend(question_mapping_errors(record, mapping_sources_current))
    return sorted(set(errors))


def filter_public_response(
    server_records: list[dict[str, Any]],
    mode: str,
    trusted_facts: dict[str, dict[str, bool]],
    client_assertions: dict[str, dict[str, Any]] | None = None,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Build a response from server-loaded records; client assertions are intentionally ignored."""
    del client_assertions
    response: list[dict[str, Any]] = []
    denied: list[str] = []
    if mode not in {"OPERATIONS", "DEMO_SYNTHETIC"}:
        return [], ["UNKNOWN_RESPONSE_MODE"]
    for record in server_records:
        lane = record.get("dataLane")
        if mode == "DEMO_SYNTHETIC":
            if lane == "SYNTHETIC":
                response.append(record)
            continue
        if lane != "OPERATIONAL":
            denied.append("SYNTHETIC_PUBLICATION_BLOCKED")
            continue
        facts = trusted_facts.get(record.get("id", ""), {})
        if record.get("dtoType") == "ConceptRelation":
            errors = public_relation_errors(record, facts.get("sourceCurrent", False))
        elif record.get("dtoType") in {"LearningContent", "Question", "Explanation"}:
            errors = public_content_errors(
                record,
                facts.get("sourceCurrent", False),
                facts.get("rightsCurrent", False),
                facts.get("mappingSourcesCurrent", False),
            )
        elif record.get("dtoType") in {"LearningEvidence", "ConceptMasteryProjection", "SkillStateProjection", "UserCredentialProgress"}:
            if not facts.get("learnerAuthorized", False):
                errors = ["LEARNER_ACCESS_DENIED"]
            elif record.get("dtoType") in {"ConceptMasteryProjection", "SkillStateProjection"} and (
                record.get("dirty", False)
                or facts.get("currentGeneration", record.get("inputGeneration")) != record.get("inputGeneration")
            ):
                errors = ["STALE_PROJECTION_BLOCKED"]
            else:
                errors = []
        else:
            errors = [] if record.get("reviewState") == "PUBLISHABLE" and facts.get("sourceCurrent", False) else ["PUBLIC_RECORD_GATE_BLOCKED"]
        if errors:
            denied.extend(errors)
        else:
            response.append(record)
    return response, sorted(set(denied))

