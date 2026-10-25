"""One fixed teaching program, launched twice; no external commands or files."""
import json,os,sys
request=json.loads(sys.stdin.readline())
if set(request)!={'label','exitCode'} or request['label'] not in {'alpha','beta'} or type(request['exitCode']) is not int or request['exitCode'] not in {0,7}:
    raise ValueError('INVALID_FIXED_LAB_REQUEST')
print(json.dumps({'label':request['label'],'pid':os.getpid(),'parentPid':os.getppid()},sort_keys=True),flush=True)
raise SystemExit(request['exitCode'])
