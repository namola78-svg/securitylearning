"""Recheck the six authored cases with the preserved independent one-unit oracle."""
from fractions import Fraction
import json
from pathlib import Path
import platform
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tests'))
from test_scheduling_basics import tick_oracle


def run():
    cases = json.loads((ROOT / 'content/drafts/info-process-industrial-engineer/scheduling-basics/model-cases.json').read_text())
    results = []
    for c in cases['cases']:
        timeline = tick_oracle(c['jobs'], c['policy'], c['quantum'])
        assert timeline == c['expected']['timeline'], c['code'] + ':TIMELINE_MISMATCH'
        metrics = []
        for j in c['jobs']:
            slices = [s for s in timeline if s['job'] == j['job']]
            first, completed = slices[0]['start'], slices[-1]['end']
            assert sum(s['end'] - s['start'] for s in slices) == j['burst']
            metrics.append({**j, 'firstStart': first, 'completion': completed,
                'turnaround': completed - j['arrival'],
                'waiting': completed - j['arrival'] - j['burst'],
                'response': first - j['arrival']})
        means = {k: str(Fraction(sum(m[k] for m in metrics), len(metrics)))
                 for k in ['turnaround', 'waiting', 'response']}
        assert metrics == c['expected']['metrics'] and means == c['expected']['means'], c['code'] + ':METRIC_MISMATCH'
        results.append({'code': c['code'], 'status': 'PASS', 'timeline': timeline,
                        'metrics': metrics, 'means': means})
    return {'status': 'PASS', 'python': platform.python_version(), 'authoredCases': len(results),
            'scope': 'SIX_EXISTING_AUTHORED_TIMETABLES_RECHECKED_NOT_NEW_CASES_OR_OS_MEASUREMENT',
            'method': 'Preserved independent one-unit tick oracle; metrics recalculated from its intervals',
            'results': results, 'kernelSchedulerObserved': False, 'publishable': False}


if __name__ == '__main__':
    print(json.dumps(run(), ensure_ascii=False, indent=2))
