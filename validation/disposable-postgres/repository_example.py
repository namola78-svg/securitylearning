"""Isolated synthetic repository-port contract. No production adapter or writer.

Dependency-returned records are invented fixtures, NOT authenticated facts.
Equal generation labels/inventory comparisons do not prove a real atomic read.
"""
import asyncio
import copy
from manifest_receipts import (exact, fail, label, timestamp, digest, validate_scope,
                               manifest_fingerprint, bound_receipt_example)

SCHEMA = "SL_REPOSITORY_READSET_DRAFT_V1"

def outcome(gates):
    ranking = {"ELIGIBLE": 0, "HOLD": 1, "REJECT": 2}
    decision = max((verdict for verdict, _ in gates), key=ranking.get)
    return {"scope": "OFFLINE_REPOSITORY_EXAMPLE", "modelDecision": decision,
            "decision": "REJECT" if decision == "REJECT" else "HOLD",
            "operationalAllowed": False, "writeAllowed": False,
            "projectionAllowed": False, "contractApproved": False,
            "reasons": sorted({reason for _, reason in gates})}

def hold(reason):
    return outcome([("HOLD", reason)])

def interval(fact, now):
    start, end = timestamp(fact["validFrom"]), timestamp(fact["validUntil"])
    if not start <= now < end:
        fail("FACT_EXPIRED_OR_FUTURE")

def target_fact(fact, scope):
    if fact["contentId"] != scope["contentId"] or fact["revisionRef"] != scope["revisionRef"]:
        fail("FACT_TARGET")

def source_gate(facts, inventory, scope, now):
    try:
        if type(facts) is not list or not 1 <= len(facts) <= 64:
            fail("SOURCE_SET")
        if type(inventory) is not list or not 1 <= len(inventory) <= 64:
            fail("SOURCE_INVENTORY")
        expected = []
        for item in inventory:
            exact(item, "sourceRef sha256", "SOURCE_INVENTORY_FIELDS")
            expected.append((label(item["sourceRef"]), digest(item["sha256"])))
        seen, actual = set(), []
        for fact in facts:
            exact(fact, "sourceRef contentId revisionRef sha256 status validFrom validUntil recheckDue", "SOURCE_FIELDS")
            key = label(fact["sourceRef"])
            if key in seen:
                fail("SOURCE_DUPLICATE")
            seen.add(key)
            target_fact(fact, scope)
            digest(fact["sha256"])
            actual.append((key, fact["sha256"]))
            interval(fact, now)
            if fact["status"] != "SOURCE_VERIFIED" or timestamp(fact["recheckDue"]) <= now:
                fail("SOURCE_CURRENTNESS")
        if sorted(actual) != sorted(expected):
            fail("SOURCE_INVENTORY_MISMATCH")
        return "ELIGIBLE", "SOURCE:MODEL_CURRENT"
    except (ValueError, TypeError, KeyError):
        return "HOLD", "SOURCE:UNPROVEN"

def rights_gate(facts, scope, now):
    """Single-chain, exact-revision candidate. No approved revocation policy."""
    try:
        if type(facts) is not list or not 1 <= len(facts) <= 64:
            fail("RIGHTS_SET")
        by_id = {}
        for fact in facts:
            exact(fact, "id contentId revisionRef state use validFrom validUntil supersedes", "RIGHTS_FIELDS")
            key = label(fact["id"])
            if key in by_id:
                fail("RIGHTS_DUPLICATE")
            target_fact(fact, scope)
            if timestamp(fact["validFrom"]) >= timestamp(fact["validUntil"]):
                fail("RIGHTS_INTERVAL")
            if fact["state"] not in ("UNKNOWN", "PENDING", "AUTHORIZED", "RESTRICTED", "DENIED", "EXPIRED") or fact["use"] != "LEARNING_EVIDENCE":
                fail("RIGHTS_USE_OR_STATE")
            if fact["supersedes"] is not None:
                label(fact["supersedes"])
            by_id[key] = fact
        replaced = [f["supersedes"] for f in facts if f["supersedes"] is not None]
        if len(replaced) != len(set(replaced)) or any(k not in by_id for k in replaced):
            fail("RIGHTS_FORK_OR_MISSING_PREDECESSOR")
        tips = set(by_id) - set(replaced)
        if len(tips) != 1:
            fail("RIGHTS_TIPS")
        tip = by_id[next(iter(tips))]
        seen, current = set(), tip
        while current is not None:
            if current["id"] in seen:
                fail("RIGHTS_CYCLE")
            seen.add(current["id"])
            previous = by_id.get(current["supersedes"])
            if previous is not None and previous["validFrom"] > current["validFrom"]:
                fail("RIGHTS_TIME_ORDER")
            current = previous
        if seen != set(by_id):
            fail("RIGHTS_DISCONNECTED")
        interval(tip, now)
        if tip["state"] == "DENIED":
            return "REJECT", "RIGHTS:MODEL_DENIED"
        if tip["state"] != "AUTHORIZED":
            fail("RIGHTS_NOT_AUTHORIZED")
        return "ELIGIBLE", "RIGHTS:MODEL_CURRENT"
    except (ValueError, TypeError, KeyError):
        return "HOLD", "RIGHTS:UNPROVEN"

def review_gate(fact, scope, now):
    try:
        exact(fact, "id contentId revisionRef state reviewerRef reviewerActive approvedAt validFrom validUntil", "REVIEW_FIELDS")
        label(fact["id"])
        label(fact["reviewerRef"])
        target_fact(fact, scope)
        interval(fact, now)
        approved = timestamp(fact["approvedAt"])
        if fact["state"] != "PUBLISHABLE" or fact["reviewerActive"] is not True or not fact["validFrom"] <= approved <= now:
            fail("REVIEW_NOT_CURRENT")
        return "ELIGIBLE", "REVIEW:MODEL_CURRENT"
    except (ValueError, TypeError, KeyError):
        return "HOLD", "REVIEW:UNPROVEN"

def create_repository_example(*, read_principal, read_set, now, max_age_ms, read_timeout_ms):
    """Closed dependency ports for synthetic tests; accepts target identifiers only.

    Caller cancellation propagates; cooperative read timeout yields HOLD. No
    hard resource bound or actual session/JWT/revocation check is implemented.
    """
    if not all(callable(f) for f in (read_principal, read_set, now)) or any(type(v) is not int or not 1 <= v <= 5000 for v in (max_age_ms, read_timeout_ms)):
        raise ValueError("EXAMPLE_CONFIGURATION")
    async def evaluate(request):
        try:
            # Client data never supplies principal, inventory, facts or verdicts.
            exact(request, "contentId revisionRef programmeId programmeVersionId conceptId eventKind", "REQUEST_FIELDS")
            target = copy.deepcopy(request)
            if target["eventKind"] not in ("ATTEMPT", "RESPONSE"):
                return hold("PROFILE:UNIMPLEMENTED")
            validate_scope({"learnerId": "00000000-0000-4000-8000-000000000001", **target})
        except (ValueError, TypeError, KeyError):
            return outcome([("REJECT", "REQUEST:IDENTIFIERS_ONLY_OR_UNSUPPORTED")])
        try:
            before = timestamp(now())
            principal = copy.deepcopy(await asyncio.wait_for(read_principal(), read_timeout_ms / 1000))
            exact(principal, "userId sessionId expiresAt", "PRINCIPAL_FIELDS")
            label(principal["sessionId"])
            scope = {**target, "learnerId": principal["userId"]}
            validate_scope(scope)
            authenticated_at = timestamp(now())
            if authenticated_at < before or timestamp(principal["expiresAt"]) <= authenticated_at:
                return hold("PRINCIPAL:UNAVAILABLE_OR_EXPIRED")
            data = copy.deepcopy(await asyncio.wait_for(read_set(copy.deepcopy(target), copy.deepcopy(principal)), read_timeout_ms / 1000))
            exact(data, "schema provenance readReceiptId generationBefore generationAfter sessionId learnerId scope observedAt validUntil manifest blobs inventory sourceInventory sourceFacts rightsFacts reviewFact receiptBundle permission", "READSET_FIELDS")
            if data["schema"] != SCHEMA or data["provenance"] != "SYNTHETIC_TEST":
                return hold("READSET:UNSUPPORTED")
            label(data["readReceiptId"])
            # Decimal generation is never coerced through a floating-point type.
            generation = data["generationBefore"]
            if type(generation) is not str or not generation.isascii() or not generation.isdigit() or not 1 <= len(generation) <= 19 or str(int(generation)) != generation or int(generation) > 9223372036854775807 or data["generationAfter"] != generation:
                return hold("READSET:MIXED_GENERATION")
            if data["scope"] != scope or data["sessionId"] != principal["sessionId"]:
                return hold("READSET:SCOPE_OR_SESSION_MISMATCH")
            validate_scope({**scope, "learnerId": data["learnerId"]})
            owner_mismatch = data["learnerId"] != principal["userId"]
            fingerprint = manifest_fingerprint(data["manifest"], data["blobs"])
            if fingerprint["revisionRef"] != scope["revisionRef"] or fingerprint["contentId"] != scope["contentId"]:
                return hold("MANIFEST:REVISION_MISMATCH")
            manifest = data["manifest"]
            if manifest["programmeId"] != scope["programmeId"] or manifest["programmeVersionId"] != scope["programmeVersionId"] or scope["conceptId"] not in manifest["conceptIds"]:
                return hold("MANIFEST:PROGRAMME_OR_CONCEPT_MISMATCH")
            inventory = data["inventory"]
            if type(inventory) is not list or not 1 <= len(inventory) <= 64:
                return hold("INVENTORY:UNAVAILABLE")
            actual = []
            for item in inventory:
                exact(item, "id revision sha256", "INVENTORY_FIELDS")
                actual.append((item["id"], item["revision"], item["sha256"]))
            expected = [(a["id"], a["revision"], a["sha256"]) for a in manifest["assets"]]
            if sorted(actual) != sorted(expected):
                return hold("INVENTORY:MANIFEST_MISMATCH")
            bundle = data["receiptBundle"]
            if type(bundle) is not dict or bundle.get("readReceiptId") != data["readReceiptId"] or bundle.get("capturedAt") != data["observedAt"] or bundle.get("validUntil") != data["validUntil"]:
                return hold("READSET:RECEIPT_MISMATCH")
            checked_at = timestamp(now())
            if checked_at < authenticated_at or principal["expiresAt"] <= checked_at:
                return hold("PRINCIPAL:UNAVAILABLE_OR_EXPIRED")
            observed, valid_until = timestamp(data["observedAt"]), timestamp(data["validUntil"])
            if not observed <= checked_at < valid_until or checked_at - observed > max_age_ms:
                return hold("READSET:STALE")
            receipt = bound_receipt_example(bundle, scope, checked_at, max_age_ms)
            gates = [(receipt["modelDecision"], "RECEIPTS:" + receipt["modelDecision"])]
            gates.append(("REJECT" if owner_mismatch else "ELIGIBLE", "OWNER:MODEL_CHECKED"))
            permission = data["permission"]
            try:
                exact(permission, "actorId action allowed validFrom validUntil", "PERMISSION_FIELDS")
                interval(permission, checked_at)
                if permission["actorId"] != principal["userId"] or permission["action"] != target["eventKind"] or type(permission["allowed"]) is not bool:
                    fail("PERMISSION_BINDING")
                gates.append(("ELIGIBLE" if permission["allowed"] else "REJECT", "PERMISSION:MODEL_CHECKED"))
            except (ValueError, TypeError, KeyError):
                gates.append(("HOLD", "PERMISSION:UNPROVEN"))
            gates.extend((source_gate(data["sourceFacts"], data["sourceInventory"], scope, checked_at),
                          rights_gate(data["rightsFacts"], scope, checked_at),
                          review_gate(data["reviewFact"], scope, checked_at)))
            return outcome(gates)
        except asyncio.TimeoutError:
            return hold("DEPENDENCY:TIMEOUT")
        except Exception:
            # Stable private reason; no IDs, raw facts, answer keys or exceptions.
            return hold("DEPENDENCY:UNAVAILABLE_OR_INVALID")
    return evaluate
