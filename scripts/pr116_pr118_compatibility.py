"""Two frozen review profiles over shared, unchanged editorial content.

This additive candidate never refreshes PR118 pins or executes teaching code.
The direct overlay must keep failing PR118 transport checks. A distinct audit
validates that overlay's graphs, handoffs, schemas and PR116 regressions.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

DIRECTORY = Path('content/reviews/pr116-pr118-compatibility-20261025')
MANIFEST_SHA = '850b01800e3c6bbdd9e696bec785848d789445c2961ed0f917cfea98ae756422'
HEADS = ('6d436e3ad66e4688994bd555a11539530c5c7296',
         '6b812ebdbf06aae3fc9e3fce83417ef30d0893af',
         '4a318997ec755196e2559e8ae6bc1ed1195d39ee')


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def local(root, name):
    path = Path(name)
    require(not path.is_absolute() and '..' not in path.parts, 'UNSAFE_PATH')
    result = root / path
    require(all(not p.is_symlink() for p in [result, *result.parents]), 'SYMLINK_FORBIDDEN')
    result.resolve().relative_to(root.resolve())
    return result


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def verify_record(path, rec):
    raw = path.read_bytes()
    blob = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    require(sha(raw) == rec['sha256'] and blob == rec['gitBlobSha'], 'COMPATIBILITY_INPUT_CHANGED:' + rec['path'])
    return raw


def inspect_inputs(root):
    raw = local(root, DIRECTORY / 'inputs.json').read_bytes()
    require(sha(raw) == MANIFEST_SHA, 'COMPATIBILITY_MANIFEST_CHANGED')
    m = json.loads(raw)
    require((m['basePr118Head'], m['requestedPr116Head'], m['currentPr116Head']) == HEADS, 'SOURCE_HEAD_CHANGED')
    require(len(m['baselineFiles']) == 166 and set(m['profiles']) == {'requested', 'current'}, 'PROFILE_COVERAGE')
    for label, records in [('baseline', m['baselineFiles']), *m['profiles'].items()]:
        require(len({r['path'] for r in records}) == len(records), 'DUPLICATE_PIN')
        if label != 'baseline':
            require(len(records) == {'requested': 13, 'current': 22}[label], 'UPSTREAM_COVERAGE')
        for rec in records:
            path = rec['path'] if label == 'baseline' else DIRECTORY / 'upstream' / label / rec['path']
            verify_record(local(root, path), rec)
    return m


WORKER = r'''
import copy,json,sys
from pathlib import Path
root=Path.cwd();sys.path.insert(0,str(root/'scripts'))
import four_package_ontology_review as four
import four_package_schema_review as schemas
import five_package_extension as five
import five_package_schema_followup as handoff
from jsonschema import Draft202012Validator
from referencing import Registry
def require(ok,code):
 if not ok:raise ValueError(code)
graph=four.run(root);new=five.extension(root)
require(new==five.read(root,five.DIRECTORY/'extension-audit.json'),'COMBINED_GRAPH_DRIFT')
require(five.navigation(root)==five.read(root,five.NAV),'COMBINED_NAVIGATION_DRIFT')
require(five.page(five.navigation(root))==five.local(root,str(five.PAGE)).read_text(),'COMBINED_PAGE_DRIFT')
data=five.read(root,'content/reviews/four-package-ontology-20261025/semantic-review.json')
require(four.render_handoff(data)==five.local(root,str(handoff.FOUR_HANDOFF)).read_text(),'FOUR_HANDOFF_DRIFT')
require(handoff.render_handoff(data)==four.render_handoff(data),'EXTRACTED_RENDERER_DRIFT')
require(handoff.render_new_handoff(root)==five.local(root,str(handoff.HANDOFF)).read_text(),'FIFTH_HANDOFF_DRIFT')
inherited=schemas.validate(root);docs=list(inherited['schemaDocuments']);probes=list(inherited['mutationProbes'])
schema=five.read(root,five.NEW/'package.schema.json');schemas.local_references_only(schema);Draft202012Validator.check_schema(schema)
def deny(uri):raise ValueError('EXTERNAL_SCHEMA_RETRIEVAL:'+str(uri))
for path,kind in [(five.NEW/'learning-package.json','package'),(five.NEW/'practice.ko.json','practice'),(five.STATUS,'programmeStatus')]:
 data=five.read(root,path);validator=Draft202012Validator({**schema,'$ref':'#/$defs/'+kind},registry=Registry(retrieve=deny))
 require(not list(validator.iter_errors(data)),'FIFTH_SCHEMA_INVALID:'+str(path));docs.append({'path':str(path),'status':'PASS'})
 mutations=[('missing-rights',lambda d:d.pop('rightsStatus')),('publication-escalation',lambda d:d.update(publishable=True))]
 if kind=='package':mutations += [('invented-canonical-id',lambda d:d['entities'][0].update(canonicalId='concept:invented')),('copied-official-mapping',lambda d:d.update(officialMappings=[{'copiedFrom':'M11'}]))]
 for label,change in mutations:
  mutated=copy.deepcopy(data);change(mutated);require(list(validator.iter_errors(mutated)),'ESCALATION_ACCEPTED:'+label)
  probes.append({'path':str(path),'mutation':label,'status':'REJECTED_AS_EXPECTED'})
require(len(docs)==11 and len(probes)==32,'SCHEMA_COVERAGE')
print(json.dumps({'status':'PASS','scope':'NEW_COMBINED_INPUT_REVIEW_ONLY_NOT_LEGACY_PR118_PASS','entities':new['totals']['entities'],'internalRelations':new['totals']['internalRelations'],'schemaDocuments':docs,'rejectedMutations':probes,'fourHandoff':29,'fifthContextHandoff':4,'dependencies':inherited['dependencies'],'canonicalWrites':0,'learnerEvidenceWrites':0,'rightsStatus':'UNKNOWN','expertApproval':'HOLD','publicationDecision':'HOLD','publishable':False},ensure_ascii=False,indent=2))
'''


def execute(root, output, label, args, expected_error=None):
    env = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'}
    p = subprocess.run([sys.executable, *args], cwd=root, env=env, text=True, capture_output=True, timeout=180)
    (output / (label + '.stdout')).write_text(p.stdout)
    (output / (label + '.stderr')).write_text(p.stderr)
    if expected_error:
        require(p.returncode == 1 and expected_error in p.stdout, 'EXPECTED_FIXED_INPUT_REJECTION_MISSING:' + label)
        return {'label': label, 'exitCode': p.returncode, 'status': 'EXPECTED_INCOMPATIBILITY', 'expectedError': expected_error}
    require(p.returncode == 0, 'CHECK_FAILED:' + label + ':' + p.stderr[-500:] + p.stdout[-500:])
    record = {'label': label, 'exitCode': 0, 'status': 'PASS'}
    match = re.search(r'Ran (\d+) tests?', p.stderr)
    if match:
        require('skipped=' not in p.stderr, 'UNEXPECTED_SKIP:' + label)
        record['tests'] = int(match.group(1))
    return record


def run(root, output):
    root = root.resolve(); output = output.resolve()
    m = inspect_inputs(root)
    protected = [local(root, r['path']) for r in m['baselineFiles']]
    protected += [local(root, DIRECTORY)]
    require(all(output != p and p not in output.parents for p in protected), 'OUTPUT_OVERLAPS_INPUT')
    output.mkdir(parents=True, exist_ok=True)
    results = {}
    with tempfile.TemporaryDirectory(prefix='securitylearning-compat-') as temporary:
        base = Path(temporary) / 'baseline'; base.mkdir()
        for rec in m['baselineFiles']:
            target = local(base, rec['path']); target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(verify_record(local(root, rec['path']), rec))
        commands = [
            ('extension', ['scripts/five_package_extension.py']),
            ('schema', ['scripts/five_package_schema_followup.py']),
        ]
        suites = ['five_package_schema_followup', 'four_package_schema_review', 'five_package_extension',
                  'four_package_review', 'handbook_programme_bridge_integrity', 'ontology_validation']
        checks = [execute(base, output, 'baseline-' + label, args) for label, args in commands]
        checks += [execute(base, output, 'baseline-test-' + suite, ['-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_' + suite + '.py', '-v']) for suite in suites]
        require(sum(c.get('tests', 0) for c in checks) == 124, 'BASELINE_TEST_COVERAGE')
        results['baseline118'] = checks
        for label, records in m['profiles'].items():
            union = Path(temporary) / label; shutil.copytree(base, union)
            for rec in records:
                dest = local(union, rec['path']); dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(verify_record(local(root, DIRECTORY / 'upstream' / label / rec['path']), rec))
            # These are deliberate incompatibility observations, never legacy PASS.
            checks = [execute(union, output, label + '-legacy-extension', ['scripts/five_package_extension.py'], 'EXTENSION_INPUT_CHANGED:'),
                      execute(union, output, label + '-legacy-schema', ['scripts/five_package_schema_followup.py'], 'FOLLOWUP_INPUT_CHANGED:')]
            checks.append(execute(union, output, label + '-combined', ['-c', WORKER]))
            for script in ['four_package_ontology_review', 'four_package_schema_review'] + (['four_package_source_chain'] if label == 'current' else []):
                checks.append(execute(union, output, label + '-' + script, ['scripts/' + script + '.py']))
            for suite in ['four_package_review', 'four_package_schema_review', 'ontology_validation'] + (['four_package_source_chain'] if label == 'current' else []):
                checks.append(execute(union, output, label + '-test-' + suite, ['-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_' + suite + '.py', '-v']))
            require(sum(c.get('tests', 0) for c in checks) == {'requested': 76, 'current': 98}[label], 'UPSTREAM_TEST_COVERAGE')
            results[label + 'Combined'] = checks
    inspect_inputs(root)
    result = {'localReviewStatus': 'PASS', 'directOverlayLegacy118': 'INCOMPATIBLE_FIXED_INPUTS',
              'remoteCI': 'WORKFLOW_STEP_RUNNING_FINAL_STATUS_UNVERIFIED' if os.environ.get('GITHUB_ACTIONS') == 'true' else 'NOT_RUN',
              'validationDecision': 'VALIDATION_HOLD', 'profiles': results,
              'rawSourceChecks': {'handbook': 'NOT_PROVIDED', 'catalogDrafts': 'NOT_PROVIDED', 'catalogWorksheet': 'NOT_PROVIDED'},
              'originalPinsRefreshed': 0, 'teachingExecutions': 0, 'canonicalWrites': 0, 'learnerEvidenceWrites': 0,
              'rightsStatus': 'UNKNOWN', 'expertApproval': 'HOLD', 'publicationDecision': 'HOLD', 'publishable': False}
    (output / 'summary.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        result = run(args.root, args.output); code = 0
    except Exception as error:
        result = {'localReviewStatus': 'FAIL', 'error': str(error), 'remoteCI': 'NOT_RUN',
                  'validationDecision': 'VALIDATION_HOLD', 'publishable': False}; code = 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return code


if __name__ == '__main__':
    raise SystemExit(main())
