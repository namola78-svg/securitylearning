"""Run exactly the isolated proposal tests; no DB/network/auth dependency."""
from pathlib import Path
import hashlib,io,json,os,sys,unittest

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(name)
                         for name in ('test_contract','test_manifest_receipts','test_repository_example'))
if suite.countTestCases()!=85:raise RuntimeError('EXPECTED_85_MODEL_TESTS')
out=ROOT/'evidence';out.mkdir(exist_ok=True)
stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
(out/'model-results.txt').write_text(stream.getvalue())
receipt={'status':'PASS' if result.wasSuccessful() else 'FAIL','scope':'OFFLINE_SYNTHETIC_MODELS_ONLY',
         'testMethods':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),
         'python':sys.version,'operationalAllowed':False,'writeAllowed':False,'projectionAllowed':False,
         'sourceHead':os.getenv('SOURCE_HEAD'),'testedCommit':os.getenv('GITHUB_SHA'),
         'sourceHashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(ROOT.glob('*.py'))}}
(out/'model-receipt.json').write_text(json.dumps(receipt,indent=2))
print(json.dumps({k:receipt[k] for k in ('status','scope','testMethods','failures','errors')}))
if not result.wasSuccessful():raise SystemExit(1)
