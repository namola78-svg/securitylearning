"""Run existing read-only editorial gates; validation never grants publication."""
import argparse
import json
from pathlib import Path

from content_integrity import ROOT, validate_repository
from content_schema_validation import EngineUnavailable, validate_full
from editorial_review_handoff import check_packet
from security_annotation_review import check as check_security_review
from editorial_input_stability import capture_inputs, compare_inputs

def native_observed_inputs(mapping):
    result = {}
    for key, digest in mapping.items():
        native = str(Path(key))
        if native in result and result[native] != digest:
            raise ValueError("OBSERVED_INPUT_PATH_COLLISION")
        result[native] = digest
    return result


def validate_editorial(root=ROOT):
    root = Path(root).resolve()
    gates = {}
    observations = []
    try:
        before = capture_inputs(root)
    except Exception as exc:
        before = None
        gates["inputStability"] = {"required": True, "status": "FAIL", "errorCode": "INPUT_INVENTORY_INVALID",
                                   "errorType": type(exc).__name__}

    def run(name, operation, summarize):
        if before is None:
            gates[name] = {"required": True, "status": "NOT_RUN", "errorCode": "INPUT_INVENTORY_INVALID"}
            return
        try:
            result = operation()
            observations.append((name, native_observed_inputs(result.get("inputSha256", {}))))
            if result.get("schemaEngine"):
                observations.append((name, native_observed_inputs({d["file"]: d["sha256"] for d in result["schemaEngine"]["documents"]
                                            if "sha256" in d})))
            status = result["status"]
            gates[name] = {"required": True, "status": status,
                           **summarize(result)}
            if status != "PASS":
                gates[name]["errorCount"] = len(result.get("errors", [])) or 1
                if result.get("errorType"):
                    gates[name]["errorType"] = result["errorType"]
                if result.get("errors"):
                    gates[name]["errorCodes"] = sorted({e if isinstance(e, str) else e.get("code", "INVALID_INPUT")
                                                        for e in result["errors"]})
        except EngineUnavailable:
            gates[name] = {"required": True, "status": "NOT_RUN", "errorCode": "SCHEMA_ENGINE_UNAVAILABLE"}
        except Exception as exc:
            gates[name] = {"required": True, "status": "FAIL", "errorType": type(exc).__name__}

    run("editorial", lambda: validate_repository(root, require_index=True), lambda r: {
        "modules": r["modulesChecked"], "moduleAssets": r["assetRecordsChecked"],
        "moduleEditorialDefinitions": r["moduleEditorialDefinitionIdsChecked"],
        "technicalSources": r["technicalSourcesChecked"],
        "technicalSourcesWithLocalSnapshot": r["technicalSourcesWithLocalSnapshot"],
        "technicalSourceCaptureHolds": len(r["technicalSourceCaptureHolds"]),
        "technicalSourceCoverageModules": r["technicalSourceCoverageModulesChecked"],
        "technicalSourceRequirementPairs": r["technicalSourceRequirementPairsChecked"],
        "definitionCoverageModules": r["definitionCoverageModulesChecked"],
        "lessonDefinitionRequirements": r["lessonDefinitionRequirementsChecked"],
        "linkedSharedDefinitions": r["linkedSharedDefinitionsChecked"],
        "sharedCases": r["sharedCasesChecked"], "sharedAssets": r["sharedAssetRecordsChecked"],
        "guides": r["learningGuidesChecked"], "guideSourceRecords": r["guideSourceRecordsChecked"],
        "objectiveReviewHolds": len(r["warnings"])})
    run("fullSchema", lambda: validate_full(root, require_index=True), lambda r: {
        "fullSchemaEngine": r["fullSchemaEngine"], "documents": r["schemaEngine"]["documentCount"],
        "dependencies": r["schemaEngine"]["dependencies"]})
    directory = root / "content/validation/review"
    run("objectiveReview", lambda: check_packet(root, directory / "objective-variants.json",
                                                  directory / "OBJECTIVE_VARIANT_REVIEW_20261025.md"),
        lambda r: {"reviewEntries": r["reviewEntries"], "humanDecisionsRecorded": r["humanDecisionsRecorded"]})
    run("securityReview", lambda: check_security_review(root), lambda r: {
        **({"selectedSourceRecords": r["counts"]["selectedSourceRecords"],
             "practiceEvidenceBindings": r["practiceEvidenceBindings"],
             "uniqueHistoricalFunctionCalls": r["uniqueHistoricalFunctionCalls"],
             "humanDecisionsRecorded": r["humanDecisions"], "newRuntimeExecutions": r["newRuntimeExecutions"]}
           if r["status"] == "PASS" else {})})
    if before is not None:
        try:
            gates["inputStability"] = compare_inputs(before, capture_inputs(root), observations)
        except Exception as exc:
            gates["inputStability"] = {"required": True, "status": "FAIL", "errorCode": "INPUT_INVENTORY_INVALID",
                                       "errorType": type(exc).__name__}
    return {"status": "PASS" if all(g["status"] == "PASS" for g in gates.values()) else "FAIL",
            "scope": "EDITORIAL_VALIDATION_ONLY_NOT_PUBLICATION_APPROVAL", "gates": gates,
            "remoteCI": "NOT_ASSESSED", "productTests": "NOT_RUN", "expertApproval": "HOLD",
            "rightsStatus": "UNKNOWN", "publicationDecision": "HOLD", "publishable": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    result = validate_editorial(args.root)
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    return 0 if result["status"] == "PASS" else (2 if any(
        gate.get("errorCode") == "SCHEMA_ENGINE_UNAVAILABLE" for gate in result["gates"].values()) else 1)


if __name__ == "__main__":
    raise SystemExit(main())
