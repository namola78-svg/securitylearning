"""Standalone teaching model. Not a server, authentication implementation or original TA07 execution."""
from __future__ import annotations


def read_document(session_user, doc_id, owners, reviewers, bodies, *, claims=None,
                  policy_unavailable=False):
    """Trusted session/policy inputs are fixtures. Caller claims never grant access.

    Calls are serial. No atomicity across policy/body lookup is claimed.
    Denials and policy errors must not load a body.
    """
    trace = {'policyLookups': 0, 'bodyLoads': 0}

    def result(code, content=None):
        reply = {'code': code}
        if code == 'ALLOW':
            reply['content'] = content
        return {'response': reply, 'trace': trace}

    if session_user is None:
        return result('UNAUTHENTICATED')
    trace['policyLookups'] += 1
    try:
        if policy_unavailable:
            raise RuntimeError('synthetic policy unavailable')
        owner = owners.get(doc_id)
        current_reviewers = reviewers.get(doc_id, set())
    except Exception:
        return result('POLICY_ERROR')
    if owner is None or not (session_user == owner or session_user in current_reviewers):
        return result('DENY')
    trace['bodyLoads'] += 1
    return result('ALLOW', bodies[doc_id])


def authentication_only_model(session_user, doc_id, bodies):
    """Intentionally faulty negative control. Never use as an application implementation."""
    if session_user is None:
        return {'response': {'code': 'UNAUTHENTICATED'}, 'trace': {'bodyLoads': 0}}
    return {'response': {'code': 'ALLOW', 'content': bodies[doc_id]},
            'trace': {'bodyLoads': 1}}
