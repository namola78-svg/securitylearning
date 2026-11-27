"""Original teaching example; caller identity and decision source are preconditions."""
import re


def read_document(payload, trusted_subject, permission_lookup, content_lookup):
    """No HTTP, authentication, database, logging, caching, or atomic revocation."""
    def reject(code):
        return {'ok': False, 'code': code}

    if type(payload) is not dict or set(payload) != {'document_id'}:
        return reject('INVALID_INPUT')
    document_id = payload['document_id']
    if type(document_id) is not str or len(document_id) != 8:
        return reject('INVALID_INPUT')
    if re.fullmatch(r'DOC-[0-9]{4}', document_id) is None:
        return reject('INVALID_INPUT')

    # This value must come from the trusted authentication boundary, not payload.
    if type(trusted_subject) is not str or not trusted_subject:
        return reject('NOT_AVAILABLE')
    try:
        allowed = permission_lookup(trusted_subject, document_id)
    except Exception:
        return reject('SERVICE_ERROR')
    # A missing, malformed, or merely truthy result does not grant access.
    if allowed is not True:
        return reject('NOT_AVAILABLE')

    try:
        content = content_lookup(document_id)
    except Exception:
        return reject('SERVICE_ERROR')
    if type(content) is not str:
        return reject('SERVICE_ERROR')
    return {'ok': True, 'code': 'CONTENT', 'content': content}
