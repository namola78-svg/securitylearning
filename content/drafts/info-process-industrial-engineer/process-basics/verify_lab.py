"""Compare a declared state model and two owned child process observations."""
from pathlib import Path
import hashlib,importlib.util,json,os,platform,subprocess,sys

def run(base=None,timeout_seconds=5,popen_factory=subprocess.Popen):
    base=Path(base) if base else Path(__file__).resolve().parent
    names=['lab-cases.json','child_program.py','state_model.py','verify_lab.py'];before={n:hashlib.sha256((base/n).read_bytes()).hexdigest() for n in names}
    data=json.loads((base/'lab-cases.json').read_text());spec=importlib.util.spec_from_file_location('fixed_process_state_model',base/'state_model.py');model=importlib.util.module_from_spec(spec);spec.loader.exec_module(model)
    traces=[]
    for case in data['modelCases']:
        observed=model.trace(case['initialState'],case['events']);assert observed==case['expected'],case['code']+':MODEL_TRACE_MISMATCH'
        traces.append({'code':case['code'],'scope':'DECLARED_MODEL_NOT_KERNEL_TRACE','observed':observed})
    assert len(traces)==3
    processes=[];observations=[];parent_pid=os.getpid()
    try:
        for case in data['processCases']:
            child=popen_factory([sys.executable,'-I','-u',str((base/'child_program.py').resolve())],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8',shell=False)
            processes.append(child)
        assert len(processes)==2 and all(p.poll() is None for p in processes),'CHILD_EXITED_BEFORE_INPUT'
        assert len({p.pid for p in processes})==2 and parent_pid not in {p.pid for p in processes},'CONCURRENT_PID_COLLISION'
        for child,case in zip(processes,data['processCases'],strict=True):
            out,err=child.communicate(json.dumps(case['request'])+'\n',timeout=timeout_seconds)
            assert err=='',case['code']+':UNEXPECTED_STDERR'
            value=json.loads(out)
            assert set(value)=={'label','pid','parentPid'} and type(value['pid']) is int and value['pid']==child.pid and value['parentPid']==parent_pid,'PID_OR_PARENT_MISMATCH'
            assert value['label']==case['expectedLabel'] and child.returncode==case['expectedReturnCode'],case['code']+':EXIT_OR_LABEL_MISMATCH'
            observations.append({'code':case['code'],'childPid':child.pid,'observed':value,'observedReturnCode':child.returncode,'expectedReturnCode':case['expectedReturnCode'],'matches':True})
    finally:
        cleanup_errors=[]
        for child in processes:
            try:
                if child.poll() is None:child.kill();child.communicate(timeout=2)
                else:child.wait(timeout=2)
            except Exception as exc:
                cleanup_errors.append(type(exc).__name__)
            finally:
                for stream in [child.stdin,child.stdout,child.stderr]:
                    if stream is not None and not stream.closed:stream.close()
        if cleanup_errors:raise RuntimeError('OWNED_CHILD_CLEANUP_FAILED:'+','.join(cleanup_errors))
    assert len(observations)==2 and all(p.poll() is not None for p in processes),'UNREAPED_CHILD'
    after={n:hashlib.sha256((base/n).read_bytes()).hexdigest() for n in names};assert before==after,'LAB_INPUT_CHANGED'
    return {'status':'PASS','scope':'TWO_OWNED_PROCESS_IDENTITIES_AND_EXIT_CODES_PLUS_THREE_DECLARED_MODEL_CASES','environment':{'pythonVersion':platform.python_version(),'system':platform.system(),'kernelRelease':platform.release()},'parentPid':parent_pid,'childProcessCount':2,'childrenAliveAtPreInputCheck':True,'simultaneousCpuExecutionObserved':False,'kernelStateTraceObserved':False,'schedulerPolicyMeasured':False,'modelCases':traces,'processCases':observations,'allOwnedChildrenReaped':True,'inputSha256':before,'newRuntimeExecutions':0,'canonicalWrites':0,'learnerEvidenceWrites':0,'expertApproval':'HOLD','officialMappingApproval':'HOLD','rightsStatus':'UNKNOWN','publicationDecision':'HOLD','publishable':False}

if __name__=='__main__':
    try:result=run();code=0
    except Exception as exc:result={'status':'FAIL','errorType':type(exc).__name__,'error':str(exc),'publishable':False};code=1
    print(json.dumps(result,ensure_ascii=False,indent=2));raise SystemExit(code)
