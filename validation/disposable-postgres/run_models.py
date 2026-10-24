"""Run exactly the isolated proposal tests; no DB/network/auth dependency."""
from pathlib import Path
import hashlib,io,json,os,sys,unittest

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
if sys.argv[1:]==[]:
    modules=('test_contract','test_manifest_receipts','test_repository_example');expected=85;prefix='model';scope='OFFLINE_SYNTHETIC_MODELS_ONLY'
elif sys.argv[1:]==['--gate']:
    modules=('test_evidence_gate',);expected=9;prefix='gate';scope='FABRICATED_EVIDENCE_GATE_TESTS_ONLY'
else:raise ValueError('UNKNOWN_TEST_SELECTION')
suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(name) for name in modules)
if suite.countTestCases()!=expected:raise RuntimeError('EXPECTED_TEST_COUNT')
out=ROOT/'evidence';out.mkdir(exist_ok=True)
stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
complete=result.wasSuccessful() and not (result.skipped or result.expectedFailures or result.unexpectedSuccesses)
(out/(prefix+'-results.txt')).write_text(stream.getvalue())
receipt={'status':'PASS' if complete else 'FAIL','scope':scope,
         'testMethods':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),
         'skipped':len(result.skipped),'expectedFailures':len(result.expectedFailures),'unexpectedSuccesses':len(result.unexpectedSuccesses),
         'python':sys.version,'operationalAllowed':False,'writeAllowed':False,'projectionAllowed':False,
         'sourceHead':os.getenv('SOURCE_HEAD'),'testedCommit':os.getenv('GITHUB_SHA'),
         'runId':os.getenv('GITHUB_RUN_ID'),'runAttempt':os.getenv('GITHUB_RUN_ATTEMPT'),
         'sourceHashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(ROOT.glob('*.py'))}}
(out/(prefix+'-receipt.json')).write_text(json.dumps(receipt,indent=2))
print(json.dumps({k:receipt[k] for k in ('status','scope','testMethods','failures','errors')}))
if not complete:raise SystemExit(1)
