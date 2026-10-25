"""Real Draft 2020-12 validation of the four fixed editorial packages.

Use the existing hash-locked CPython 3.12 environment. No network retrieval,
teaching example execution, package editing or publication is performed.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import re

from four_package_ontology_review import PACKAGES, local, require, run, strict_json

LOCK = 'content/validation/schema-engine-linux-cp312.lock'
LOCK_BLOB = '42ebfa18705f14d60db9b45f10bcfefb39b11305'


def local_references_only(value):
    if isinstance(value, dict):
        for key, child in value.items():
            if key in {'$ref', '$dynamicRef'}:
                require(isinstance(child, str) and child.startswith('#'), 'EXTERNAL_SCHEMA_REFERENCE')
            local_references_only(child)
    elif isinstance(value, list):
        for child in value:
            local_references_only(child)


def validate(root):
    root = root.resolve()
    structural = run(root)
    lock = local(root, LOCK).read_bytes()
    require(hashlib.sha1(b'blob ' + str(len(lock)).encode() + b'\0' + lock).hexdigest() == LOCK_BLOB,
            'DEPENDENCY_LOCK_CHANGED')
    dependencies = {}
    for line in lock.decode().splitlines():
        if not line or line.startswith('#'):
            continue
        match = re.fullmatch(r'([a-zA-Z0-9_-]+)==([^ ]+) --hash=sha256:([0-9a-f]{64})', line)
        require(match is not None, 'INVALID_DEPENDENCY_LOCK')
        name, expected, _ = match.groups()
        require(version(name) == expected, 'DEPENDENCY_VERSION_MISMATCH:' + name)
        dependencies[name] = expected
    require(len(dependencies) == 6, 'DEPENDENCY_LOCK_COVERAGE')
    from jsonschema import Draft202012Validator
    from referencing import Registry

    def deny_retrieval(uri):
        raise ValueError('EXTERNAL_SCHEMA_RETRIEVAL:' + str(uri))

    documents, probes, observed = [], [], {}
    for package in PACKAGES:
        base = Path(package).parent
        schema_path = str(base / 'package.schema.json')
        raw = local(root, schema_path).read_bytes()
        observed[schema_path] = hashlib.sha256(raw).hexdigest()
        schema = strict_json(raw.decode())
        local_references_only(schema)
        Draft202012Validator.check_schema(schema)
        for filename, kind in [('learning-package.json', 'package'), ('practice.ko.json', 'practice')]:
            path = str(base / filename)
            raw = local(root, path).read_bytes()
            observed[path] = hashlib.sha256(raw).hexdigest()
            data = strict_json(raw.decode())
            validator = Draft202012Validator({**schema, '$ref': '#/$defs/' + kind},
                                             registry=Registry(retrieve=deny_retrieval))
            errors = list(validator.iter_errors(data))
            require(not errors, 'SCHEMA_DOCUMENT_INVALID:' + path + ':' + ';'.join(e.message for e in errors))
            documents.append({'path': path, 'schemaPath': schema_path, 'definition': kind, 'status': 'PASS'})
            mutations = [('missing-rights', lambda d: d.pop('rightsStatus')),
                         ('publication-escalation', lambda d: d.update(publishable=True))]
            if kind == 'package':
                mutations += [('invented-canonical-id', lambda d: d['entities'][0].update(canonicalId='concept:invented')),
                              ('invented-official-mapping', lambda d: d.update(officialMappings=[{'id': 'invented'}]))]
            for label, mutation in mutations:
                changed = copy.deepcopy(data)
                mutation(changed)
                failures = list(validator.iter_errors(changed))
                require(bool(failures), 'SCHEMA_MUTATION_ACCEPTED:' + path + ':' + label)
                probes.append({'path': path, 'mutation': label, 'status': 'REJECTED_AS_EXPECTED',
                               'validators': sorted({e.validator for e in failures})})
    for path, digest in observed.items():
        require(hashlib.sha256(local(root, path).read_bytes()).hexdigest() == digest, 'INPUT_CHANGED_DURING_SCHEMA_RUN')
    return {'status': 'PASS', 'scope': 'FOUR_FIXED_EDITORIAL_PACKAGES_NOT_RUNTIME_OR_OFFICIAL_APPROVAL',
            'engine': 'Draft202012Validator', 'dependencyLock': LOCK, 'dependencyLockBlob': LOCK_BLOB,
            'dependencies': dependencies, 'schemaDocuments': documents, 'mutationProbes': probes,
            'schemaDocumentCount': len(documents), 'rejectedMutationCount': len(probes),
            'inputSha256': observed, 'structuralReview': structural,
            'rightsStatus': 'UNKNOWN', 'expertApproval': 'HOLD', 'officialMappingApproval': 'HOLD',
            'publicationDecision': 'HOLD', 'canonicalWrites': 0, 'publishable': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        result, code = validate(args.root), 0
    except Exception as exc:
        result, code = {'status': 'FAIL', 'errorType': type(exc).__name__, 'error': str(exc), 'publishable': False}, 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return code


if __name__ == '__main__':
    raise SystemExit(main())
