"""Reconstructed educational harness; SQLite :memory: and synthetic dependencies only."""
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import argparse
import copy
import hashlib
import json
import platform
import sqlite3
from capstone_reader import read_material

ROOT = Path(__file__).resolve().parent


def setup():
    connection = sqlite3.connect(':memory:')
    connection.executescript((ROOT / 'capstone-schema.sql').read_text())
    connection.commit()
    if connection.execute('PRAGMA foreign_keys').fetchone() != (1,):
        connection.close()
        raise ValueError('Foreign-key enforcement was not enabled for this connection')
    return connection


def snapshot(connection):
    return {table: [list(row) for row in connection.execute(
                'SELECT * FROM ' + table + (' ORDER BY 1' if table == 'offering' else ' ORDER BY 1,2')).fetchall()]
            for table in ['offering', 'enrollment', 'document', 'document_grant']}


def observe(case, connection, data):
    payload = copy.deepcopy(case['payload'])
    before_input = copy.deepcopy(payload)
    before_db = snapshot(connection)
    calls = {'permission': 0, 'body': 0}
    permission_rows = []
    class ConnectionProxy:
        def execute(self, sql, parameters):
            calls['permission'] += 1
            if case['fault'] == 'permission_error':
                raise RuntimeError(data['exceptionSentinel'])
            cursor = connection.execute(sql, parameters)
            class CursorProxy:
                def fetchall(self):
                    rows = cursor.fetchall()
                    permission_rows.extend([list(row) for row in rows])
                    return rows
            return CursorProxy()
    def body_lookup(document_id):
        calls['body'] += 1
        if case['fault'] == 'body_error':
            raise RuntimeError(data['exceptionSentinel'])
        if case['fault'] == 'body_none':
            return None
        return data['bodies'][document_id]
    result = read_material(payload, case['trustedLearner'], ConnectionProxy(), body_lookup)
    expected = case['expected']
    failure_shape = result['ok'] or set(result) == {'ok', 'code'}
    not_leaked = result['ok'] or all(s not in json.dumps(result) for s in
                                             [*data['bodies'].values(), data['exceptionSentinel']])
    unchanged = payload == before_input and snapshot(connection) == before_db
    passed = (result == expected['result'] and calls['permission'] == expected['permissionCalls']
              and calls['body'] == expected['bodyCalls'] and failure_shape and not_leaked and unchanged)
    return {'id': case['id'], 'result': result, 'expected': expected,
            'permissionCalls': calls['permission'], 'bodyCalls': calls['body'],
            'permissionRows': permission_rows, 'inputUnchanged': payload == before_input,
            'databaseUnchanged': snapshot(connection) == before_db,
            'failureShapeValid': bool(failure_shape), 'sentinelsNotLeakedOnFailure': bool(not_leaked),
            'foreignKeysEnabled': True, 'passed': bool(passed)}


def verify():
    data = json.loads((ROOT / 'capstone-cases.json').read_text())
    records = []
    revocation_connection = None
    try:
        for case in data['requests']:
            paired = case['id'].startswith('T17/')
            if paired and revocation_connection is None:
                revocation_connection = setup()
            connection = revocation_connection if paired else setup()
            try:
                if case['revokeBefore']:
                    connection.execute("UPDATE document_grant SET allowed=0 WHERE learner_id=? AND document_id=?",
                                       ('s1', 'DOC-0001'))
                    connection.commit()
                records.append(observe(case, connection, data))
            finally:
                if not paired:
                    connection.close()
    finally:
        if revocation_connection is not None:
            revocation_connection.close()
    constraints = []
    for case in data['constraints']:
        connection = setup()
        try:
            before = snapshot(connection)
            exception = None
            try:
                connection.execute(case['sql'], case['parameters'])
            except sqlite3.IntegrityError:
                exception = 'IntegrityError'
            unchanged = snapshot(connection) == before
            constraints.append({'id': case['id'], 'exception': exception,
                                'databaseUnchanged': unchanged, 'foreignKeysEnabled': True,
                                'passed': exception == case['expectedException'] and unchanged})
        finally:
            connection.close()
    passed = (len(records) == 18 and len(constraints) == 6
              and all(r['passed'] for r in records + constraints))
    return {'format': 'securitylearning.editorial-execution-receipt', 'formatRevision': 1,
            'status': 'PASS' if passed else 'FAIL',
            'executedAt': datetime.now(ZoneInfo('Asia/Seoul')).isoformat(), 'timeZone': 'Asia/Seoul',
            'pythonVersion': platform.python_version(), 'sqliteVersion': sqlite3.sqlite_version,
            'scope': 'RECONSTRUCTED_SYNTHETIC_READER_HARNESS_WITH_SQLITE_MEMORY_DATABASES',
            'sourceAtCapture': data['source'], 'scenarioCount': 17, 'requestCount': len(records),
            'constraintRejections': sum(c['exception'] == 'IntegrityError' for c in constraints),
            'checkCount': len(records) + len(constraints), 'records': records, 'constraintRecords': constraints,
            'filesSha256': {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                            for name in ['capstone_reader.py', 'capstone-schema.sql', 'capstone-cases.json', 'verify_capstone.py']},
            'sourceHistoricalPassedFlagsReused': False, 'originalHarnessByteIdentityClaimed': False,
            'previousExamplesRerun': False, 'postgresqlExecuted': False, 'httpExecuted': False,
            'authenticationImplemented': False, 'atomicRevocationTested': False,
            'productionDataUsed': False, 'persistentDatabaseCreated': False,
            'canonicalWrites': 0, 'learnerEvidenceWrites': 0, 'expertReview': 'HOLD',
            'rightsStatus': 'UNKNOWN', 'publicationDecision': 'HOLD', 'publishable': False,
            'limits': ['Trusted learner is supplied by the harness; no real login or session validation',
                       'Revocation only between two sequential requests; no atomic concurrent revocation guarantee',
                       'No HTTP, PostgreSQL, direct storage URL, cache, output encoding, real authorization policy or performance validation',
                       'Reconstructed explicit fixtures are not the original unseen source harness bytes']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = verify()
    text = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
    if args.output:
        args.output.write_text(text)
        print(json.dumps({k: result[k] for k in ['status', 'requestCount', 'constraintRejections', 'checkCount', 'sqliteVersion']}))
    else:
        print(text, end='')
    raise SystemExit(0 if result['status'] == 'PASS' else 1)
