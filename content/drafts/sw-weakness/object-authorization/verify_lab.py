"""Execute only the isolated in-memory TA07 teaching model; emit actual observations."""
from __future__ import annotations
import copy
import hashlib
import json
from pathlib import Path
import platform
from model import read_document, authentication_only_model

HERE = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run(base=HERE):
    base = Path(base)
    files = ['model.py', 'verify_lab.py', 'lab-cases.json']
    pins = {p: hashlib.sha256((base / p).read_bytes()).hexdigest() for p in files}
    cases = json.loads((base / 'lab-cases.json').read_text())
    require(cases['scope'] == 'SYNTHETIC_MEMORY_ONLY', 'SCOPE')
    owners, bodies = cases['owners'], cases['bodies']
    reviewers = {k: set(v) for k, v in cases['reviewers'].items()}
    require(owners == {'D7': 'owner7', 'D8': 'owner8'}, 'OWNER_FIXTURE')
    require(reviewers == {'D7': {'reviewer7'}, 'D8': set()}, 'REVIEWER_FIXTURE')
    expected = {
        'G1': ('owner7', 'D7', 'ALLOW', 1, 1),
        'G2': ('reviewer7', 'D7', 'ALLOW', 1, 1),
        'G3': ('owner8', 'D7', 'DENY', 1, 0),
        'G4': ('former7', 'D7', 'DENY', 1, 0),
        'A0': (None, 'D7', 'UNAUTHENTICATED', 0, 0),
        'A1': ('owner8', 'D7', 'DENY', 1, 0),
        'A2': ('owner7', 'MISSING', 'DENY', 1, 0),
        'A3': ('owner7', 'D7', 'POLICY_ERROR', 1, 0),
        'A4': ('unassigned', 'D7', 'DENY', 1, 0),
        'A5': ('owner7', 'D7', 'ALLOW', 1, 1),
    }
    require([c['case'] for c in cases['cases']] == list(expected), 'CASE_COVERAGE')
    observations = []
    before = copy.deepcopy(cases)
    for c in cases['cases']:
        user, doc, code, policy, loads = expected[c['case']]
        require((c['sessionUser'], c['docId'], c['expectedCode'], c['expectedPolicyLookups'], c['expectedBodyLoads'])
                == (user, doc, code, policy, loads), 'EXPECTATION_DRIFT:' + c['case'])
        require(c['originalExecutionState'] == ('NOT_RUN' if c['case'].startswith('G') else 'NOT_APPLICABLE'), 'ORIGINAL_STATE')
        require(c.get('policyUnavailable', False) == (c['case'] == 'A3'), 'ERROR_FIXTURE')
        require(c.get('claims') == ({'is_owner': True, 'user_id': 'owner7'} if c['case'] == 'A1' else None), 'CLAIM_FIXTURE')
        observed = read_document(user, doc, owners, reviewers, bodies,
                                 claims=c.get('claims'), policy_unavailable=c.get('policyUnavailable', False))
        reply = {'code': code}
        if code == 'ALLOW':
            reply['content'] = bodies[doc]
        require(observed == {'response': reply, 'trace': {'policyLookups': policy, 'bodyLoads': loads}}, 'MODEL_MISMATCH:' + c['case'])
        observations.append({'case': c['case'], 'expectedCode': code, 'observed': observed,
                             'status': 'PASS', 'scope': 'NEW_SYNTHETIC_MODEL_ONLY',
                             'originalExecutionState': c['originalExecutionState']})
    require(cases == before, 'INPUT_MUTATED')
    # Same principal, document and session across serial requests. Only reviewer membership changes.
    current = copy.deepcopy(reviewers)
    first = read_document('reviewer7', 'D7', owners, current, bodies)
    require(first['response']['code'] == 'ALLOW' and first['trace']['bodyLoads'] == 1, 'BEFORE_REVOKE')
    current['D7'].remove('reviewer7')
    second = read_document('reviewer7', 'D7', owners, current, bodies)
    require(second == {'response': {'code': 'DENY'}, 'trace': {'policyLookups': 1, 'bodyLoads': 0}}, 'AFTER_REVOKE')
    # Removing a reviewer assignment does not revoke the separate owner grant.
    dual = copy.deepcopy(reviewers)
    dual['D7'].add('owner7')
    owner_before = read_document('owner7', 'D7', owners, dual, bodies)
    dual['D7'].remove('owner7')
    owner_after = read_document('owner7', 'D7', owners, dual, bodies)
    require(owner_before['response']['code'] == owner_after['response']['code'] == 'ALLOW', 'OWNER_ROLE_SURVIVES')
    negative = []
    for c in cases['cases'][:4]:
        actual = authentication_only_model(c['sessionUser'], c['docId'], bodies)
        require(actual['response']['code'] == 'ALLOW' and actual['trace']['bodyLoads'] == 1, 'NEGATIVE_CONTROL')
        negative.append({'case': c['case'], 'observed': actual,
                         'violatesObjectPolicy': c['case'] in ['G3', 'G4'],
                         'scope': 'INTENTIONALLY_FAULTY_TEACHING_MODEL_NOT_PRODUCT'})
    for p, sha in pins.items():
        require(hashlib.sha256((base / p).read_bytes()).hexdigest() == sha, 'INPUT_CHANGED')
    return {'status': 'PASS', 'scope': 'SYNTHETIC_MEMORY_ONLY', 'python': platform.python_version(),
            'inputSha256': pins, 'staticCaseCount': len(observations), 'staticObservations': observations,
            'serialRevocation': {'samePrincipal': 'reviewer7', 'sameDocument': 'D7', 'before': first,
                                 'after': second, 'status': 'PASS', 'requestCount': 2},
            'dualRoleRevocation': {'samePrincipal': 'owner7', 'sameDocument': 'D7', 'before': owner_before,
                                  'after': owner_after, 'status': 'PASS', 'requestCount': 2},
            'negativeControl': negative, 'originalTA07ExecutionState': 'NOT_RUN',
            'actualApplicationExploit': 'NOT_RUN', 'actualAuthentication': 'NOT_RUN',
            'concurrencyAndCache': 'NOT_RUN', 'learnerState': 'NOT_OBSERVED',
            'canonicalWrites': 0, 'learnerEvidenceWrites': 0, 'publishable': False}


if __name__ == '__main__':
    try:
        print(json.dumps(run(), ensure_ascii=False, indent=2))
    except Exception as exc:
        print(json.dumps({'status': 'FAIL', 'error': str(exc), 'publishable': False}))
        raise SystemExit(1)
