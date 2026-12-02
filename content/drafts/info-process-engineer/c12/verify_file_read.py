"""Run only the bundled teaching script against freshly created temporary files.

No caller-supplied file operands, shell=True, eval, network commands or real I/O fault injection.
"""
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import hashlib,json,os,platform,stat,subprocess,tempfile

ROOT=Path(__file__).resolve().parent

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(argv,cwd,env):return subprocess.run(argv,cwd=cwd,env=env,capture_output=True,timeout=5,check=False)
def snapshot(root):
    result={}
    for p in sorted(root.rglob('*')):
        if p.is_symlink():raise AssertionError('No symlinks allowed in generated fixture tree')
        result[str(p.relative_to(root))]={'mode':stat.S_IMODE(p.stat().st_mode),'kind':'directory'if p.is_dir()else'file','sha256':sha(p)if p.is_file()else None}
    return result

def main():
    fixture=json.loads((ROOT/'file-read-cases.json').read_text())
    assert len(fixture['cases'])==10
    shells=[Path('/usr/bin/dash'),Path('/usr/bin/bash')]
    assert all(p.is_file()for p in shells)and Path('/usr/bin/cat').is_file()
    # Fixed minimal environment excludes BASH_ENV/ENV and inherited shell options.
    env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','LANG':'C.UTF-8'}
    records=[];syntax=[];pipelines=[]
    with tempfile.TemporaryDirectory(prefix='securitylearning-shell-read-')as temporary:
        root=Path(temporary);script=root/'read_one_file.sh';script.write_bytes((ROOT/'read_one_file.sh').read_bytes());script.chmod(0o600)
        for name,value in fixture['files'].items():
            assert Path(name).name==name and name not in ('.','..')
            p=root/name;p.write_text(value,encoding='utf-8');p.chmod(0o600)
        for name in fixture['directories']:
            assert Path(name).name==name and name not in ('.','..')
            (root/name).mkdir()
        fake=root/'fake-bin';fake.mkdir();(fake/'cat').write_text(fixture['fakeCatText']);(fake/'cat').chmod(0o700)
        baseline=snapshot(root)
        for shell in shells:
            result=run([str(shell),'-n',str(script)],root,env)
            syntax.append({'shell':str(shell),'exitStatus':result.returncode,'stdout':result.stdout.decode('utf-8'),'stderr':result.stderr.decode('utf-8'),'passed':result.returncode==0 and result.stdout==b''and result.stderr==b''})
            for case in fixture['cases']:
                assert all(arg in list(fixture['files'])+['missing','subdir']for arg in case['args'])
                scenario_env={**env,'PATH':str(fake)+':/usr/bin:/bin'}if case['injectCatFailure']else env
                before=snapshot(root);result=run([str(shell),str(script),*case['args']],root,scenario_env);after=snapshot(root)
                actual={'exit':result.returncode,'stdout':result.stdout.decode('utf-8'),'stderr':result.stderr.decode('utf-8')}
                expected={'exit':case['expectedExit'],'stdout':case['expectedStdout'],'stderr':case['expectedStderr']}
                records.append({'shell':str(shell),'caseId':case['id'],'label':case['label'],'actual':actual,'expected':expected,'fixturesUnchanged':before==after==baseline,'passed':actual==expected and before==after==baseline})
            result=run([str(shell),'-c',fixture['pipelineCommand']],root,env)
            actual={'exit':result.returncode,'stdout':result.stdout.decode('utf-8'),'stderr':result.stderr.decode('utf-8')}
            pipelines.append({'shell':str(shell),'command':fixture['pipelineCommand'],'actual':actual,'expected':fixture['pipelineExpected'],'passed':actual==fixture['pipelineExpected'],'scope':'DEFAULT_EXPLICIT_INVOCATION_NO_PIPEFAIL_REQUESTED'})
        assert snapshot(root)==baseline
    removed=not root.exists();assert removed
    check_count=len(records)+len(syntax)+len(pipelines)
    passed=all(r['passed']for r in records+syntax+pipelines)
    versions={'bash':run(['/usr/bin/bash','--version'],ROOT,env).stdout.decode('utf-8').splitlines()[0]}
    package=run(['/usr/bin/dpkg-query','-W','-f=${Version}','dash'],ROOT,env)
    versions['dashPackage']=package.stdout.decode('utf-8')if package.returncode==0 else None
    receipt={'format':'securitylearning.editorial-execution-receipt','formatRevision':1,'status':'PASS'if passed else'FAIL',
        'executedAt':datetime.now(ZoneInfo('Asia/Seoul')).isoformat(),'timeZone':'Asia/Seoul','pythonVersion':platform.python_version(),
        'platform':platform.platform(),'versions':versions,'scope':'TWENTY_EXPLICIT_RECONSTRUCTED_DISPOSABLE_FILE_READS_TWO_SYNTAX_TWO_DEFAULT_PIPELINE_CHECKS',
        'sourceAtCapture':fixture['source'],'scenarioExecutions':len(records),'syntaxChecks':len(syntax),'pipelineChecks':len(pipelines),'checkCount':check_count,
        'records':records,'syntax':syntax,'pipelineObservations':pipelines,'temporaryDirectoryRemoved':removed,
        'filesSha256':{name:sha(ROOT/name)for name in ['read_one_file.sh','file-read-cases.json','verify_file_read.py']},
        'originalHarnessByteIdentityClaimed':False,'sourceHistoricalPassedFlagsReused':False,'previousExampleRerun':False,
        'directInvocationTested':False,'actualPermissionFailureTested':False,'actualDiskFailureTested':False,'partialOutputRecoveryTested':False,
        'networkExecuted':False,'posixConformanceClaimed':False,'canonicalWrites':0,'learnerEvidenceWrites':0,
        'limits':['Fake cat exits 5 without output; no real permission/disk/output fault tested','Script is invoked by interpreter; no direct invocation, symlink/race or atomic-output guarantee',
                  'Debian manual version and local Ubuntu package versions are separate records','No current execution claim for original greeting script'],
        'expertReview':'HOLD','rightsStatus':'UNKNOWN','publicationDecision':'HOLD','publishable':False}
    (ROOT/'file-read.receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'status':receipt['status'],'scenarioExecutions':len(records),'syntaxChecks':len(syntax),'pipelineChecks':len(pipelines),'checkCount':check_count,'temporaryDirectoryRemoved':removed},ensure_ascii=False))
    if not passed:raise SystemExit(1)
if __name__=='__main__':main()
