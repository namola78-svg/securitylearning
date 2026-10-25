"""Original educational SQLite lab. Fresh in-memory database for each case."""
import hashlib
import json
from pathlib import Path
import platform
import sqlite3


def run(base=None):
    base=Path(base) if base else Path(__file__).resolve().parent
    schema=(base/'lab.sql').read_text(encoding='utf-8')
    cases=json.loads((base/'lab-cases.json').read_text(encoding='utf-8'))
    assert cases['caseIndependence']=='FRESH_MEMORY_CONNECTION_PER_CASE'
    expected_baseline={'device':[['D10','SN-501','온도계'],['D20','SN-502','온도계']],
      'inspection':[['D10','2026-10','정상'],['D10','2026-11','정상'],['D20','2026-10','재점검']]}
    def state(conn):
        return {table:[list(row) for row in conn.execute('SELECT * FROM '+table+' ORDER BY 1,2,3')] for table in ['device','inspection']}
    records=[]
    for fixture in cases['cases']:
        # No persistent path, network connection, user data, or arbitrary SQL input.
        conn=sqlite3.connect(':memory:')
        try:
            conn.executescript(schema)
            assert conn.execute('PRAGMA foreign_keys').fetchone()==(1,)
            before=state(conn);assert before==expected_baseline
            table=fixture['table'];assert table in {'device','inspection'}
            assert len(fixture['values'])==3
            accepted=True;error_name=None
            try:conn.execute('INSERT INTO '+table+' VALUES (?,?,?)',fixture['values'])
            except sqlite3.IntegrityError as exc:accepted=False;error_name=exc.sqlite_errorname
            assert accepted is fixture['expectedAccepted'],fixture['code']
            assert error_name==fixture['expectedErrorName'],(fixture['code'],error_name)
            after=state(conn)
            expected={k:list(v) for k,v in expected_baseline.items()}
            if accepted:
                expected[table]=sorted([*expected[table],fixture['values']])
            assert after==expected,(fixture['code'],after)
            assert conn.execute('PRAGMA foreign_key_check').fetchall()==[]
            records.append({'code':fixture['code'],'expectedAccepted':fixture['expectedAccepted'],
              'observedAccepted':accepted,'expectedErrorName':fixture['expectedErrorName'],'observedErrorName':error_name,
              'foreignKeysEnabled':True,'before':before,'after':after,'stateMatchesExpected':True,'passed':True})
        finally:conn.close()
    assert len(records)==8 and len({r['code'] for r in records})==8
    return {'status':'PASS','pythonVersion':platform.python_version(),'sqliteVersion':sqlite3.sqlite_version,
      'scope':'EIGHT_INDEPENDENT_SQLITE_MEMORY_INSERTS_AND_FULL_ROW_STATE_CHECKS',
      'cases':records,'accepted':sum(r['observedAccepted'] for r in records),'rejected':sum(not r['observedAccepted'] for r in records),
      'inputSha256':{n:hashlib.sha256((base/n).read_bytes()).hexdigest() for n in ['lab.sql','lab-cases.json','verify_lab.py']},
      'persistentDatabaseCreated':False,'productionDataUsed':False,'appRuntimeExecuted':False,
      'learnerEvidenceWrites':0,'expertApproval':'HOLD','officialMappingApproval':'HOLD','rightsStatus':'UNKNOWN','publishable':False}


if __name__=='__main__':
    try:result=run();code=0
    except Exception as exc:result={'status':'FAIL','errorType':type(exc).__name__,'detail':str(exc),'publishable':False};code=1
    print(json.dumps(result,ensure_ascii=False,indent=2));raise SystemExit(code)
