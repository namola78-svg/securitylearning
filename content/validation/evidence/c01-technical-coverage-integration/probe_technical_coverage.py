import json,shutil,sys,tempfile,hashlib,copy
from pathlib import Path
root=Path(sys.argv[1]).resolve();sys.path.insert(0,str(root/'scripts'))
from editorial_validation import validate_editorial
out=[]
for case in ['required_row_removed','all_rows_removed','required_row_replaced_with_valid_duplicate','historical_hold_row_removed','explicit_reference_dangling','uncaptured_row_used_as_proxy']:
 with tempfile.TemporaryDirectory() as tmp:
  target=Path(tmp);shutil.copytree(root/'content',target/'content');name='c04' if case in ['historical_hold_row_removed','uncaptured_row_used_as_proxy'] else 'c12';p=target/'content/drafts/info-process-engineer'/name/'module.json';m=json.loads(p.read_text())
  if case=='required_row_removed':m['technicalSources'].pop(0)
  elif case=='all_rows_removed':m['technicalSources']=[]
  elif case=='required_row_replaced_with_valid_duplicate':
   replacement=copy.deepcopy(m['technicalSources'][1]);replacement['id']='OTHER-CITATION';m['technicalSources'][0]=replacement
  elif case=='historical_hold_row_removed':m['technicalSources']=[t for t in m['technicalSources'] if t['id']!='T-NIST-1']
  elif case=='uncaptured_row_used_as_proxy':m['technicalSources']=[t for t in m['technicalSources'] if t['id']=='T-NIST-1']
  else:m['contentBlocks'][0]['referenceEntityIds'].append('editorial:reference:unlisted-id')
  p.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n');ip=target/'content/CANDIDATE_MODULE_INDEX.json';idx=json.loads(ip.read_text());r=next(r for r in idx['modules'] if r['candidateId']==name.upper());raw=p.read_bytes();r['files']['metadata']['blobSha']=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest();ip.write_text(json.dumps(idx,ensure_ascii=False,indent=2)+'\n')
  result=validate_editorial(target);out.append({'case':case,'status':result['status'],'gates':result['gates']})
Path(sys.argv[2]).write_text(json.dumps(out,indent=2)+'\n');print(json.dumps([{'case':r['case'],'status':r['status'],'gates':{k:g['status'] for k,g in r['gates'].items()}} for r in out]))
