"""Run original teaching functions against local synthetic objects/callbacks.

Booking cases are exact source values. Flow inputs and this harness were
reconstructed from the source contract/table/observations; they are not the
unavailable original harness. No HTTP, authentication, DB or app code is used.
"""
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import copy
import hashlib
import json
import platform
import runpy

ROOT = Path(__file__).resolve().parent
INTERNAL_ERROR_MARKER = "SYNTHETIC-INTERNAL-EXCEPTION-NOT-FOR-RESPONSES"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def run():
    booking = runpy.run_path(str(ROOT / "booking_example.py"))["validate_booking"]
    read_document = runpy.run_path(str(ROOT / "secure_read_example.py"))["read_document"]
    cases = json.loads((ROOT / "booking-cases.json").read_text(encoding="utf-8"))["cases"]
    booking_records = []
    for case in cases:
        payload = copy.deepcopy(case["input"])
        before = copy.deepcopy(payload)
        result = booking(payload)
        projected = {key: result.get(key) for key in ("ok", "field", "reason")}
        expected = case["expected"]
        expected_full = ({"ok": True, "code": "ACCEPTED"} if expected["ok"] else
                         {"ok": False, "code": "INVALID_INPUT", "field": expected["field"], "reason": expected["reason"]})
        require(projected == expected and result == expected_full, "Booking mismatch: " + case["caseId"])
        require(payload == before, "Booking input changed: " + case["caseId"])
        booking_records.append({"caseId": case["caseId"], "result": result, "inputUnchanged": True, "expectedMatched": True})
    fixture = json.loads((ROOT / "flow-scenarios.json").read_text(encoding="utf-8"))
    expected_by_id = {record["caseId"]: record for record in fixture["sourceExpectedRecords"]}
    records = []
    for scenario in fixture["scenarios"]:
        model = copy.deepcopy(fixture["fixtureAssumptions"])
        owners, reviewers, contents = model["owners"], model["reviewers"], model["contents"]
        expected = expected_by_id[scenario["caseId"]]
        require(len(scenario["steps"]) == len(expected["steps"]), "Scenario step count differs")
        actual_steps = []
        for index, (step, expected_step) in enumerate(zip(scenario["steps"], expected["steps"])):
            calls = {"permission": [], "content": []}

            def permission_lookup(subject, document_id):
                calls["permission"].append([subject, document_id])
                mode = step["permissionBehavior"]
                if mode == "raise":
                    raise RuntimeError(INTERNAL_ERROR_MARKER)
                if mode == "allow_string":
                    return "allow"
                if mode == "allow_integer":
                    return 1
                require(mode == "lookup", "Unknown permission fixture mode")
                return owners.get(document_id) == subject or subject in reviewers.get(document_id, [])

            def content_lookup(document_id):
                calls["content"].append(document_id)
                if step["contentBehavior"] == "raise":
                    raise RuntimeError(INTERNAL_ERROR_MARKER)
                require(step["contentBehavior"] == "lookup", "Unknown content fixture mode")
                return contents[document_id]

            payload = copy.deepcopy(step["payload"])
            before = copy.deepcopy(payload)
            result = read_document(payload, step["trustedSubject"], permission_lookup, content_lookup)
            permission_calls, content_calls = len(calls["permission"]), len(calls["content"])
            require(result == expected_step["result"], "Flow result mismatch: " + scenario["caseId"])
            require((permission_calls, content_calls) == (expected_step["permissionCalls"], expected_step["contentCalls"]),
                    "Flow calls mismatch: " + scenario["caseId"])
            require(payload == before, "Flow input changed: " + scenario["caseId"])
            if not result["ok"]:
                encoded = json.dumps(result, ensure_ascii=False)
                require(INTERNAL_ERROR_MARKER not in encoded and all(text not in encoded for text in contents.values()),
                        "Synthetic internal data appeared in a rejected response")
                require(set(result) == {"ok", "code"}, "Unexpected rejected response fields")
            actual_steps.append({"result": result, "permissionCalls": permission_calls, "contentCalls": content_calls,
                                 "permissionArguments": calls["permission"], "contentArguments": calls["content"],
                                 "inputUnchanged": True, "expectedMatched": True})
            if index == 0 and scenario["afterFirstStepAction"] == "REVOKE_REVIEWER_DOC_0001":
                reviewers["DOC-0001"].remove("reviewer-a")
        records.append({"caseId": scenario["caseId"], "label": scenario["label"], "steps": actual_steps, "passed": True})
    request_count = sum(len(record["steps"]) for record in records)
    require(len(booking_records) == 16 and len(records) == 20 and request_count == 22, "Unexpected case totals")
    return {
        "format": "securitylearning.editorial-example-execution-receipt",
        "formatRevision": 1,
        "status": "PASSED",
        "executedAt": datetime.now(ZoneInfo("Asia/Seoul")).isoformat(),
        "pythonVersion": platform.python_version(),
        "scope": "LOCAL_PARSED_OBJECT_FUNCTIONS_WITH_SYNTHETIC_CALLBACKS_ONLY",
        "booking": {"caseCount": len(booking_records), "records": booking_records},
        "documentFlow": {"scenarioCount": len(records), "requestCount": request_count, "records": records,
                         "harnessOrigin": fixture["authorship"], "sourceHarnessRecovered": False,
                         "sourceHistoricalCaseHashReproduced": False},
        "functionCallCount": len(booking_records) + request_count,
        "sharedWithC14": True,
        "doubleCountAcrossModulesAllowed": False,
        "inputFilesSha256": {filename: sha(ROOT / filename) for filename in (
            "booking_example.py", "booking-cases.json", "secure_read_example.py", "flow-scenarios.json", "verify_security_examples.py")},
        "currentExecutionDistinctFromInheritedRecord": True,
        "notExecuted": ["HTTP_OR_PARSER", "AUTHENTICATION", "REAL_PERMISSION_SOURCE", "DATABASE", "CACHE", "ATOMIC_REVOCATION",
                        "CONCURRENCY", "TIMING_SIDE_CHANNEL", "PRODUCTION_LOGGING", "PRODUCT_SECURITY", "SIX_REQUIREMENTS_PLANS"],
        "limits": ["Only the stated synthetic inputs and callback behavior", "New harness inputs are reconstructed, not recovered original fixture bytes",
                   "Earlier design plans, review and publication holds remain unchanged"],
        "publicationDecision": "HOLD",
        "publishable": False,
    }


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
