"""Detect changes across sequential checks; not a lock or an independent signature."""
import hashlib
from pathlib import Path

from content_integrity import ROOT, semantic_hash

VALIDATOR_FILES = tuple("scripts/" + name + ".py" for name in (
    "content_integrity", "integration_contract_validation", "content_schema_validation",
    "shared_case_integrity", "learning_guide_integrity", "editorial_review_handoff",
    "security_annotation_review", "editorial_validation", "editorial_input_stability")) + tuple(
    "content/validation/" + name for name in (
        "editorial-integrity.schema.json", "shared-case.schema.json", "learning-guide.schema.json",
        "ontology-catalog.json", "schema-engine-linux-cp312.lock"))


def file_record(path, boundary):
    resolved = path.resolve(strict=True)
    resolved.relative_to(boundary)
    if not resolved.is_file():
        raise ValueError("regular input file required")
    return {"sha256": hashlib.sha256(resolved.read_bytes()).hexdigest(),
            "kind": "symlink" if path.is_symlink() else "file",
            "resolvedPath": resolved.relative_to(boundary).as_posix()}


def capture_inputs(root, validator_root=ROOT):
    root = Path(root).resolve()
    content = root / "content"
    content.resolve(strict=True).relative_to(root)
    inputs = {}
    for directory in (content / "drafts", content / "validation/review"):
        directory.resolve(strict=True).relative_to(content.resolve())
        if directory.is_symlink():
            raise ValueError("directory symlinks are not an inventoried input scope")
        if not directory.is_dir():
            raise ValueError("required editorial input directory missing")
        for path in (directory, *sorted(directory.rglob("*"))):
            if "__pycache__" in path.parts:
                continue
            if path.is_symlink() and path.is_dir():
                raise ValueError("directory symlinks are not an inventoried input scope")
            if path.is_file() or path.is_symlink():
                inputs[path.relative_to(root).as_posix()] = file_record(path, content.resolve())
    for path in sorted(content.iterdir()):
        if path.is_file() or (path.is_symlink() and not path.is_dir()):
            inputs[path.relative_to(root).as_posix()] = file_record(path, content.resolve())
    trusted = Path(validator_root).resolve()
    validators = {name: file_record(trusted / name, trusted) for name in VALIDATOR_FILES}
    return {"inputs": inputs, "validators": validators,
            "contentFingerprintSha256": semantic_hash(inputs),
            "validatorFingerprintSha256": semantic_hash(validators)}


def compare_inputs(before, after, observations):
    errors = []
    changes = {}
    for key, code in (("inputs", "CONTENT_INPUT_CHANGED"), ("validators", "VALIDATOR_INPUT_CHANGED")):
        names = sorted(set(before[key]) | set(after[key]))
        changed = [name for name in names if before[key].get(name) != after[key].get(name)]
        changes[key] = changed
        if changed:
            errors.append(code)
    # A gate can emit Windows-native separators while the file inventory uses
    # canonical repository-relative POSIX paths. Normalize only the key used
    # to locate the same enumerated input; never skip hash or scope checking.
    observed = {}
    rejected = []
    conflicting = []
    for gate, mapping in observations:
        for raw_name, sha in mapping.items():
            if not isinstance(raw_name, str) or not raw_name or "\x00" in raw_name:
                rejected.append(repr(raw_name))
                continue
            name = raw_name.replace("\\", "/")
            parts = name.split("/")
            if (name.startswith("/") or ":" in parts[0]
                    or any(part in {"", ".", ".."} for part in parts)):
                rejected.append(raw_name)
                continue
            if name in observed and observed[name] != sha:
                conflicting.append(name)
            observed[name] = sha
    uncovered = sorted(name for name in observed if name not in before["inputs"])
    mismatches = sorted(name for name, sha in observed.items()
                        if name in before["inputs"] and before["inputs"][name]["sha256"] != sha)
    if rejected:
        errors.append("INVALID_OBSERVED_INPUT_PATH")
    if conflicting:
        errors.append("OBSERVED_INPUT_ALIAS_HASH_CONFLICT")
    if uncovered:
        errors.append("INPUT_COVERAGE_GAP")
    if mismatches:
        errors.append("GATE_INPUT_HASH_MISMATCH")
    return {"required": True, "status": "FAIL" if errors else "PASS", "errorCodes": errors,
            "contentFiles": len(before["inputs"]), "validatorFiles": len(before["validators"]),
            "observedFiles": len({name for _, mapping in observations for name in mapping}),
            "beforeContentFingerprintSha256": before["contentFingerprintSha256"],
            "afterContentFingerprintSha256": after["contentFingerprintSha256"],
            "beforeValidatorFingerprintSha256": before["validatorFingerprintSha256"],
            "afterValidatorFingerprintSha256": after["validatorFingerprintSha256"],
            "changedInputs": changes["inputs"], "changedValidators": changes["validators"],
            "uncoveredInputs": uncovered, "observedHashMismatches": mismatches,
            "limits": "BEFORE_AFTER_AND_OBSERVED_HASH_CHECK_NOT_ATOMIC_SNAPSHOT_OR_INDEPENDENT_SIGNATURE"}
