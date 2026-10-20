"""Small, local, dependency-free checks for synthetic ontology records."""

from __future__ import annotations

from datetime import date
from typing import Any


def identifier_errors(ids: list[Any], prefix: str, kind: str) -> list[str]:
    """Shared ID checks; callers choose their own namespace, never convert IDs."""
    if any(not isinstance(value, str) or not value.startswith(prefix) for value in ids):
        return [f"INVALID_{kind}_ID"]
    if len(ids) != len(set(ids)):
        return [f"DUPLICATE_{kind}_ID"]
    return []


def reference_errors(references: list[str], known_ids: set[str], kind: str) -> list[str]:
    return [f"DANGLING_{kind}_REFERENCE"] if any(value not in known_ids for value in references) else []


def validate_concepts(concepts: list[dict[str, Any]]) -> list[str]:
    return identifier_errors([concept.get("id") for concept in concepts], "concept:", "CONCEPT")


def validate_dataset(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if data.get("fixtureStatus") != "SYNTHETIC":
        errors.append("SYNTHETIC_FIXTURE_REQUIRED")
    concepts = data.get("concepts", [])
    errors.extend(validate_concepts(concepts))
    concept_ids = {item.get("id") for item in concepts}

    prereq = []
    for relation in data.get("relations", []):
        if relation.get("authority") != "SYNTHETIC":
            errors.append("SYNTHETIC_AUTHORITY_MIXED")
        errors.extend(reference_errors([relation.get("subject"), relation.get("object")], concept_ids, "CONCEPT"))
        if relation.get("state") == "PUBLISHABLE" and not relation.get("source"):
            errors.append("PUBLISHABLE_SOURCE_REQUIRED")
        if relation.get("type") == "prerequisiteOf" and relation.get("state") in {
            "SOURCE_VERIFIED",
            "EXPERT_APPROVED",
            "PUBLISHABLE",
        }:
            prereq.append((relation.get("subject"), relation.get("object")))
    if has_cycle(prereq):
        errors.append("PREREQUISITE_CYCLE")
    return sorted(set(errors))


def has_cycle(edges: list[tuple[str, str]]) -> bool:
    graph: dict[str, list[str]] = {}
    for source, target in edges:
        graph.setdefault(source, []).append(target)
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(node: str) -> bool:
        if node in visiting:
            return True
        if node in visited:
            return False
        visiting.add(node)
        if any(visit(child) for child in graph.get(node, [])):
            return True
        visiting.remove(node)
        visited.add(node)
        return False

    return any(visit(node) for node in graph)


def relation_has_expected_direction(
    relation: dict[str, str], expected_subject: str, expected_object: str
) -> bool:
    """Compare an assertion to the direction declared by its reviewed relation contract."""
    return relation.get("subject") == expected_subject and relation.get("object") == expected_object


def relation_direction_errors(
    relation: dict[str, str], expected_subject: str, expected_object: str
) -> list[str]:
    if relation_has_expected_direction(relation, expected_subject, expected_object):
        return []
    return ["RELATION_DIRECTION_REVIEW_REQUIRED"]


def mapping_errors(mapping: dict[str, Any]) -> list[str]:
    errors = []
    if mapping.get("origin") == "automated" and mapping.get("state") == "PUBLISHABLE":
        errors.append("UNREVIEWED_MAPPING_NOT_PUBLISHABLE")
    if mapping.get("state") == "PUBLISHABLE" and not mapping.get("source"):
        errors.append("PUBLISHABLE_SOURCE_REQUIRED")
    return errors


def content_errors(content: dict[str, Any]) -> list[str]:
    if content.get("publishable") and content.get("rights") != "AUTHORIZED":
        return ["RIGHTS_NOT_AUTHORIZED"]
    if content.get("publishable") and not content.get("rightsEvidence"):
        return ["RIGHTS_EVIDENCE_REQUIRED"]
    return []


def is_active(version: dict[str, Any], on_date: date) -> bool:
    start = date.fromisoformat(version["validFrom"])
    end = date.fromisoformat(version["validTo"]) if version.get("validTo") else None
    return start <= on_date and (end is None or on_date < end)


def group_progress_by_credential(
    progress: list[dict[str, Any]],
) -> dict[str, list[dict[str, Any]]]:
    """Keep course/credential summaries keyed to their own credential version."""
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in progress:
        grouped.setdefault(row["credentialVersionId"], []).append(row)
    return grouped


def source_is_current(source: dict[str, Any], on_date: date) -> bool:
    if source.get("reviewState") != "SOURCE_VERIFIED":
        return False
    start = date.fromisoformat(source["validFrom"]) if source.get("validFrom") else None
    end = date.fromisoformat(source["validTo"]) if source.get("validTo") else None
    recheck = date.fromisoformat(source["recheckDue"]) if source.get("recheckDue") else None
    return (start is None or start <= on_date) and (end is None or on_date < end) and (recheck is None or on_date < recheck)


def rights_are_current(attestation: dict[str, Any], on_date: date) -> bool:
    if attestation.get("state") != "AUTHORIZED" or not attestation.get("evidenceId") or not attestation.get("reviewerId"):
        return False
    effective = date.fromisoformat(attestation["effectiveFrom"]) if attestation.get("effectiveFrom") else None
    expiry = date.fromisoformat(attestation["expiresAt"]) if attestation.get("expiresAt") else None
    return (effective is None or effective <= on_date) and (expiry is None or on_date < expiry)


def publishability_errors(
    current_state: str,
    target_state: str,
    server_facts: dict[str, Any],
    on_date: date,
) -> list[str]:
    """Validate a requested transition using only facts loaded by the server."""
    allowed = {
        "PROPOSED": "SOURCE_VERIFIED",
        "SOURCE_VERIFIED": "EXPERT_APPROVED",
        "EXPERT_APPROVED": "PUBLISHABLE",
    }
    if allowed.get(current_state) != target_state:
        return ["INVALID_REVIEW_STATE_TRANSITION"]
    if target_state != "PUBLISHABLE":
        return []
    errors = []
    if not source_is_current(server_facts.get("source", {}), on_date):
        errors.append("SOURCE_NOT_CURRENT")
    if not server_facts.get("sourceLocatorId"):
        errors.append("PUBLISHABLE_SOURCE_REQUIRED")
    if server_facts.get("datasetLane") != "OPERATIONAL":
        errors.append("SYNTHETIC_PUBLICATION_BLOCKED")
    if server_facts.get("automationOrigin") and not server_facts.get("humanApprovalId"):
        errors.append("UNREVIEWED_MAPPING_NOT_PUBLISHABLE")
    if not server_facts.get("domainRangeValid"):
        errors.append("RELATION_ENDPOINT_TYPE_MISMATCH")
    if server_facts.get("recordKind") == "content" and not rights_are_current(server_facts.get("rights", {}), on_date):
        errors.append("RIGHTS_NOT_CURRENT")
    if not server_facts.get("reviewerId") or not server_facts.get("approvalRationale"):
        errors.append("EXPERT_APPROVAL_REQUIRED")
    return sorted(set(errors))


def validate_relation_contract(relation: dict[str, Any], contract: dict[str, Any]) -> list[str]:
    errors = []
    if relation.get("contractVersion") != contract.get("version") or relation.get("contractDigest") != contract.get("digest"):
        errors.append("RELATION_CONTRACT_VERSION_MISMATCH")
    if relation.get("subjectKind") != contract.get("subjectKind") or relation.get("objectKind") != contract.get("objectKind"):
        errors.append("RELATION_ENDPOINT_TYPE_MISMATCH")
    orientation = contract.get("expectedOrientation", {})
    if not relation_has_expected_direction(relation, orientation.get("subject"), orientation.get("object")):
        errors.append("RELATION_DIRECTION_REVIEW_REQUIRED")
    return sorted(set(errors))


def evidence_projection_errors(projection: dict[str, Any], current_generation: int) -> list[str]:
    if projection.get("inputGeneration") != current_generation or projection.get("dirty"):
        return ["STALE_EVIDENCE_PROJECTION"]
    return []


def validate_progress_scope(progress: list[dict[str, Any]], expected_credential_version: str) -> list[str]:
    if any(row.get("credentialVersionId") != expected_credential_version for row in progress):
        return ["CREDENTIAL_SCOPE_MISMATCH"]
    return []


def find_credential_version_overlaps(versions: list[dict[str, Any]]) -> list[tuple[str, str]]:
    overlaps = []
    grouped: dict[str, list[dict[str, Any]]] = {}
    for version in versions:
        grouped.setdefault(version["credentialId"], []).append(version)
    for credential_id, group in grouped.items():
        ordered = sorted(group, key=lambda item: item["validFrom"])
        for index, left in enumerate(ordered):
            left_end = left.get("validTo")
            for right in ordered[index + 1:]:
                if left_end is None or right["validFrom"] < left_end:
                    overlaps.append((left["id"], right["id"]))
    return overlaps

