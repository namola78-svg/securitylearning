"""Compare original teaching tables with shared examples; no application integration."""
from pathlib import Path
from collections import deque
from datetime import datetime
from zoneinfo import ZoneInfo
import argparse
import hashlib
import json
import platform
from structure_examples import TeachingStack, TeachingQueue, TeachingList

ROOT = Path(__file__).resolve().parent


def file_sha(name):
    return hashlib.sha256((ROOT / name).read_bytes()).hexdigest()


def verify():
    source = json.loads((ROOT / 'trace-cases.json').read_text())
    factories = {'stack': TeachingStack, 'queue': TeachingQueue,
                 'list': lambda: TeachingList(['A', 'B', 'A'])}
    methods = {'stack': {'push', 'pop', 'top'},
               'queue': {'enqueue', 'dequeue', 'front'},
               'list': {'get', 'insert', 'removeAt'}}
    records = []
    for case in source['cases']:
        obj = factories[case['caseId']]()
        if obj.snapshot() != case['initialState']:
            raise ValueError('Initial state does not match the teaching table')
        for step in case['steps']:
            if step['operation'] not in methods[case['caseId']]:
                raise ValueError('Unexpected teaching operation')
            before = obj.snapshot()
            result = list(getattr(obj, step['operation'])(*step['arguments']))
            after = obj.snapshot()
            returned = result == step['expectedReturn']
            retained = after == step['expectedState']
            records.append({'caseId': case['caseId'], 'candidateId': case['candidateId'],
                            'step': step['step'], 'operation': step['sourceOperation'],
                            'before': before, 'actualReturn': result, 'actualState': after,
                            'expectedReturn': step['expectedReturn'],
                            'expectedState': step['expectedState'],
                            'returnMatches': returned, 'stateMatches': retained,
                            'passed': returned and retained})
    # Independent API contrasts. These are original examples, not copied docs examples.
    bounded = deque(['A', 'B'], maxlen=2)
    bounded_return = bounded.append('C')
    large = ['A', 'B']
    large_return = large.insert(99, 'Z')
    negative_values = ['A', 'B']
    negative = negative_values[-1]
    duplicate = ['A', 'B', 'A']
    remove_return = duplicate.remove('A')
    contrasts = [
        {'id': 'native_bounded_deque_discards_opposite_end',
         'actualReturn': bounded_return, 'actualState': list(bounded),
         'expectedReturn': None, 'expectedState': ['B', 'C']},
        {'id': 'native_list_large_insert_appends',
         'actualReturn': large_return, 'actualState': large,
         'expectedReturn': None, 'expectedState': ['A', 'B', 'Z']},
        {'id': 'native_list_accepts_negative_index',
         'actualReturn': negative, 'actualState': list(negative_values),
         'expectedReturn': 'B', 'expectedState': ['A', 'B']},
        {'id': 'native_remove_value_removes_first_match',
         'actualReturn': remove_return, 'actualState': duplicate,
         'expectedReturn': None, 'expectedState': ['B', 'A']},
    ]
    for contrast in contrasts:
        contrast['passed'] = (contrast['actualReturn'] == contrast['expectedReturn']
                              and contrast['actualState'] == contrast['expectedState'])
    passed = (len(records) == 37 and len(contrasts) == 4
              and all(r['passed'] for r in records + contrasts))
    return {'format': 'securitylearning.editorial-execution-receipt', 'formatRevision': 1,
            'status': 'PASS' if passed else 'FAIL',
            'executedAt': datetime.now(ZoneInfo('Asia/Seoul')).isoformat(),
            'timeZone': 'Asia/Seoul', 'pythonVersion': platform.python_version(),
            'scope': 'SINGLE_THREADED_SYNTHETIC_STRUCTURE_TRACES_AND_FOUR_NATIVE_CONTRASTS',
            'sourceAtCapture': source['source'],
            'filesSha256': {n: file_sha(n) for n in
                            ['structure_examples.py', 'trace-cases.json',
                             'verify_structure_examples.py']},
            'traceStepChecks': len(records), 'nativeContrastChecks': len(contrasts),
            'checkCount': len(records) + len(contrasts),
            'records': records, 'nativeContrasts': contrasts,
            'sourceHistoricalRecordReusedAsCurrent': False,
            'priorExercisesExecuted': False, 'learnerEvidenceWrites': 0,
            'canonicalWrites': 0, 'expertReview': 'HOLD', 'rightsStatus': 'UNKNOWN',
            'publicationDecision': 'HOLD', 'publishable': False,
            'limits': ['New original traces only; prior EX1 and historical runs not rerun',
                       'No concurrency, memory layout, performance benchmark, networking, service delivery or production test',
                       'Reading stored undo records does not implement editor undo/redo',
                       'No learner competence, official exam alignment or rights approval']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='Optional receipt path; otherwise print only')
    args = parser.parse_args()
    result = verify()
    text = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
    if args.output:
        args.output.write_text(text)
        print(json.dumps({k: result[k] for k in
                          ['status', 'pythonVersion', 'traceStepChecks',
                           'nativeContrastChecks', 'checkCount']}))
    else:
        print(text, end='')
    raise SystemExit(0 if result['status'] == 'PASS' else 1)
