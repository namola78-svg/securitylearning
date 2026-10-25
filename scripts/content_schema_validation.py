"""Full Draft 2020-12 validation plus the existing editorial integrity checks.

Install the hash-locked engine separately. Missing dependencies never fall back
to the structural subset or count as a passing full-engine run.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from content_integrity import ROOT, VALIDATION, strict_json, validate_repository, walk

DIALECT = "https://json-schema.org/draft/2020-12/schema"
SCHEMA = VALIDATION / "editorial-integrity.schema.json"
LOCK = VALIDATION / "schema-engine-linux-cp312.lock"
SHARED_SCHEMA = VALIDATION / "shared-case.schema.json"
GUIDE_SCHEMA = VALIDATION / "learning-guide.schema.json"


class EngineUnavailable(RuntimeError):
    pass


def dependencies():
    versions = {}
    for line in LOCK.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        match = re.fullmatch(r"([A-Za-z0-9_.-]+)==([^ ]+) --hash=sha256:([0-9a-f]{64})", line)
        if not match:
            raise ValueError("invalid engine lock")
        name, expected, _ = match.groups()
        try:
            actual = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError as exc:
            raise EngineUnavailable("missing pinned engine dependency: " + name) from exc
        if actual != expected:
            raise EngineUnavailable("pinned engine version mismatch: " + name)
        versions[name] = actual
    if len(versions) != 6 or "jsonschema" not in versions:
        raise ValueError("incomplete engine lock")
    return versions


def reject_external_refs(schema):
    for _, node in walk(schema):
        for key in ("$ref", "$dynamicRef"):
            if key in node and (not isinstance(node[key], str) or not node[key].startswith("#")):
                raise ValueError("external schema references are forbidden")


def deny_retrieval(uri):
    raise ValueError("network schema retrieval forbidden")


def json_pointer(parts):
    return "".join("/" + str(p).replace("~", "~0").replace("/", "~1") for p in parts)


class FullEngine:
    def __init__(self, schema_path=SCHEMA):
        self.versions = dependencies()
        from jsonschema import Draft202012Validator
        from referencing import Registry

        self.schema_path = Path(schema_path)
        self.schema = strict_json(self.schema_path)
        if self.schema.get("$schema") != DIALECT:
            raise ValueError("Draft 2020-12 dialect required")
        shared_schema = strict_json(SHARED_SCHEMA)
        if shared_schema.get("$schema") != DIALECT:
            raise ValueError("shared schema Draft 2020-12 dialect required")
        self.schema.setdefault("$defs", {}).update(shared_schema["$defs"])
        guide_schema = strict_json(GUIDE_SCHEMA)
        if guide_schema.get("$schema") != DIALECT:
            raise ValueError("guide schema Draft 2020-12 dialect required")
        self.schema["$defs"].update(guide_schema["$defs"])
        reject_external_refs(self.schema)
        Draft202012Validator.check_schema(self.schema)
        self.validators = {}
        for kind in ("module", "practice", "snapshot", "sharedMetadata", "sharedCase", "sharedPractice",
                     "learningGuide", "learningGuideSource"):
            if kind not in self.schema.get("$defs", {}):
                raise ValueError("missing document definition: " + kind)
            spec = dict(self.schema, **{"$ref": "#/$defs/" + kind})
            self.validators[kind] = Draft202012Validator(spec, registry=Registry(retrieve=deny_retrieval))

    def errors(self, value, kind):
        # Diagnostics identify locations and keywords without echoing body text.
        result = [{"instancePointer": json_pointer(e.absolute_path),
                   "schemaPointer": json_pointer(e.absolute_schema_path), "keyword": e.validator}
                  for e in self.validators[kind].iter_errors(value)]
        return sorted(result, key=lambda e: (e["instancePointer"], e["schemaPointer"], e["keyword"]))


def declared_path(base, declaration):
    try:
        parsed = urlsplit(declaration)
        if parsed.scheme or parsed.netloc or parsed.query or Path(parsed.path).is_absolute():
            raise ValueError("local file required")
        return base / parsed.path
    except (TypeError, ValueError):
        return base / "__invalid_file_reference__"


def scheduled_documents(content):
    for module in sorted((content / "drafts").rglob("module.json")):
        module.resolve().relative_to(content)
        try:
            metadata = strict_json(module)
            declaration = metadata["files"]["practice"]
        except (ValueError, OSError, KeyError, TypeError):
            declaration = None
            metadata = {}
        yield "module", module
        yield "practice", declared_path(module.parent, declaration)
        for snapshot in sorted(module.parent.glob("source.snapshot*.json")):
            yield "snapshot", snapshot
        if "learningGuideMetadata" in metadata.get("files", {}) or (module.parent / "learning-guide.json").exists():
            for kind, key in (("learningGuide", "learningGuideMetadata"), ("learningGuideSource", "learningGuideSource")):
                yield kind, declared_path(module.parent, metadata.get("files", {}).get(key))
    for metadata in sorted((content / "drafts").rglob("metadata.json")):
        metadata.resolve().relative_to(content)
        yield "sharedMetadata", metadata
        try:
            files = strict_json(metadata)["files"]
        except (ValueError, OSError, KeyError, TypeError):
            files = {}
        for kind, key in (("sharedCase", "CASE"), ("sharedPractice", "PRACTICE"), ("snapshot", "SOURCE")):
            yield kind, declared_path(metadata.parent, files.get(key))


def validate_full(root=ROOT, schema_path=SCHEMA, require_index=False):
    engine = FullEngine(schema_path)
    root = Path(root).resolve()
    content = (root / "content").resolve()
    result = validate_repository(root, require_index=require_index)
    documents = []
    seen = set()
    for kind, path in scheduled_documents(content):
        identity = (kind, path)
        if identity in seen:
            continue
        seen.add(identity)
        rel = str(path.relative_to(root))
        record = {"file": rel, "kind": kind, "status": "FAIL"}
        try:
            path.resolve().relative_to(content)
            value = strict_json(path)
            record["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
            errors = engine.errors(value, kind)
            record["status"] = "FAIL" if errors else "PASS"
            for error in errors:
                result["errors"].append(dict(error, code="FULL_SCHEMA_INVALID", file=rel))
        except (OSError, ValueError, KeyError, TypeError) as exc:
            result["errors"].append({"code": "FULL_SCHEMA_INPUT_INVALID", "file": rel,
                                     "errorType": type(exc).__name__})
        documents.append(record)
    if not documents:
        result["errors"].append({"code": "FULL_SCHEMA_NO_DOCUMENTS"})
    result["fullSchemaEngine"] = "PASS" if documents and all(x["status"] == "PASS" for x in documents) else "FAIL"
    result["schemaEngine"] = {"name": "jsonschema.Draft202012Validator", "dialect": DIALECT,
                              "dependencies": engine.versions,
                              "schemaSha256": hashlib.sha256(Path(schema_path).read_bytes()).hexdigest(),
                              "sharedSchemaSha256": hashlib.sha256(SHARED_SCHEMA.read_bytes()).hexdigest(),
                              "guideSchemaSha256": hashlib.sha256(GUIDE_SCHEMA.read_bytes()).hexdigest(),
                              "lockSha256": hashlib.sha256(LOCK.read_bytes()).hexdigest(),
                              "schemaSelfValidation": "PASS", "networkRetrieval": "DISABLED",
                              "documentCount": len(documents), "documents": documents}
    result["scopeExclusions"] = []
    result["status"] = "FAIL" if result["errors"] else "PASS"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--schema", type=Path, default=SCHEMA)
    args = parser.parse_args()
    try:
        result = validate_full(args.root, args.schema, require_index=True)
        exit_code = 0 if result["status"] == "PASS" else 1
    except EngineUnavailable as exc:
        result = {"status": "FAIL", "fullSchemaEngine": "NOT_RUN",
                  "errors": [{"code": "SCHEMA_ENGINE_UNAVAILABLE", "detail": str(exc)}],
                  "remoteCI": "NOT_ASSESSED", "publishable": False}
        exit_code = 2
    except Exception as exc:
        # Configuration/resolution failures also fail closed, never a subset PASS.
        result = {"status": "FAIL", "fullSchemaEngine": "FAIL",
                  "errors": [{"code": "SCHEMA_ENGINE_CONFIGURATION_INVALID", "errorType": type(exc).__name__}],
                  "remoteCI": "NOT_ASSESSED", "publishable": False}
        exit_code = 2
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
