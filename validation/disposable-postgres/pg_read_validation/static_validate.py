"""Syntax and declared fixture-boundary checks, NOT PostgreSQL execution."""
from pathlib import Path
import ast,hashlib,json,re,sys
ROOT=Path(__file__).resolve().parents[1];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'local-pg-runtime/python'))
from pglast import parser,__version__
files=['reader.py','test_native_pg.py','run_native.py','static_validate.py']
for name in files:compile((HERE/name).read_text(),str(HERE/name),'exec')
sql=(HERE/'fixture.sql').read_text();parsed=json.loads(parser.parse_sql_json(sql))
statements=[r['stmt'] for r in parsed['stmts']]
tables=sorted(s['CreateStmt']['relation']['relname'] for s in statements if 'CreateStmt' in s)
assert tables==['asset_catalog','private_answer_keys','public_blobs','readsets','source_index']
rls={kind:sorted(s['AlterTableStmt']['relation']['relname'] for s in statements if 'AlterTableStmt' in s and any(c['AlterTableCmd']['subtype']==kind for c in s['AlterTableStmt']['cmds'])) for kind in ('AT_EnableRowSecurity','AT_ForceRowSecurity')}
assert all(t==tables for t in rls.values())
grants=[s['GrantStmt'] for s in statements if 'GrantStmt'in s and s['GrantStmt'].get('is_grant') and s['GrantStmt']['objtype']=='OBJECT_TABLE']
assert len(grants)==1
grant=grants[0]
assert [p['AccessPriv']['priv_name'] for p in grant['privileges']]==['select']
select_tables=sorted(o['RangeVar']['relname'] for o in grant['objects'])
assert select_tables==['asset_catalog','public_blobs','readsets','source_index']
body=json.loads(parser.parse_sql_json(sql.split('$$')[1]))
queries=[]
for call in ast.walk(ast.parse((HERE/'reader.py').read_text())):
    if isinstance(call,ast.Call) and isinstance(call.func,ast.Attribute) and call.func.attr=='execute' and call.args and isinstance(call.args[0],ast.Constant) and isinstance(call.args[0].value,str):
        index=iter(range(1,100));query=re.sub('%s',lambda _:f'${next(index)}',call.args[0].value)
        parser.parse_sql_json(query);queries.append(query)
planned=[n.name for n in ast.walk(ast.parse((HERE/'test_native_pg.py').read_text())) if isinstance(n,ast.AsyncFunctionDef) and n.name.startswith('test_')]
result={'status':'PASS_STATIC_ONLY','pglast':__version__,'postgresParserVersion':parsed['version'],
        'ddlStatementsParsed':len(statements),'sqlFunctionBodyStatementsParsed':len(body['stmts']),
        'readerStatementTemplatesParsed':len(queries),'pythonFilesCompiled':files,'tablesDeclared':tables,
        'rlsEnableAndForceDeclared':rls,'readerSelectTablesDeclared':select_tables,
        'nativeTestMethodsPlanned':planned,'nativeTestMethodsExecuted':0,
        'scope':'Static syntax/declaration checks only; no RLS/auth/isolation/grant/SQL execution proved',
        'sourceHashes':{name:hashlib.sha256((HERE/name).read_bytes()).hexdigest() for name in files+['fixture.sql']}}
(HERE/'static-receipt.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
print(json.dumps(result,ensure_ascii=False))
