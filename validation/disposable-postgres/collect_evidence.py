"""Retain only this fixture's tracked sources and bounded synthetic receipts."""
from pathlib import Path
import hashlib,json,os,re,shutil,subprocess

ROOT=Path(__file__).resolve().parent
REPO=ROOT.parents[1]
OUT=ROOT/'evidence';OUT.mkdir(exist_ok=True)
def git(*args):return subprocess.check_output(['git',*args],cwd=REPO,text=True).strip()
def read_receipt(path):
    if not path.exists():return None
    try:value=json.loads(path.read_text())
    except (OSError,UnicodeError,json.JSONDecodeError):return None
    return value if type(value) is dict else None
def all_tests_passed(receipt,expected):
    return bool(receipt and type(receipt.get('testMethods')) is int and receipt['testMethods']==expected and
                all(type(receipt.get(key)) is int and receipt[key]==0 for key in
                    ('failures','errors','skipped','expectedFailures','unexpectedSuccesses')))
for name in ('native-receipt.json','native-results.txt','static-receipt.json'):
    source=ROOT/'pg_read_validation'/name
    if source.exists():shutil.copy2(source,OUT/name)
    else:(OUT/name).unlink(missing_ok=True)
paths=git('ls-files','.github/workflows/disposable-postgres.yml','validation/disposable-postgres').splitlines()
for name in paths:
    source=REPO/name
    if source.is_symlink() or not source.is_file():raise RuntimeError('REGULAR_SOURCE_REQUIRED')
    dest=OUT/'sources'/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,dest)
native=read_receipt(ROOT/'pg_read_validation/native-receipt.json')
models=read_receipt(OUT/'model-receipt.json')
gate=read_receipt(OUT/'gate-receipt.json')
static=read_receipt(ROOT/'pg_read_validation/static-receipt.json')
clean=not git('status','--porcelain','--untracked-files=no')
pg_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'pg_read_validation').iterdir() if p.suffix in ('.py','.sql')}
model_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in ROOT.glob('*.py')}
hashes_match=bool(static and native and models and gate and static.get('sourceHashes')==pg_hashes and native.get('sourceHashes')==pg_hashes and models.get('sourceHashes')==model_hashes and gate.get('sourceHashes')==model_hashes)
ci_context_complete=all(re.fullmatch('[0-9a-f]{40}',os.getenv(key,'')) for key in ('SOURCE_HEAD','GITHUB_SHA')) and all(re.fullmatch('[1-9][0-9]*',os.getenv(key,'')) for key in ('GITHUB_RUN_ID','GITHUB_RUN_ATTEMPT'))
provenance_match=not os.getenv('GITHUB_ACTIONS') or bool(ci_context_complete and native and models and gate and all(r.get('sourceHead')==os.getenv('SOURCE_HEAD') and r.get('testedCommit')==git('rev-parse','HEAD')==os.getenv('GITHUB_SHA') and r.get('runId')==os.getenv('GITHUB_RUN_ID') and r.get('runAttempt')==os.getenv('GITHUB_RUN_ATTEMPT') for r in (native,models,gate)))
native_pass=bool(native and native.get('nativeStatus')=='PASS' and all_tests_passed(native,16) and native.get('clusterStopped') is True and native.get('temporaryDirectoryRemoved') is True)
summary={'status':'PASS_DISPOSABLE_FIXTURE_ONLY' if clean and paths and hashes_match and provenance_match and static and static.get('status')=='PASS_STATIC_ONLY' and native_pass and models and models.get('status')=='PASS' and all_tests_passed(models,85) and gate and gate.get('status')=='PASS' and all_tests_passed(gate,9) else 'VALIDATION_HOLD',
         'sourceHead':os.getenv('SOURCE_HEAD'),'baseSource':os.getenv('BASE_SOURCE'),'testedCommit':git('rev-parse','HEAD'),
         'runId':os.getenv('GITHUB_RUN_ID'),'attempt':os.getenv('GITHUB_RUN_ATTEMPT'),
         'event':os.getenv('GITHUB_EVENT_NAME'),'workflow':os.getenv('GITHUB_WORKFLOW'),
         'nativeStatus':native.get('nativeStatus') if native else 'NOT_RUN',
         'nativeMethodsExecuted':native.get('testMethods',0) if native else 0,
         'syntheticModelMethods':models.get('testMethods',0) if models else 0,
         'offlineEvidenceGateMethods':gate.get('testMethods',0) if gate else 0,
         'operationalAllowed':False,'writeAllowed':False,'projectionAllowed':False,
         'canonicalAdapterApproved':False,'publicationAllowed':False,
         'workingTreeClean':clean,'sourceFilesRetained':len(paths),
         'evidenceSourceHashesMatch':hashes_match,'ciProvenanceMatches':provenance_match}
for key in ('sourceHead','baseSource'):
    if summary[key] is not None and not re.fullmatch('[0-9a-f]{40}',summary[key]):raise RuntimeError('COMMIT_ID_REQUIRED')
(OUT/'SUMMARY.json').write_text(json.dumps(summary,indent=2))
files=sorted(p for p in OUT.rglob('*') if p.is_file() and p.name!='SHA256SUMS')
(OUT/'SHA256SUMS').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(OUT).as_posix()+'\n' for p in files))
print(json.dumps(summary))
if summary['status']!='PASS_DISPOSABLE_FIXTURE_ONLY':raise SystemExit(2)
