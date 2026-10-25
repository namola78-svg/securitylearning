"""TD07 synthetic metadata contract only. No file bytes or upload authorization."""


def validate_metadata(extension, size):
    """Return metadata scope only; do not coerce, parse files, or grant upload access."""
    if not isinstance(extension, str) or extension != '.pdf':
        reason = 'EXTENSION'
    elif type(size) is not int:
        reason = 'SIZE_TYPE'
    elif not 1 <= size <= 1048576:
        reason = 'SIZE_RANGE'
    else:
        reason = 'METADATA_ALLOW'
    return {
        'metadataDecision': 'ALLOW' if reason == 'METADATA_ALLOW' else 'REJECT',
        'reason': reason,
        'fileContentSafety': 'NOT_EVALUATED',
        'uploadAuthorization': 'NOT_EVALUATED',
    }
