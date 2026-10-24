"""DRAFT: bounded offline content fingerprints and receipt binding examples.

All inputs are invented test fixtures. This module has no Auth, DB, file/network
loader, signature verification, rights resolver, operational allow or writer.
"""
import hashlib
import json
import re
from contract_reference import PROFILES, proposed_revision, model_event

MANIFEST = "SL_MANIFEST_DRAFT_V1"
RECEIPTS = "SL_RECEIPTS_DRAFT_V1"
POLICY = "SL_EVENT_PROFILE_DRAFT_V1"
MAX_ASSETS = 64
MAX_TOTAL_BYTES = 2 * 1024 * 1024

def fail(code):
    raise ValueError(code)

def exact(value, fields, code):
    if type(value) is not dict or set(value) != set(fields.split()):
        fail(code)

def pattern(value, regex, code):
    if type(value) is not str or len(value) > 200 or not re.fullmatch(regex, value, re.ASCII):
        fail(code)
    return value

def identifier(value, namespace):
    return pattern(value, namespace + r":[A-Za-z0-9._:-]+", "IDENTIFIER")

def digest(value):
    return pattern(value, r"[0-9a-f]{64}", "DIGEST")

def label(value):
    return pattern(value, r"[A-Za-z0-9._:-]+", "LABEL")

def timestamp(value):
    if type(value) is not int or not 0 <= value <= 9007199254740991:
        fail("TIME")
    return value

def ordered_ids(values, namespace, limit=64):
    if type(values) is not list or not 1 <= len(values) <= limit:
        fail("IDENTIFIER_LIST")
    parsed = [identifier(v, namespace) for v in values]
    if len(set(parsed)) != len(parsed):
        fail("DUPLICATE_IDENTIFIER")
    return sorted(parsed)

def manifest_fingerprint(manifest, blobs):
    """Verify only the supplied, bounded inventory against supplied in-memory bytes.

    Inventory completeness against the canonical repository is NOT implemented.
    Question bytes are opaque: their internal format and scoring semantics are
    not validated. ANSWER_KEY digests/results must stay server-private.
    """
    exact(manifest, "schema contentId rowVersion title contentKind programmeId programmeVersionId conceptIds relationContractDigest assets", "MANIFEST_FIELDS")
    if manifest["schema"] != MANIFEST:
        fail("MANIFEST_VERSION")
    content = identifier(manifest["contentId"], "content")
    programme = identifier(manifest["programmeId"], "(?:cred|prog)")
    standard = identifier(manifest["programmeVersionId"], "standard")
    concepts = ordered_ids(manifest["conceptIds"], "concept", 100)
    relation = digest(manifest["relationContractDigest"])
    title = manifest["title"]
    if type(title) is not str or not 1 <= len(title) <= 500 or any(ord(c) < 32 or ord(c) == 127 or 0xD800 <= ord(c) <= 0xDFFF for c in title):
        fail("TITLE")
    kind = manifest["contentKind"]
    if kind not in ("lesson", "question"):
        fail("UNSUPPORTED_CONTENT_KIND")
    assets = manifest["assets"]
    if type(assets) is not list or not 1 <= len(assets) <= MAX_ASSETS or type(blobs) is not dict:
        fail("ASSET_LIMIT")
    parsed, seen, blob_keys = [], {}, set()
    total = 0
    for asset in assets:
        exact(asset, "id kind revision sha256 dependencies", "ASSET_FIELDS")
        key = identifier(asset["id"], "asset")
        asset_kind = asset["kind"]
        if asset_kind not in ("BODY", "QUESTION", "EXPLANATION", "ANSWER_KEY", "RUBRIC"):
            fail("ASSET_KIND")
        revision = label(asset["revision"])
        sha = digest(asset["sha256"])
        dependencies = asset["dependencies"]
        if type(dependencies) is not list or len(dependencies) > MAX_ASSETS:
            fail("DEPENDENCIES")
        deps = [identifier(v, "asset") for v in dependencies]
        if len(deps) != len(set(deps)) or key in deps or key in seen:
            fail("DUPLICATE_OR_SELF_REFERENCE")
        blob_key = (key, revision)
        payload = blobs.get(blob_key)
        if type(payload) is not bytes or not payload:
            fail("ASSET_BYTES_UNAVAILABLE")
        total += len(payload)
        if total > MAX_TOTAL_BYTES:
            fail("ASSET_BYTE_LIMIT")
        if hashlib.sha256(payload).hexdigest() != sha:
            fail("ASSET_DIGEST_MISMATCH")
        blob_keys.add(blob_key)
        seen[key] = asset
        parsed.append([key, asset_kind, revision, sha, sorted(deps)])
    if set(blobs) != blob_keys:
        fail("BLOB_INVENTORY_MISMATCH")
    kinds = [a["kind"] for a in assets]
    if kinds.count("BODY") != 1:
        fail("BODY_REQUIRED")
    if kind == "lesson" and any(k not in ("BODY", "EXPLANATION") for k in kinds):
        fail("LESSON_ASSET_PROFILE")
    if kind == "question" and "QUESTION" not in kinds:
        fail("QUESTION_REQUIRED")
    visiting, visited = set(), set()
    def visit(key):
        if key in visiting:
            fail("DEPENDENCY_CYCLE")
        if key in visited:
            return
        visiting.add(key)
        for dependency in seen[key]["dependencies"]:
            if dependency not in seen:
                fail("DEPENDENCY_UNAVAILABLE")
            visit(dependency)
        visiting.remove(key)
        visited.add(key)
    for key in seen:
        visit(key)
    if kind == "question":
        used = set()
        for asset in assets:
            if asset["kind"] == "QUESTION":
                grading = [seen[d] for d in asset["dependencies"] if seen[d]["kind"] in ("ANSWER_KEY", "RUBRIC")]
                if sorted(a["kind"] for a in grading) != ["ANSWER_KEY", "RUBRIC"]:
                    fail("GRADING_DEPENDENCIES_REQUIRED")
                used.update(a["id"] for a in grading)
        if any(a["kind"] in ("ANSWER_KEY", "RUBRIC") and a["id"] not in used for a in assets):
            fail("ORPHAN_GRADING_ASSET")
    canonical = [MANIFEST, content, manifest["rowVersion"], title, kind, programme, standard, concepts, relation, sorted(parsed)]
    encoded = json.dumps(canonical, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    sha = hashlib.sha256(b"SecurityLearning.Manifest.draft.v1\x00" + encoded).hexdigest()
    packet = {"contentId": content, "rowVersion": manifest["rowVersion"], "manifestDigest": sha}
    return {**packet, "revisionRef": proposed_revision(packet)}

def validate_scope(scope):
    exact(scope, "learnerId contentId revisionRef programmeId programmeVersionId conceptId eventKind", "SCOPE_FIELDS")
    pattern(scope["learnerId"], r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}", "SYNTHETIC_UUID")
    identifier(scope["contentId"], "content")
    pattern(scope["revisionRef"], r"slcr1_[0-9a-f]{64}", "REVISION_REF")
    identifier(scope["programmeId"], "(?:cred|prog)")
    identifier(scope["programmeVersionId"], "standard")
    identifier(scope["conceptId"], "concept")
    if scope["eventKind"] not in ("ATTEMPT", "RESPONSE"):
        fail("TYPED_PROFILE_UNIMPLEMENTED")

def bound_receipt_example(bundle, expected_scope, checked_at, max_age_ms):
    """Structural/time/binding checks only, using synthetic dependency inputs.

    No client-supplied usable flag. Authority text is a fixture marker, NOT
    cryptographic/repository authority. Unsupported typed profiles stay HOLD.
    """
    try:
        validate_scope(expected_scope)
        now = timestamp(checked_at)
        if type(max_age_ms) is not int or max_age_ms <= 0:
            fail("FRESHNESS_CONFIGURATION")
        exact(bundle, "schema policyVersion provenance readReceiptId capturedAt validUntil scope receipts", "BUNDLE_FIELDS")
        if bundle["schema"] != RECEIPTS or bundle["policyVersion"] != POLICY or bundle["provenance"] != "SYNTHETIC_TEST":
            fail("BUNDLE_VERSION_OR_PROVENANCE")
        read_id = label(bundle["readReceiptId"])
        captured = timestamp(bundle["capturedAt"])
        expires = timestamp(bundle["validUntil"])
        if not captured <= now < expires or now - captured > max_age_ms or bundle["scope"] != expected_scope:
            fail("ROOT_BINDING_OR_STALE")
        receipts = bundle["receipts"]
        if type(receipts) is not list or len(receipts) > 32:
            fail("RECEIPT_LIMIT")
        grouped, ids = {}, set()
        for receipt in receipts:
            if type(receipt) is not dict or type(receipt.get("kind")) is not str:
                fail("RECEIPT_SHAPE")
            grouped.setdefault(receipt["kind"], []).append(receipt)
        facts = {}
        attempts, assessments = [], []
        required = PROFILES[expected_scope["eventKind"]]
        for kind, candidates in grouped.items():
            if kind not in required:
                facts[kind] = {"usable": False, "verdict": "HOLD"}
                continue
            if len(candidates) != 1:
                facts[kind] = {"usable": False, "verdict": "HOLD"}
                continue
            r = candidates[0]
            try:
                exact(r, "id kind readReceiptId scope observedAt validFrom validUntil verdict evidenceRef details", "RECEIPT_FIELDS")
                identity = label(r["id"])
                if identity in ids or sum(1 for item in receipts if item.get("id") == identity) != 1:
                    fail("DUPLICATE_RECEIPT")
                ids.add(identity)
                label(r["evidenceRef"])
                if r["readReceiptId"] != read_id or r["scope"] != expected_scope:
                    fail("RECEIPT_BINDING")
                observed, start, end = [timestamp(r[k]) for k in ("observedAt", "validFrom", "validUntil")]
                if not start <= observed <= captured <= now < min(end, expires):
                    fail("RECEIPT_STALE")
                if r["verdict"] not in ("ELIGIBLE", "HOLD", "REJECT"):
                    fail("VERDICT")
                details = r["details"]
                if kind == "ATTEMPT_RECEIPT":
                    exact(details, "attemptId completedAt", "ATTEMPT_FIELDS")
                    label(details["attemptId"])
                    if timestamp(details["completedAt"]) > observed:
                        fail("ATTEMPT_INCOMPLETE")
                    attempts.append(details["attemptId"])
                elif kind == "ASSESSMENT":
                    exact(details, "attemptId rubricRevisionRef gradingReceiptRef responseDigest", "ASSESSMENT_FIELDS")
                    for key in ("attemptId", "rubricRevisionRef", "gradingReceiptRef"):
                        label(details[key])
                    digest(details["responseDigest"])
                    assessments.append(details["attemptId"])
                else:
                    # Generic witness references only; fact-specific source,
                    # rights/review/role evaluation is an unimplemented port.
                    exact(details, "witnessRef", "WITNESS_FIELDS")
                    label(details["witnessRef"])
                facts[kind] = {"usable": True, "verdict": r["verdict"]}
            except (ValueError, TypeError):
                facts[kind] = {"usable": False, "verdict": "HOLD"}
        if attempts and assessments and attempts != assessments:
            facts["ASSESSMENT"] = {"usable": False, "verdict": "HOLD"}
        return model_event(expected_scope["eventKind"], facts)
    except (ValueError, TypeError, KeyError):
        return model_event("UNSUPPORTED", {}, root_valid=False)
