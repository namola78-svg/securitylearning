"""Original source examples: Python sets and SELECT statements in SQLite memory only."""
from pathlib import Path
from itertools import product
from datetime import datetime
from zoneinfo import ZoneInfo
import argparse
import hashlib
import json
import platform
import re
import sqlite3

ROOT = Path(__file__).resolve().parent


def verify():
    data = json.loads((ROOT / 'relation-sql-cases.json').read_text())
    inputs = data['setInputs']
    relation = {tuple(row) for row in inputs['relation']}
    titles = {tuple(row) for row in inputs['courseTitles']}
    def display(rows):
        return [list(row) for row in sorted(rows)]
    def in_domains(row):
        return len(row) == 2 and row[0] in inputs['students'] and row[1] in inputs['courses']
    values = {
        'S1': len(next(iter(relation))), 'S2': len(relation),
        'S3': display({(row[1],) for row in relation}),
        'S4': display({row for row in relation if row[1] == 'A'}),
        'S5': display({(*row, state) for row, state in product(relation, inputs['states'])}),
        'S6': display({(student, course, title) for student, course in relation
                       for key, title in titles if course == key}),
        'S7': in_domains(inputs['repositoryCounterexamples']['S7']),
        'S8': in_domains(inputs['repositoryCounterexamples']['S8']),
    }
    records = [{'id': key, 'engine': 'PYTHON_SET', 'actual': value,
                'expected': data['setExpected'][key], 'passed': value == data['setExpected'][key]}
               for key, value in values.items()]
    script = (ROOT / 'relation-comparison.sql').read_text()
    parts = list(re.finditer(r'^-- (Q\d+) ([^\n]+)\n(.*?)(?=^-- Q\d+ |\Z)', script, re.M | re.S))
    if len(parts) != 12 or [m[1] for m in parts] != [q['id'] for q in data['queries']]:
        raise ValueError('The source SQL must contain the twelve named teaching SELECTs')
    connection = sqlite3.connect(':memory:')
    try:
        for part, case in zip(parts, data['queries']):
            sql = part[3].strip()
            if sql != case['sql'] or not sql.startswith(('WITH ', 'SELECT ')):
                raise ValueError('SQL file and case transcription differ')
            actual = [list(row) for row in connection.execute(sql).fetchall()]
            records.append({'id': case['id'], 'engine': 'SQLITE', 'sql': sql,
                            'actual': actual, 'expected': case['expectedRows'],
                            'passed': actual == case['expectedRows']})
    finally:
        connection.close()
    return {'format': 'securitylearning.editorial-execution-receipt', 'formatRevision': 1,
            'status': 'PASS' if len(records) == 20 and all(r['passed'] for r in records) else 'FAIL',
            'executedAt': datetime.now(ZoneInfo('Asia/Seoul')).isoformat(), 'timeZone': 'Asia/Seoul',
            'pythonVersion': platform.python_version(), 'sqliteVersion': sqlite3.sqlite_version,
            'scope': 'EIGHT_EXPLICIT_SET_CASES_AND_TWELVE_SQLITE_MEMORY_SELECTS',
            'sourceAtCapture': data['source'], 'setCheckCount': 8, 'sqliteStatementCount': 12,
            'checkCount': len(records), 'records': records,
            'filesSha256': {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                            for name in ['relation-sql-cases.json', 'relation-comparison.sql', 'verify_relation_cases.py']},
            'sourceHistoricalPassedFlagsReused': False, 'previousExamplesRerun': False,
            'postgresqlExecuted': False, 'productionDataUsed': False, 'persistentDatabaseCreated': False,
            'canonicalWrites': 0, 'learnerEvidenceWrites': 0, 'expertReview': 'HOLD',
            'rightsStatus': 'UNKNOWN', 'publicationDecision': 'HOLD', 'publishable': False,
            'limits': ['Explicit finite examples, not a general proof of relational theory or all DBMS behavior',
                       'Set display sorting is presentation only, not relation ordering',
                       'S7/S8 repository counterexample inputs are explicit; original unseen harness identity is not claimed',
                       'SQLite NULL/boolean representations are not PostgreSQL output; PostgreSQL was not executed']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = verify()
    text = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
    if args.output:
        args.output.write_text(text)
        print(json.dumps({k: result[k] for k in ['status', 'setCheckCount', 'sqliteStatementCount', 'checkCount', 'sqliteVersion']}))
    else:
        print(text, end='')
    raise SystemExit(0 if result['status'] == 'PASS' else 1)
