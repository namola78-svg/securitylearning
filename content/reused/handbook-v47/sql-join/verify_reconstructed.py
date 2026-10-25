"""Reconstruct the displayed JOIN example; never claim original fixture bytes."""
from pathlib import Path
import hashlib,json,platform,sqlite3


def run(base=None):
    base=Path(base) if base else Path(__file__).resolve().parent
    data=json.loads((base/'reconstructed-inputs.json').read_text());cases=json.loads((base/'display-cases.json').read_text())
    conn=sqlite3.connect(':memory:')
    def state():return {t:[list(r) for r in conn.execute('SELECT * FROM '+t+' ORDER BY id')] for t in ['courses','enrollments']}
    try:
        conn.executescript((base/'reconstructed-schema.sql').read_text())
        conn.executemany('INSERT INTO courses VALUES (?,?)',data['tables']['courses'])
        conn.executemany('INSERT INTO enrollments VALUES (?,?,?,?)',data['tables']['enrollments']);conn.commit()
        before=state();assert before==data['tables'];assert conn.execute('PRAGMA foreign_keys').fetchone()==(1,)
        conn.execute('PRAGMA query_only=ON');assert conn.execute('PRAGMA query_only').fetchone()==(1,)
        changes=conn.total_changes
        def auth(action,a,b,*rest):
            if action in {sqlite3.SQLITE_SELECT,sqlite3.SQLITE_READ}:return sqlite3.SQLITE_OK
            if action==sqlite3.SQLITE_FUNCTION and b.lower()=='count':return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY
        conn.set_authorizer(auth);results=[]
        for q in cases['queries']:
            assert q['displaySql'].strip().upper().startswith('SELECT '),'SELECT_ONLY'
            cursor=conn.execute(q['displaySql']);columns=[c[0] for c in cursor.description];rows=[list(r) for r in cursor.fetchall()]
            assert columns==q['expectedColumns'],q['code']+':COLUMN_MISMATCH';assert rows==q['expectedRows'],q['code']+':ROW_MISMATCH'
            assert state()==before and conn.total_changes==changes,'SOURCE_DATA_CHANGED'
            results.append({'code':q['code'],'columns':columns,'observedRows':rows,'displayedRowsMatched':True,'sourceDataUnchanged':True})
        assert len(results)==6
        return {'status':'PASS','scope':'CURRENT_RECONSTRUCTED_DISPLAY_INPUTS_NOT_ORIGINAL_FIXTURE_BYTE_REEXECUTION','queries':6,
          'pythonVersion':platform.python_version(),'sqliteVersion':sqlite3.sqlite_version,'before':before,'after':state(),'results':results,
          'inputSha256':{n:hashlib.sha256((base/n).read_bytes()).hexdigest() for n in ['display-cases.json','reconstructed-inputs.json','reconstructed-schema.sql','verify_reconstructed.py']},
          'originalFixtureByteIdentityVerified':False,'originalQueryByteIdentityVerified':False,'productionDatabaseUsed':False,'persistentDatabaseCreated':False,
          'canonicalWrites':0,'learnerEvidenceWrites':0,'expertApproval':'HOLD','officialMappingApproval':'HOLD','rightsStatus':'UNKNOWN','publicationDecision':'HOLD','publishable':False}
    finally:conn.close()


if __name__=='__main__':
    try:result=run();code=0
    except Exception as exc:result={'status':'FAIL','errorType':type(exc).__name__,'error':str(exc),'publishable':False};code=1
    print(json.dumps(result,ensure_ascii=False,indent=2));raise SystemExit(code)
