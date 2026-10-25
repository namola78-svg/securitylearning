"""Write complete stdout/stderr and a completion receipt after subprocess exit."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

root = Path(sys.argv[1]).absolute()
out = Path(sys.argv[2]).absolute()
out.mkdir(parents=True, exist_ok=True)
code = '''import json,sys,unittest
suite=unittest.defaultTestLoader.discover('tests',pattern='test_*.py')
def flatten(s):
 for t in s:
  if isinstance(t,unittest.TestSuite):yield from flatten(t)
  else:yield t
tests=list(flatten(suite))
ids=[t.id() for t in tests]
result=unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(tests))
print(json.dumps({'testsRun':result.testsRun,'skipped':len(result.skipped),'failures':len(result.failures),'errors':len(result.errors),'testIds':ids,'uniqueTestIds':len(set(ids))==len(ids),'successful':result.wasSuccessful()}))
sys.exit(0 if result.wasSuccessful() else 1)
'''
start = time.monotonic()
run = subprocess.run([sys.executable, '-c', code], cwd=root, capture_output=True, text=True)
receipt = json.loads(run.stdout.strip())
receipt.update(exitCode=run.returncode, seconds=round(time.monotonic()-start,3),
               status='PASS' if run.returncode==0 and receipt['successful'] else 'FAIL',
               stderrSha256=hashlib.sha256(run.stderr.encode()).hexdigest(),
               remoteCI='NOT_ASSESSED',productTests='NOT_RUN')
for name, text in [('full-regressions.txt',run.stderr),('regression-summary.json',json.dumps(receipt,indent=2)+'\n')]:
    tmp=out/(name+'.tmp');tmp.write_text(text);tmp.replace(out/name)
print(json.dumps({k:v for k,v in receipt.items() if k!='testIds'}))
raise SystemExit(run.returncode)
