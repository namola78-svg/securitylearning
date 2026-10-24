"""Linux harness. Starts a fresh non-root, socket-only disposable PG if allowed.

Uses a pinned local binary package and psycopg target installation. Never
accepts an external DSN or host. No existing PostgreSQL cluster is contacted.
"""
from pathlib import Path
import ast,asyncio,base64,hashlib,io,json,os,shutil,subprocess,sys,tarfile,tempfile,unittest
from datetime import datetime
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parents[1]
HERE=Path(__file__).resolve().parent
RUNTIME=ROOT/'local-pg-runtime'
sys.path[:0]=[str(RUNTIME/'python'),str(ROOT),str(HERE)]
import psycopg

def main():
    receipt=json.loads((RUNTIME/'package-receipt.json').read_text())[0]
    locked=json.loads((ROOT/'runtime-lock.json').read_text())
    if any(receipt.get(key)!=value for key,value in locked.items()):raise RuntimeError('PINNED_RUNTIME_REQUIRED')
    archive=RUNTIME/'packages'/receipt['filename']
    archive_bytes=archive.read_bytes()
    sha512='sha512-'+base64.b64encode(hashlib.sha512(archive_bytes).digest()).decode()
    if sha512!=locked['integrity'] or hashlib.sha1(archive_bytes).hexdigest()!=locked['shasum']:raise RuntimeError('PACKAGE_DIGEST_MISMATCH')
    record={'scope':'Native PostgreSQL on a disposable local synthetic five-table fixture; no ontology/Supabase adapter',
            'observedAt':datetime.now(ZoneInfo('Asia/Seoul')).isoformat(),'package':{k:receipt[k] for k in ('name','version','shasum','integrity')},
            'psycopg':psycopg.__version__,'remoteDatabaseAccess':False,'operationalAllowed':False}
    record.update(sourceHead=os.getenv('SOURCE_HEAD'),testedCommit=os.getenv('GITHUB_SHA'),
                  runId=os.getenv('GITHUB_RUN_ID'),runAttempt=os.getenv('GITHUB_RUN_ATTEMPT'),
                  sourceHashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(HERE.iterdir()) if p.suffix in ('.py','.sql')})
    planned=[n.name for n in ast.walk(ast.parse((HERE/'test_native_pg.py').read_text())) if isinstance(n,ast.AsyncFunctionDef) and n.name.startswith('test_')]
    record['plannedTestMethods']=len(planned)
    if len(planned)!=16:raise RuntimeError('EXPECTED_16_NATIVE_METHODS')
    record['uidMap']=Path('/proc/self/uid_map').read_text().strip()
    record['gidMap']=Path('/proc/self/gid_map').read_text().strip()
    def mapped(mapping,identity):
        return any(int(row.split()[0])<=identity<int(row.split()[0])+int(row.split()[2]) for row in mapping.splitlines())
    if os.geteuid()==0 and not (mapped(record['uidMap'],65534) and mapped(record['gidMap'],65534)):
        record.update(nativeStatus='NOT_RUN_ENVIRONMENT_HOLD',testMethods=0,failures=None,errors=None,
                      reason='Only UID/GID 0 is mapped; non-root PostgreSQL identity unavailable. No root-guard bypass attempted.',
                      clusterStarted=False,clusterStopped=True,temporaryDirectoryCreated=False,temporaryDirectoryRemoved=True)
        (HERE/'native-results.txt').write_text('NOT_RUN_ENVIRONMENT_HOLD\n0 database tests executed; '+str(len(planned))+' planned methods.\nNo PostgreSQL server initialized or started.\n')
        (HERE/'native-receipt.json').write_text(json.dumps(record,ensure_ascii=False,indent=2))
        print(json.dumps(record,ensure_ascii=False));raise SystemExit(2)
    folder=Path(tempfile.mkdtemp(prefix='sl-pg-disposable-'))
    record['temporaryDirectoryCreated']=True
    started=False;result=None
    logs=[]
    native=folder/'package/native'
    env=dict(os.environ);env['LC_ALL']='C';env['LD_LIBRARY_PATH']=str(native/'lib')
    def as_nobody(*args):
        command=(['runuser','-u','nobody','--'] if os.geteuid()==0 else [])+list(map(str,args))
        r=subprocess.run(command,cwd=folder,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=30)
        logs.append(r.stdout)
        if r.returncode:raise RuntimeError('LOCAL_PROCESS_FAILED: '+r.stdout[-1800:])
        return r.stdout
    try:
        with tarfile.open(archive) as tar:tar.extractall(folder,filter='data')
        socket=folder/'sock';socket.mkdir()
        if os.geteuid()==0:
            for base,dirs,files in os.walk(folder):
                os.chown(base,65534,65534)
                for name in files:os.chown(Path(base)/name,65534,65534,follow_symlinks=False)
        folder.chmod(0o700);socket.chmod(0o700)
        record['binaryVersion']=as_nobody(native/'bin/postgres','--version').strip()
        data=folder/'data'
        as_nobody(native/'bin/initdb','-D',data,'-U','fixture_admin','--auth=trust','--no-locale','--encoding=UTF8')
        config="\nlisten_addresses = ''\nunix_socket_directories = '"+str(socket)+"'\nunix_socket_permissions = 0700\nport = 55477\nmax_connections = 12\nshared_buffers = '16MB'\nfsync = off\nlog_statement = 'none'\n"
        with (data/'postgresql.conf').open('a') as f:f.write(config)
        as_nobody(native/'bin/pg_ctl','-D',data,'-l',folder/'server.log','-w','-t','15','start');started=True
        os.environ['SL_LOCAL_PG_SOCKET']=str(socket)
        async def setup():
            async with await psycopg.AsyncConnection.connect(host=str(socket),port=55477,user='fixture_admin',dbname='postgres',autocommit=True) as c:
                await c.execute((HERE/'fixture.sql').read_text())
                row=await (await c.execute("SELECT version(),current_setting('listen_addresses'),current_setting('unix_socket_permissions')")).fetchone()
                record.update(serverVersion=row[0],listenAddresses=row[1],socketPermissions=row[2])
        asyncio.run(setup())
        suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_native_pg.py')
        if suite.countTestCases()!=16:raise RuntimeError('EXPECTED_16_NATIVE_CASES')
        stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
        (HERE/'native-results.txt').write_text(stream.getvalue())
        import test_native_pg
        complete=result.wasSuccessful() and not (result.skipped or result.expectedFailures or result.unexpectedSuccesses)
        record.update(nativeStatus='PASS' if complete else 'FAIL',clusterStarted=True,testMethods=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),expectedFailures=len(result.expectedFailures),unexpectedSuccesses=len(result.unexpectedSuccesses),sqlstateChecks=test_native_pg.EVENTS)
    except Exception as error:
        record['harnessError']=str(error)
        record['nativeStatus']='HARNESS_FAILURE'
        record.setdefault('testMethods',0)
        raise
    finally:
        # A start command can fail after spawning a postmaster: check our own
        # fresh data directory, and preserve it if shutdown cannot be proved.
        record['clusterStopped']=False
        try:
            if started or (folder/'data/postmaster.pid').exists():
                as_nobody(native/'bin/pg_ctl','-D',folder/'data','-w','-t','15','-m','immediate','stop')
            record['clusterStopped']=not (folder/'data/postmaster.pid').exists()
        except Exception as error:
            record['cleanupError']=type(error).__name__
        if record['clusterStopped']:
            shutil.rmtree(folder)
        else:
            record['nativeStatus']='CLEANUP_HOLD'
        record['temporaryDirectoryRemoved']=not folder.exists()
        os.environ.pop('SL_LOCAL_PG_SOCKET',None)
        record['processLogSha256']=hashlib.sha256(''.join(logs).encode()).hexdigest()
        (HERE/'native-receipt.json').write_text(json.dumps(record,ensure_ascii=False,indent=2))
    print(json.dumps(record,ensure_ascii=False))
    if result is None or record.get('nativeStatus')!='PASS' or not record['clusterStopped'] or not record['temporaryDirectoryRemoved']:raise SystemExit(1)

if __name__=='__main__':main()
