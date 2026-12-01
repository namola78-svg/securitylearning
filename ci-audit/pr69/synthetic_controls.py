"""Execute the approved audit controls without writing any subject files."""
import copy
import hashlib
import importlib.metadata
import json
import sys
import traceback

from jsonschema import Draft202012Validator
from referencing import Registry
from referencing.exceptions import Unresolvable

from verify_audit import (
    HERE, SUBJECT, InputGuardError, read, require, sha, verify_document_bytes,
    verify_document_inventory, SYNTHETIC_EXPECTATIONS,
)

REMOTE_URI = "https://example.invalid/pr69-audit-external-resource.json"
DRAFT_URI = "https://json-schema.org/draft/2020-12/schema"


class ExternalReferenceDenied(RuntimeError):
    pass


def exception_chain_contains(error, expected):
    while error is not None:
        if error is expected:
            return True
        error = error.__cause__
    return False


def guard_rejection(validator, args, expected):
    try:
        validator(*args)
    except InputGuardError as error:
        require(str(error) == expected, f"Unexpected guard rejection: {error}")
        return str(error)
    raise RuntimeError(f"Expected guard rejection: {expected}")


def matching_error(validator, specimen, keyword, expected_path):
    for error in validator.iter_errors(specimen):
        if error.validator == keyword and list(error.absolute_path) == expected_path:
            return error
    raise RuntimeError(f"Expected schema rejection for {keyword} at {expected_path}")


def run():
    inputs_path = HERE / "INPUT_MANIFEST.json"
    inputs = read(inputs_path)
    schema_path = SUBJECT / inputs["schema"]["path"]
    require(sha(schema_path) == inputs["schema"]["sha256"], "Control schema hash differs")
    sys.path.insert(0, str(SUBJECT / "scripts"))
    from content_integrity import strict_json

    schema = strict_json(schema_path)
    require(schema.get("$schema") == DRAFT_URI, "Unexpected schema draft")
    Draft202012Validator.check_schema(schema)
    docs = inputs["documents"]
    verify_document_inventory(docs)
    retrievals = []
    denial = ExternalReferenceDenied(f"REMOTE_SCHEMA_RETRIEVAL_FORBIDDEN: {REMOTE_URI}")

    def deny_external(uri):
        retrievals.append(uri)
        raise denial

    registry = Registry(retrieve=deny_external)
    specimens = {}
    for kind in ("module", "practice", "snapshot"):
        row = min((item for item in docs if item["kind"] == kind), key=lambda item: item["path"])
        path = SUBJECT / row["path"]
        raw = path.read_bytes()
        verify_document_bytes(row, raw)
        validator = Draft202012Validator({**schema, "$ref": f"#/$defs/{kind}"}, registry=registry)
        specimens[kind] = (row, raw, strict_json(path), validator)

    def valid_specimen(kind):
        row, _, value, validator = specimens[kind]
        validator.validate(value)
        return {"path": row["path"], "sha256": row["sha256"]}

    module_row, module_bytes, module, module_validator = specimens["module"]

    def invalid_type():
        clone = copy.deepcopy(module)
        clone["format"] = 0
        error = matching_error(module_validator, clone, "type", ["format"])
        return {"keyword": error.validator, "instancePath": list(error.absolute_path),
                "schemaPath": list(error.absolute_schema_path)}

    def changed_bytes():
        changed = bytes([module_bytes[0] ^ 1]) + module_bytes[1:]
        reason = guard_rejection(verify_document_bytes, (module_row, changed), "DOCUMENT_HASH_MISMATCH")
        return {"path": module_row["path"], "originalSha256": module_row["sha256"],
                "changedSha256": hashlib.sha256(changed).hexdigest(), "guard": reason}

    def removed_document():
        reduced = [row for row in docs if row["path"] != module_row["path"]]
        reason = guard_rejection(verify_document_inventory, (reduced,), "DOCUMENT_INVENTORY_MISMATCH")
        return {"removedPath": module_row["path"], "count": len(reduced), "guard": reason}

    def removed_property():
        clone = copy.deepcopy(module)
        del clone["format"]
        error = matching_error(module_validator, clone, "required", [])
        require("format" in error.validator_value, "Required-property rejection did not include format")
        return {"keyword": error.validator, "requiredProperty": "format",
                "schemaPath": list(error.absolute_schema_path)}

    def external_reference():
        require(not retrievals, "Unexpected external retrieval for local specimens")
        external = Draft202012Validator({"$schema": DRAFT_URI, "$ref": REMOTE_URI}, registry=registry)
        try:
            external.validate({})
        except Unresolvable as error:
            require(retrievals == [REMOTE_URI] and exception_chain_contains(error, denial),
                    "Reference failure did not come from the denial callback")
        else:
            raise RuntimeError("Unregistered external reference was accepted")
        return {"uri": REMOTE_URI, "retrievalAttempts": list(retrievals), "callback": type(denial).__name__}

    controls = {
        "normal-module": lambda: valid_specimen("module"),
        "normal-practice": lambda: valid_specimen("practice"),
        "normal-snapshot": lambda: valid_specimen("snapshot"),
        "tampered-type": invalid_type,
        "tampered-bytes": changed_bytes,
        "missing-document": removed_document,
        "missing-property": removed_property,
        "external-reference": external_reference,
    }
    require(controls.keys() == SYNTHETIC_EXPECTATIONS.keys(), "Control implementation inventory differs")
    results = []
    for name, check in controls.items():
        try:
            details = check()
        except Exception as error:
            traceback.print_exc()
            results.append({"id": name, "status": "FAIL", "error": type(error).__name__})
        else:
            results.append({"id": name, "status": "PASS", "observation": SYNTHETIC_EXPECTATIONS[name],
                            "details": details})
    passed = all(row["status"] == "PASS" for row in results)
    print(json.dumps({
        "status": "PASS" if passed else "FAIL",
        "engine": "jsonschema",
        "version": importlib.metadata.version("jsonschema"),
        "draft": DRAFT_URI,
        "schemaSha256": sha(schema_path),
        "inputsSha256": sha(inputs_path),
        "controls": results,
    }, ensure_ascii=True, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(run())
