"""Recalculate synthetic teaching numbers; never connects to a database."""
from pathlib import Path
from decimal import Decimal
from statistics import median
from datetime import datetime
from zoneinfo import ZoneInfo
import argparse
import hashlib
import json
import platform

ROOT = Path(__file__).resolve().parent


def same_basis_ratio(actual, estimate):
    """A zero estimate has no finite ratio in this teaching record."""
    if Decimal(estimate) == 0:
        return None
    return Decimal(actual) / Decimal(estimate)


def synthetic_time_sample(node):
    """An unexecuted synthetic node is not a zero-time measurement."""
    if node['loops'] == 0 or node['syntheticMeanTotalMs'] is None:
        return None
    return Decimal(node['syntheticMeanTotalMs'])


def json_value(value):
    return str(value) if isinstance(value, Decimal) else value


def verify():
    fixture_path = ROOT / 'synthetic-nodes.json'
    data = json.loads(fixture_path.read_text())
    nodes = {n['id']: n for n in data['nodes']}
    parent, outer, inner = (nodes[n] for n in ['P1', 'P2', 'P3'])
    inner_rows = Decimal(inner['syntheticMeanActualRowsPerExecution'])
    accumulated_ms = Decimal(inner['syntheticMeanTotalMs']) * inner['loops']
    parent_ms = Decimal(parent['syntheticMeanTotalMs'])
    all_node_sum = parent_ms + Decimal(outer['syntheticMeanTotalMs']) + accumulated_ms
    buffers = data['buffers']
    median_a = median(Decimal(v) for v in data['repetitionsMs']['A'])
    median_b = median(Decimal(v) for v in data['repetitionsMs']['B'])
    decrease = (median_a - median_b) / median_a * 100
    zero = data['boundaries']['zeroEstimate']
    # These computations check this fixture. They do not establish a database
    # execution, a general join cardinality law, inclusive timing semantics,
    # an invariant buffer identity, or statistical significance.
    values = {
        'inner_accumulated_rows': inner_rows * inner['loops'],
        'inner_accumulated_ms': accumulated_ms,
        'inner_same_basis_actual_to_estimate': same_basis_ratio(
            inner['syntheticMeanActualRowsPerExecution'], inner['estimatedRowsPerExecution']),
        'parent_actual_to_estimate': same_basis_ratio(
            parent['syntheticMeanActualRowsPerExecution'], parent['estimatedRowsPerExecution']),
        'simple_join_cardinality': Decimal(outer['syntheticMeanActualRowsPerExecution']) * inner_rows,
        'inclusive_parent_ms_is_not_all_node_sum': parent_ms != all_node_sum,
        'parent_shared_hit_matches_children_in_this_fixture': buffers['P2']['sharedHit'] + buffers['P3']['sharedHit'],
        'parent_shared_read_matches_children_in_this_fixture': buffers['P2']['sharedRead'] + buffers['P3']['sharedRead'],
        'synthetic_A_median_ms': median_a,
        'synthetic_B_median_ms': median_b,
        'synthetic_relative_median_decrease_percent': decrease,
        'not_executed_is_not_zero_time_sample': synthetic_time_sample(data['boundaries']['P0']) is None,
        'zero_estimate_ratio_not_computed': same_basis_ratio(
            zero['syntheticMeanActualRowsPerExecution'], zero['estimatedRowsPerExecution']),
    }
    parent_relations = {
        'parent_shared_hit_matches_children_in_this_fixture':
            values['parent_shared_hit_matches_children_in_this_fixture'] == buffers['P1']['sharedHit'],
        'parent_shared_read_matches_children_in_this_fixture':
            values['parent_shared_read_matches_children_in_this_fixture'] == buffers['P1']['sharedRead'],
    }
    expected = data['expectedArithmetic']
    if len(expected) != 13 or len({e['name'] for e in expected}) != 13:
        raise ValueError('Expected exactly thirteen distinct source arithmetic checks')
    if set(values) != {e['name'] for e in expected}:
        raise ValueError('Unknown or missing source arithmetic check')
    records = []
    for item in expected:
        actual = json_value(values[item['name']])
        records.append({'name': item['name'], 'actual': actual, 'expected': item['expected'],
                        'passed': (type(actual) is type(item['expected']) and actual == item['expected']
                                   and parent_relations.get(item['name'], True))})
    return {'format': 'securitylearning.editorial-execution-receipt', 'formatRevision': 1,
            'status': 'PASS' if all(r['passed'] for r in records) else 'FAIL',
            'executedAt': datetime.now(ZoneInfo('Asia/Seoul')).isoformat(), 'timeZone': 'Asia/Seoul',
            'pythonVersion': platform.python_version(),
            'scope': 'SYNTHETIC_ARITHMETIC_ONLY_NO_DATABASE_EXECUTION',
            'sourceAtCapture': data['source'],
            'filesSha256': {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                            for name in ['synthetic-nodes.json', 'verify_synthetic_query.py']},
            'checkCount': len(records), 'checks': records,
            'sourceHistoricalPassedFlagsReused': False,
            'postgresqlExecuted': False, 'postgresParserExecuted': False,
            'performanceMeasured': False, 'previousExamplesRerun': False,
            'statisticalSignificanceEvaluated': False, 'causalAttributionVerified': False,
            'canonicalWrites': 0, 'learnerEvidenceWrites': 0,
            'expertReview': 'HOLD', 'rightsStatus': 'UNKNOWN',
            'publicationDecision': 'HOLD', 'publishable': False,
            'limits': ['Not PostgreSQL EXPLAIN output or measured latency/buffers/rows',
                       'Synthetic assumptions do not establish general timing/cardinality/buffer laws',
                       'A smaller synthetic median does not establish real improvement or statistical significance',
                       'No original SQL/plan examples, runtime permissions, production workload or learner assessment executed']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='Optional receipt path; otherwise print only')
    args = parser.parse_args()
    result = verify()
    text = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
    if args.output:
        args.output.write_text(text)
        print(json.dumps({k: result[k] for k in ['status', 'pythonVersion', 'scope', 'checkCount']}))
    else:
        print(text, end='')
    raise SystemExit(0 if result['status'] == 'PASS' else 1)
