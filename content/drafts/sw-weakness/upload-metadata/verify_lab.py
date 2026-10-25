"""Run TD07 synthetic cases, print receipt, leave source and saved receipt unchanged."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import platform
from model import validate_metadata


def run():
    folder = Path(__file__).resolve().parent
    spec = json.loads((folder / 'lab-cases.json').read_text())
    observations = []
    for case in spec['cases']:
        result = validate_metadata(case['extension'], case['size'])
        expected = {
            'metadataDecision': case['expectedDecision'],
            'reason': case['expectedReason'],
            'fileContentSafety': 'NOT_EVALUATED',
            'uploadAuthorization': 'NOT_EVALUATED',
        }
        if result != expected:
            raise ValueError('CASE_MISMATCH:' + case['code'])
        observations.append({'code': case['code'], 'input': {'extension': case['extension'], 'size': case['size']},
                             'observed': result, 'status': 'PASS'})
    # Deliberately faulty educational controls. These are NOT deployed code or real exploits.
    mutants = {
        'isinstance_int_accepts_bool': lambda e, s: e == '.pdf' and isinstance(s, int) and 1 <= s <= 1048576,
        'coerces_string': lambda e, s: e == '.pdf' and 1 <= int(s) <= 1048576,
        'excludes_upper_boundary': lambda e, s: e == '.pdf' and type(s) is int and 1 <= s < 1048576,
        'casefolds_extension': lambda e, s: isinstance(e, str) and e.lower() == '.pdf' and type(s) is int and 1 <= s <= 1048576,
    }
    controls = []
    for name, mutant in mutants.items():
        killed = []
        for case in spec['cases']:
            try:
                allowed = mutant(case['extension'], case['size'])
            except (TypeError, ValueError, OverflowError):
                allowed = False
            if allowed != (case['expectedDecision'] == 'ALLOW'):
                killed.append(case['code'])
        if not killed:
            raise ValueError('MUTANT_SURVIVED:' + name)
        controls.append({'mutant': name, 'mismatchCases': killed, 'status': 'DETECTED'})
    return {
        'format': 'securitylearning.sw-td07-synthetic-execution',
        'formatRevision': 1,
        'status': 'PASS',
        'scope': 'SYNTHETIC_METADATA_ONLY',
        'python': platform.python_version(),
        'inputSha256': {name: hashlib.sha256((folder / name).read_bytes()).hexdigest()
                        for name in ['model.py', 'verify_lab.py', 'lab-cases.json']},
        'originalCaseExecutionState': 'AUTHOR_EXPECTATION_NOT_EXECUTED',
        'originalLessonExecution': 'NOT_RUN',
        'newSyntheticExecution': 'EXECUTED',
        'originalContractCaseCount': 4,
        'additionalCaseCount': len(observations) - 4,
        'observations': observations,
        'negativeControls': controls,
        'actualUpload': 'NOT_RUN',
        'actualFileContentSafety': 'NOT_RUN',
        'actualUploadAuthorization': 'NOT_RUN',
        'learnerState': 'NOT_OBSERVED',
        'canonicalWrites': 0,
        'learnerEvidenceWrites': 0,
        'publishable': False,
    }


if __name__ == '__main__':
    print(json.dumps(run(), ensure_ascii=False, indent=2))
