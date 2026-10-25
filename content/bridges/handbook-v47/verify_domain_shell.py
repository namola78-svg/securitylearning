"""Run eight isolated Bash exit-only pipeline examples, with no input/output files."""
from pathlib import Path
import hashlib,json,subprocess,shutil,sys
R=Path(__file__).parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
fixture=json.loads((R/'domain-shell-fixtures.json').read_text());assert len(fixture['cases'])==4
bash=shutil.which('bash');assert bash is not None
env={'PATH':'/usr/bin:/bin','BASH_ENV':'/dev/null','LC_ALL':'C'}
version=subprocess.run([bash,'--version'],text=True,capture_output=True,env=env,check=True).stdout.splitlines()[0]
records=[]
for c in fixture['cases']:
 assert type(c['left']) is type(c['right']) is int and 0<=c['left']<=3 and 0<=c['right']<=3
 for policy in ['DEFAULT','PIPEFAIL']:
  setup='set +e; set '+('-o' if policy=='PIPEFAIL' else '+o')+' pipefail; '
  script=setup+'(exit '+str(c['left'])+') | (exit '+str(c['right'])+')'
  run=subprocess.run([bash,'--noprofile','--norc','-c',script],capture_output=True,text=True,env=env,timeout=5)
  expected=c['expectedPipefail' if policy=='PIPEFAIL' else 'expectedDefault'];assert run.returncode==expected and run.stdout==run.stderr==''
  records.append({'caseCode':c['code'],'policy':policy,'script':script,'leftExit':c['left'],'rightExit':c['right'],'returncode':run.returncode,'expectedReturncode':expected,'stdout':run.stdout,'stderr':run.stderr,'passed':True})
assert len(records)==8
out={'status':'PASSED','scope':'EIGHT_EXIT_ONLY_BASH_PIPELINES_NO_FILE_INPUT_OUTPUT_OR_NETWORK','bashVersion':version,'bashExecutable':bash,'pythonVersion':sys.version.split()[0],'learningPipelinesExecuted':8,'versionInspectionCommandsExecuted':1,'records':records,'fileIOExampleExecuted':False,'networkExecuted':False,'databaseExecuted':False,'actualDataCollectionExecuted':False,'performanceMeasured':False,'otherShellsExecuted':False,'previousExamplesRerun':False,'fileHashes':{n:sha(R/n) for n in ['domain-shell-fixtures.json','verify_domain_shell.py']}}
(R/'domain-shell-execution-validation.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in out.items() if k not in ['records','fileHashes']},ensure_ascii=False))
