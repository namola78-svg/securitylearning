"""Mutation probes on disposable copies; original inputs remain unchanged."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


ROOT=Path(__file__).resolve().parents[4]
PACKAGE='content/drafts/info-process-industrial-engineer/tables-keys'


def main():
    original={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in ROOT.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    results=[]
    for name in ['disconnected-relation','rights-promotion','programme-type','question-count','incorrect-sql-expectation','context-target-change']:
        with tempfile.TemporaryDirectory(prefix='tables-keys-probe-') as temp:
            copy=Path(temp)/'repo';shutil.copytree(ROOT,copy,ignore=shutil.ignore_patterns('__pycache__','.git'))
            base=copy/PACKAGE;package_path=base/'learning-package.json';package=json.loads(package_path.read_text())
            changed=None;mutation=None
            if name=='disconnected-relation':package['relations'][0]['target']='editorial:objective:00000000-0000-0000-0000-000000000001'
            elif name=='rights-promotion':package['assetReviewRecords'][0]['status']='APPROVED'
            elif name=='programme-type':
                changed=copy/'content/SEVEN_PROGRAMME_CONTENT_STATUS_20261025_V5.json';mutation=json.loads(changed.read_text())
                next(r for r in mutation['programmes'] if r['programmeId']=='prog:sw_weakness_diagnostician')['type']='credential'
            elif name=='question-count':
                changed=base/'practice.ko.json';mutation=json.loads(changed.read_text());mutation['questions'].pop()
            elif name=='incorrect-sql-expectation':
                changed=base/'lab-cases.json';mutation=json.loads(changed.read_text())
                mutation['cases'][5]['expectedAccepted']=True;mutation['cases'][5]['expectedErrorName']=None
            else:
                changed=base/'concept-connections.json';mutation=json.loads(changed.read_text())
                mutation['connections'][0]['target']='editorial:concept:00000000-0000-0000-0000-000000000001'
            if changed:
                changed.write_text(json.dumps(mutation,ensure_ascii=False,indent=2)+'\n')
                # Refresh transport hashes so the probe reaches the semantic guard.
                if changed.parent==base:
                    for entry in package['files']:
                        if entry['path']==changed.name:entry['sha256']=hashlib.sha256(changed.read_bytes()).hexdigest()
            package_path.write_text(json.dumps(package,ensure_ascii=False,indent=2)+'\n')
            process=subprocess.run([sys.executable,str(copy/'content/validation/evidence/tables-keys-basics/review_package.py'),'--root',str(copy)],text=True,capture_output=True)
            output=json.loads(process.stdout)
            assert process.returncode==1 and output['status']=='FAIL',(name,process.returncode,output)
            results.append({'probe':name,'exitCode':process.returncode,'observedStatus':output['status'],'errorType':output['errorType'],'semanticGuardReachedAfterHashRefresh':True,'passed':True})
    changed=[name for name,digest in original.items() if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest]
    assert changed==[],changed
    return {'status':'PASS','probes':results,'originalInputsChanged':changed,'scope':'TEMPORARY_MUTATIONS_ONLY','publishable':False}


if __name__=='__main__':
    print(json.dumps(main(),ensure_ascii=False,indent=2))
