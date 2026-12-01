"""Independent offline full-engine check, separate from the approved validator."""
import hashlib, importlib.metadata, json, sys
from pathlib import Path
from jsonschema import Draft202012Validator
from referencing import Registry

ROOT = Path(__file__).resolve().parent
REPO = ROOT / 'repo'
sys.path.insert(0, str(REPO / 'scripts'))
from content_integrity import strict_json

schema_path = REPO / 'content/validation/editorial-integrity.schema.json'
schema = strict_json(schema_path)
def forbid_remote(uri): raise RuntimeError('REMOTE_SCHEMA_RETRIEVAL_FORBIDDEN: ' + uri)
registry = Registry(retrieve=forbid_remote)
Draft202012Validator.check_schema(schema)
validators = {k: Draft202012Validator({**schema, '$ref': '#/$defs/' + k}, registry=registry)
              for k in ('module', 'practice', 'snapshot')}
rows, errors = [], []
for module_path in sorted((REPO / 'content/drafts').glob('**/module.json')):
    module = strict_json(module_path)
    targets = [('module', module_path), ('practice', module_path.parent / module['files']['practice'])]
    targets.extend(('snapshot', p) for p in sorted(module_path.parent.glob('source.snapshot*.json')))
    for kind, p in targets:
        assert p.resolve().is_relative_to((REPO / 'content').resolve())
        raw = p.read_bytes()
        current = sorted(validators[kind].iter_errors(strict_json(p)), key=lambda e: str(e.path))
        row = {'path': p.relative_to(REPO).as_posix(), 'kind': kind,
               'sha256': hashlib.sha256(raw).hexdigest(), 'errors': len(current)}
        rows.append(row)
        errors.extend({'path': row['path'], 'instancePath': list(e.absolute_path),
                       'schemaPath': list(e.absolute_schema_path), 'message': e.message} for e in current)
report = {'status': 'PASS' if not errors else 'FAIL', 'scope': 'FULL_ENGINE_STRUCTURAL_VALIDATION_ONLY',
    'engine': 'jsonschema', 'version': importlib.metadata.version('jsonschema'),
    'enginePath': str(Path(sys.modules['jsonschema'].__file__).resolve()),
    'engineFileSha256': hashlib.sha256(Path(sys.modules['jsonschema'].__file__).read_bytes()).hexdigest(),
    'schemaSha256': hashlib.sha256(schema_path.read_bytes()).hexdigest(),
    'networkRetrieval': 'DENIED', 'records': rows, 'errors': errors,
    'rights': 'UNKNOWN', 'expertApproval': 'HOLD', 'canonicalApproval': 'HOLD', 'publication': 'HOLD'}
print(json.dumps(report, ensure_ascii=True, indent=2))
raise SystemExit(0 if not errors else 1)
