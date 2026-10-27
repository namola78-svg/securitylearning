"""Six fixed model cases; no child processes, sleeps, kernel or wall-clock sampling."""
from pathlib import Path
from fractions import Fraction
import hashlib,importlib.util,json,platform


def check_accounting(jobs,result):
    known={j['job']:j for j in jobs};used={j:0 for j in known};first={};last={};end=0;idle=0
    for s in result['timeline']:
        assert type(s['start']) is int and type(s['end']) is int and s['start']==end and s['end']>s['start'],'GAP_OVERLAP_OR_EMPTY_SLICE';end=s['end']
        if s['job'] is None:idle+=s['end']-s['start'];continue
        name=s['job'];assert name in known and s['start']>=known[name]['arrival'],'RUN_BEFORE_ARRIVAL'
        used[name]+=s['end']-s['start'];first.setdefault(name,s['start']);last[name]=s['end']
    assert used=={j['job']:j['burst'] for j in jobs},'CPU_WORK_NOT_CONSERVED'
    assert len(result['metrics'])==len(jobs) and {m['job'] for m in result['metrics']}==set(known),'METRIC_JOB_COVERAGE'
    for m in result['metrics']:
        j=known[m['job']];assert all(m[k]==j[k] for k in ['job','arrival','burst']),'METRIC_INPUT_DRIFT'
        assert m['firstStart']==first[m['job']] and m['completion']==last[m['job']],'FIRST_OR_COMPLETION_MISMATCH'
        assert m['turnaround']==m['completion']-j['arrival'] and m['waiting']==m['turnaround']-j['burst'] and m['response']==m['firstStart']-j['arrival'],'METRIC_FORMULA_MISMATCH'
        assert m['waiting']>=0 and m['response']>=0,'NEGATIVE_WAIT_OR_RESPONSE'
    for key in ['turnaround','waiting','response']:assert result['means'][key]==str(Fraction(sum(m[key] for m in result['metrics']),len(jobs))),'MEAN_MISMATCH'
    assert result['horizon']==end and result['idleTime']==idle and result['busyTime']==sum(used.values()) and result['busyTime']+idle==end,'TIME_ACCOUNTING_MISMATCH'


def run(base=None):
    base=Path(base) if base else Path(__file__).resolve().parent
    files=['model-cases.json','scheduler_model.py','verify_model.py'];before={n:hashlib.sha256((base/n).read_bytes()).hexdigest() for n in files};data=json.loads((base/'model-cases.json').read_text())
    spec=importlib.util.spec_from_file_location('authored_scheduling_model',base/'scheduler_model.py');model=importlib.util.module_from_spec(spec);spec.loader.exec_module(model);results=[]
    for case in data['cases']:
        input_copy=json.dumps(case['jobs'],sort_keys=True);observed=model.schedule(case['jobs'],case['policy'],case['quantum']);assert input_copy==json.dumps(case['jobs'],sort_keys=True),'MODEL_MUTATED_INPUT'
        assert observed==case['expected'],case['code']+':SCHEDULE_OR_METRIC_MISMATCH';check_accounting(case['jobs'],observed)
        results.append({'code':case['code'],'scope':'DECLARED_MODEL_COMPUTATION_NOT_KERNEL_OR_PERFORMANCE_MEASUREMENT','matches':True,'observed':observed})
    assert len(results)==6 and {c['policy'] for c in data['cases']}=={'FCFS','RR'}
    assert before=={n:hashlib.sha256((base/n).read_bytes()).hexdigest() for n in files},'MODEL_FILES_CHANGED'
    return {'status':'PASS','scope':'THREE_AUTHORED_WORKLOADS_TIMES_TWO_POLICIES_WITH_FIXED_BOUNDARY_CONVENTION','pythonVersion':platform.python_version(),'modelCases':6,'authoredWorkloads':3,'results':results,'inputSha256':before,'realChildProcessesLaunched':0,'wallClockMeasured':False,'kernelSchedulerObserved':False,'modelContextSwitchOverhead':0,'productionDbUsed':False,'canonicalWrites':0,'learnerEvidenceWrites':0,'expertApproval':'HOLD','officialMappingApproval':'HOLD','rightsStatus':'UNKNOWN','publicationDecision':'HOLD','publishable':False}

if __name__=='__main__':
    try:result=run();code=0
    except Exception as exc:result={'status':'FAIL','errorType':type(exc).__name__,'error':str(exc),'publishable':False};code=1
    print(json.dumps(result,ensure_ascii=False,indent=2));raise SystemExit(code)
