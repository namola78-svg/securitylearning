"""Retain only this fixture's tracked sources and bounded synthetic receipts."""
from pathlib import Path
import hashlib,json,os,re,shutil,subprocess

ROOT=Path(__file__).resolve().parent
REPO=ROOT.parents[1]
OUT=ROOT/'evidence';OUT.mkdir(exist_ok=True)
def git(*args):return subprocess.check_output(['git',*args],cwd=REPO,text=True).strip()
for name in ('native-receipt.json','native-results.txt','static-receipt.json'):
    source=ROOT/'pg_read_validation'/name
    if source.exists():shutil.copy2(source,OUT/name)
paths=git('ls-files','.github/workflows/disposable-postgres.yml','validation/disposable-postgres').splitlines()
for name in paths:
    source=REPO/name
    if source.is_symlink() or not source.is_file():raise RuntimeError('REGULAR_SOURCE_REQUIRED')
    dest=OUT/'sources'/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,dest)
native=json.loads((OUT/'native-receipt.json').read_text()) if (OUT/'native-receipt.json').exists() else None
models=json.loads((OUT/'model-receipt.json').read_text()) if (OUT/'model-receipt.json').exists() else None
static=json.loads((OUT/'static-receipt.json').read_text()) if (OUT/'static-receipt.json').exists() else None
clean=not git('status','--porcelain','--untracked-files=no')
pg_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'pg_read_validation').iterdir() if p.suffix in ('.py','.sql')}
model_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in ROOT.glob('*.py')}
hashes_match=bool(static and native and models and static.get('sourceHashes')==pg_hashes and native.get('sourceHashes')==pg_hashes and models.get('sourceHashes')==model_hashes)
provenance_match=not os.getenv('GITHUB_ACTIONS') or bool(native and models and native.get('sourceHead')==models.get('sourceHead')==os.getenv('SOURCE_HEAD') and native.get('testedCommit')==models.get('testedCommit')==git('rev-parse','HEAD')==os.getenv('GITHUB_SHA'))
native_pass=bool(native and native.get('nativeStatus')=='PASS' and native.get('testMethods')==16 and native.get('failures')==0 and native.get('errors')==0 and native.get('clusterStopped') is True and native.get('temporaryDirectoryRemoved') is True)
summary={'status':'PASS_DISPOSABLE_FIXTURE_ONLY' if clean and paths and hashes_match and provenance_match and static and static.get('status')=='PASS_STATIC_ONLY' and native_pass and models and models['status']=='PASS' and models['testMethods']==85 else 'VALIDATION_HOLD',
         'sourceHead':os.getenv('SOURCE_HEAD'),'baseSource':os.getenv('BASE_SOURCE'),'testedCommit':git('rev-parse','HEAD'),
         'runId':os.getenv('GITHUB_RUN_ID'),'attempt':os.getenv('GITHUB_RUN_ATTEMPT'),
         'event':os.getenv('GITHUB_EVENT_NAME'),'workflow':os.getenv('GITHUB_WORKFLOW'),
         'nativeStatus':native.get('nativeStatus') if native else 'NOT_RUN',
         'nativeMethodsExecuted':native.get('testMethods',0) if native else 0,
         'syntheticModelMethods':models.get('testMethods',0) if models else 0,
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
