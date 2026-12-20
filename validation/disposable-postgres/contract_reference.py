"""Offline proposed-contract examples. Never authenticates, reads or writes a DB."""
import hashlib
import json
import re

BASE = frozenset({"OWNERSHIP", "PERMISSION", "SOURCE", "RIGHTS", "REVIEW", "PROGRAMME_VERSION", "MAPPING"})
PROFILES = {
    "ATTEMPT": BASE | {"ATTEMPT_RECEIPT", "ASSESSMENT"},
    "RESPONSE": BASE | {"ATTEMPT_RECEIPT", "ASSESSMENT"},
    "CONFIDENCE_SELF_REPORT": BASE | {"SELF_REPORT_PROVENANCE"},
    "REVIEW": BASE | {"LEARNING_REVIEW_RECEIPT"},
    "INVALIDATION": BASE | {"ORIGINAL_EVENT", "MUTATION_PERMISSION"},
    "CORRECTION": BASE | {"ORIGINAL_EVENT", "MUTATION_PERMISSION", "REPLACEMENT_PROFILE"},
}
DOMAIN = b"SecurityLearning.ContentRevision.v1\x00"

def proposed_revision(packet):
    """Digest encoder only: packet/provenance/manifest completeness are not trusted."""
    if not isinstance(packet, dict) or set(packet) != {"contentId", "rowVersion", "manifestDigest"}:
        raise ValueError("REVISION_FIELDS")
    content, generation, digest = (packet[k] for k in ("contentId", "rowVersion", "manifestDigest"))
    if not isinstance(content, str) or not re.fullmatch(r"content:[A-Za-z0-9._:-]+", content, flags=re.ASCII):
        raise ValueError("CONTENT_ID")
    if not isinstance(generation, str) or not re.fullmatch(r"[1-9][0-9]{0,18}", generation, flags=re.ASCII):
        raise ValueError("ROW_VERSION")
    if int(generation) > 9223372036854775807:
        raise ValueError("ROW_VERSION")
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest, flags=re.ASCII):
        raise ValueError("MANIFEST_DIGEST")
    # Exact array order, no whitespace, UTF-8. Every scalar is a string.
    encoded = json.dumps([content, generation, digest], ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return "slcr1_" + hashlib.sha256(DOMAIN + encoded).hexdigest()

def model_event(event_kind, facts, *, root_valid=True):
    """Facts are invented fixtures, not HTTP inputs; never returns an operational allow."""
    reasons = []
    if root_valid is not True:
        decision, reasons = "HOLD", ["UNUSABLE_ROOT"]
    elif not isinstance(event_kind, str) or event_kind not in PROFILES:
        decision, reasons = "HOLD", ["UNSUPPORTED_PROFILE"]
    elif not isinstance(facts, dict):
        decision, reasons = "HOLD", ["PROFILE_EVIDENCE_SET"]
    else:
        usable = []
        if set(facts) - set(PROFILES[event_kind]):
            usable.append("HOLD")
            reasons.append("UNKNOWN_EVIDENCE")
        for kind in sorted(PROFILES[event_kind]):
            fact = facts.get(kind)
            # Do not coerce truthy strings, invalid verdicts or expired assertions.
            if not isinstance(fact, dict) or set(fact) != {"usable", "verdict"} or fact["usable"] is not True or fact["verdict"] not in ("ELIGIBLE", "HOLD", "REJECT"):
                usable.append("HOLD")
                reasons.append(kind + ":UNUSABLE")
            else:
                usable.append(fact["verdict"])
                reasons.append(kind + ":" + fact["verdict"])
        decision = max(usable, key={"ELIGIBLE": 0, "HOLD": 1, "REJECT": 2}.get)
    return {"modelDecision": decision, "scope": "OFFLINE_CONTRACT_EXAMPLE", "profileApproved": False,
            "decision": "REJECT" if decision == "REJECT" else "HOLD", "operationalAllowed": False, "writeAllowed": False,
            "projectionAllowed": False, "reasons": sorted(reasons)}
