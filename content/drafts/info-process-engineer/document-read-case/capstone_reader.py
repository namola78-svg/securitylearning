"""Educational composition only; caller supplies a trusted identity and dependencies.

No HTTP/authentication, concurrency guarantee, production DB or rendering layer.
"""
import re

PERMISSION_SQL = """SELECT d.document_id
FROM document AS d
JOIN enrollment AS e ON e.offering_id = d.offering_id
JOIN document_grant AS g
 ON g.document_id = d.document_id AND g.learner_id = e.learner_id
WHERE d.document_id = ? AND e.learner_id = ?
 AND e.status = 'ACTIVE' AND g.allowed = 1"""

def read_material(payload, trusted_learner, connection, body_lookup):
    def failure(code):
        return {'ok': False, 'code': code}
    if type(payload) is not dict or set(payload) != {'document_id'}:
        return failure('BAD_INPUT')
    document_id = payload['document_id']
    if type(document_id) is not str or len(document_id) != 8:
        return failure('BAD_INPUT')
    if re.fullmatch(r'DOC-[0-9]{4}', document_id) is None:
        return failure('BAD_INPUT')
    if type(trusted_learner) is not str or not trusted_learner:
        return failure('NO_SUBJECT')
    try:
        matches = connection.execute(
            PERMISSION_SQL, (document_id, trusted_learner)
        ).fetchall()
    except Exception:
        return failure('SERVICE_ERROR')
    if len(matches) != 1:
        return failure('NOT_AVAILABLE')
    try:
        body = body_lookup(document_id)
    except Exception:
        return failure('SERVICE_ERROR')
    if type(body) is not str:
        return failure('SERVICE_ERROR')
    return {'ok': True, 'code': 'OK', 'body': body}
