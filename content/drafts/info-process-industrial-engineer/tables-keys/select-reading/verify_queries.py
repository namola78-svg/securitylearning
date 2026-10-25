"""Six original SELECT cases on synthetic, memory-only data. No learner grading."""
import hashlib,json,platform,sqlite3
from pathlib import Path


def run(base=None):
    base=Path(base) if base else Path(__file__).resolve().parent
    inputs={n:hashlib.sha256((base/n).read_bytes()).hexdigest() for n in ['queries.json','extra-fixture.sql','verify_queries.py']}
    parent=base.parent/'lab.sql';inputs['../lab.sql']=hashlib.sha256(parent.read_bytes()).hexdigest()
    cases=json.loads((base/'queries.json').read_text());conn=sqlite3.connect(':memory:')
    def snapshot():
        return {t:[list(r) for r in conn.execute('SELECT * FROM '+t+' ORDER BY 1,2,3')] for t in ['device','inspection']}
    try:
        conn.executescript(parent.read_text());conn.executescript((base/'extra-fixture.sql').read_text());conn.commit()
        before=snapshot()
        assert before=={'device':[['D10','SN-501','온도계'],['D20','SN-502','온도계']],
          'inspection':[['D10','2026-10','정상'],['D10','2026-11','정상'],['D20','2026-10','재점검'],['D20','2026-11','재점검']]}
        assert conn.execute('PRAGMA foreign_keys').fetchone()==(1,)
        conn.execute('PRAGMA query_only = ON');assert conn.execute('PRAGMA query_only').fetchone()==(1,)
        changes=conn.total_changes
        conn.set_authorizer(lambda action,*args:sqlite3.SQLITE_OK if action in {sqlite3.SQLITE_SELECT,sqlite3.SQLITE_READ} else sqlite3.SQLITE_DENY)
        results=[]
        for fixture in cases['queries']:
            assert fixture['sql'].strip().upper().startswith('SELECT '),'SELECT_REQUIRED'
            cursor=conn.execute(fixture['sql']);columns=[c[0] for c in cursor.description];rows=[list(r) for r in cursor.fetchall()]
            assert columns==fixture['expectedColumns'],fixture['code']+':COLUMN_MISMATCH'
            assert rows==fixture['expectedRows'],fixture['code']+':ROW_OR_ORDER_MISMATCH'
            assert snapshot()==before and conn.total_changes==changes,'SOURCE_DATA_CHANGED'
            results.append({'code':fixture['code'],'expectedColumns':fixture['expectedColumns'],'observedColumns':columns,'expectedRows':fixture['expectedRows'],'observedRows':rows,'sourceDataUnchanged':True,'passed':True})
        assert len(results)==len({r['code'] for r in results})==6
        return {'status':'PASS','scope':'SIX_SYNTHETIC_MEMORY_SELECTS_NOT_PRODUCT_AUTHORIZATION_OR_LEARNER_GRADING','pythonVersion':platform.python_version(),'sqliteVersion':sqlite3.sqlite_version,'queryCount':6,'queryOnly':True,'authorizerSelectReadOnly':True,'before':before,'after':snapshot(),'results':results,'inputSha256':inputs,'productionDatabaseUsed':False,'persistentDatabaseCreated':False,'learnerEvidenceWrites':0,'officialMappingApproval':'HOLD','expertApproval':'HOLD','rightsStatus':'UNKNOWN','publicationDecision':'HOLD','publishable':False}
    finally:conn.close()


if __name__=='__main__':
    try:result=run();code=0
    except Exception as exc:result={'status':'FAIL','errorType':type(exc).__name__,'error':str(exc),'publishable':False};code=1
    print(json.dumps(result,ensure_ascii=False,indent=2));raise SystemExit(code)
