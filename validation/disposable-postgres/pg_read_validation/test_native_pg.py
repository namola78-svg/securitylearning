import asyncio
import copy
import os
import unittest
import psycopg
from reader import LocalPgReader, PortHold
from repository_example import create_repository_example
from test_repository_example import repository_fixture

ACTOR_A='00000000-0000-4000-8000-000000000001'
ACTOR_B='00000000-0000-4000-8000-000000000002'
EVENTS=[]

async def connect(user):
    host=os.environ['SL_LOCAL_PG_SOCKET']
    if not host.startswith('/tmp/sl-pg-disposable-') or '/' not in host:
        raise RuntimeError('LOCAL_SOCKET_REQUIRED')
    return await psycopg.AsyncConnection.connect(host=host,port=55477,user=user,dbname='postgres',autocommit=True,connect_timeout=2)

async def seed():
    from psycopg.types.json import Jsonb
    c=await connect('fixture_admin')
    try:
        await c.execute('TRUNCATE pg_fixture.readsets,pg_fixture.asset_catalog,pg_fixture.public_blobs,pg_fixture.source_index,pg_fixture.private_answer_keys')
        for actor in (ACTOR_A,ACTOR_B):
            request,principal,data=repository_fixture()
            manifest=data['manifest'];blobs=data.pop('blobs');data.pop('inventory');data.pop('sourceInventory')
            if actor==ACTOR_B:
                import json
                data=json.loads(json.dumps(data).replace(ACTOR_A,ACTOR_B).replace('session:synthetic','session:synthetic-b'))
            key=(actor,request['contentId'],request['revisionRef'])
            await c.execute('INSERT INTO pg_fixture.readsets VALUES (%s,%s,%s,%s,%s,%s)',(*key,'RESPONSE',9007199254740993,Jsonb(data)))
            for a in manifest['assets']:
                await c.execute('INSERT INTO pg_fixture.asset_catalog VALUES (%s,%s,%s,%s,%s,%s,%s)',(*key,a['id'],a['revision'],a['kind'],a['sha256']))
                raw=blobs[(a['id'],a['revision'])]
                if a['kind'] in ('ANSWER_KEY','RUBRIC'):
                    await c.execute('INSERT INTO pg_fixture.private_answer_keys VALUES (%s,%s,%s,%s,%s)',(*key,a['id'],raw))
                else:
                    await c.execute('INSERT INTO pg_fixture.public_blobs VALUES (%s,%s,%s,%s,%s,%s)',(*key,a['id'],a['revision'],raw))
            for s in data['sourceFacts']:
                await c.execute('INSERT INTO pg_fixture.source_index VALUES (%s,%s,%s,%s,%s)',(*key,s['sourceRef'],s['sha256']))
    finally:await c.close()

class NativePgTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await seed();self.request,self.principal,_=repository_fixture()
        self.reader=LocalPgReader(lambda:connect('sl_reader_a'))

    async def test_metadata_read_real_driver_bigint_no_private_bytes(self):
        raw=await self.reader.fetch(self.request,self.principal)
        self.assertEqual(raw['generation'],'9007199254740993')
        self.assertEqual(raw['metadata']['role'],'sl_reader_a')
        self.assertEqual(raw['metadata']['isolation'],'repeatable read');self.assertTrue(raw['metadata']['readOnly'])
        self.assertEqual(len(raw['inventory']),4);self.assertEqual(len(raw['publicBlobs']),2)
        self.assertTrue(raw['privateGradingRequired'])
        self.assertFalse(any(k[0] in ('asset:key','asset:rubric') for k in raw['publicBlobs']))
        for k in ('operationalAllowed','writeAllowed','projectionAllowed'):self.assertIs(raw[k],False)

    async def test_rls_filters_unqualified_and_other_owner_reads(self):
        async with self.reader._transaction(self.principal) as (c,_):
            for table,count in (('readsets',1),('asset_catalog',4),('source_index',1),('public_blobs',2)):
                # Static allowlist only; never an HTTP-provided identifier.
                rows=await (await c.execute('SELECT learner_id FROM pg_fixture.'+table)).fetchall()
                self.assertEqual(len(rows),count);self.assertTrue(all(str(r[0])==ACTOR_A for r in rows))
            self.assertEqual(await (await c.execute('SELECT content_id FROM pg_fixture.readsets WHERE learner_id=%s',(ACTOR_B,))).fetchall(),[])

    async def test_second_role_reads_only_its_own_rows(self):
        p={**self.principal,'userId':ACTOR_B,'sessionId':'session:synthetic-b'}
        raw=await LocalPgReader(lambda:connect('sl_reader_b')).fetch(self.request,p)
        self.assertEqual(raw['data']['learnerId'],ACTOR_B)
        with self.assertRaisesRegex(PortHold,'DB_CONTEXT_MISMATCH'):await self.reader.fetch(self.request,p)

    async def test_mutable_claim_guc_cannot_switch_actor(self):
        async with self.reader._transaction(self.principal) as (c,_):
            await c.execute("SELECT set_config('request.jwt.claim.sub',%s,true)",(ACTOR_B,))
            actor=await (await c.execute('SELECT pg_fixture.actor_id()::text')).fetchone()
            self.assertEqual(actor[0],ACTOR_A)
            self.assertEqual((await (await c.execute('SELECT count(*) FROM pg_fixture.readsets WHERE learner_id=%s',(ACTOR_B,))).fetchone())[0],0)

    async def test_private_answer_key_select_denied(self):
        with self.assertRaises(psycopg.errors.InsufficientPrivilege) as caught:
            async with self.reader._transaction(self.principal) as (c,_):await c.execute('SELECT * FROM pg_fixture.private_answer_keys')
        EVENTS.append({'check':'private_key_select','sqlstate':caught.exception.sqlstate})
        self.assertEqual(caught.exception.sqlstate,'42501')
        await self.reader.fetch(self.request,self.principal)

    async def test_reader_no_role_switch_or_rls_disable(self):
        for query in ('SET ROLE sl_reader_b','SET ROLE sl_fixture_owner'):
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                async with self.reader._transaction(self.principal) as (c,_):await c.execute(query)
        with self.assertRaises(psycopg.errors.InsufficientPrivilege):
            async with self.reader._transaction(self.principal) as (c,_):
                await c.execute('SET LOCAL row_security=off');await c.execute('SELECT * FROM pg_fixture.readsets')

    async def test_reader_dml_denied_even_in_read_write_session(self):
        c=await connect('sl_reader_a')
        try:
            for query in ('DELETE FROM pg_fixture.readsets','UPDATE pg_fixture.readsets SET generation=generation+1','TRUNCATE pg_fixture.readsets'):
                with self.assertRaises(psycopg.errors.InsufficientPrivilege) as caught:await c.execute(query)
                EVENTS.append({'check':'limited_reader_write','sqlstate':caught.exception.sqlstate})
        finally:await c.close()

    async def test_engine_read_only_blocks_privileged_write(self):
        c=await connect('fixture_admin')
        try:
            await c.execute('BEGIN READ ONLY')
            with self.assertRaises(psycopg.errors.ReadOnlySqlTransaction) as caught:await c.execute('UPDATE pg_fixture.readsets SET generation=generation+1')
            self.assertEqual(caught.exception.sqlstate,'25006');EVENTS.append({'check':'read_only_engine','sqlstate':'25006'})
            await c.rollback()
        finally:await c.close()

    async def test_repeatable_read_keeps_old_generation_and_catalog(self):
        admin=await connect('fixture_admin')
        try:
            async with self.reader._transaction(self.principal) as (c,meta):
                before=(await (await c.execute('SELECT generation FROM pg_fixture.readsets')).fetchone())[0]
                count_before=(await (await c.execute('SELECT count(*) FROM pg_fixture.asset_catalog')).fetchone())[0]
                await admin.execute('UPDATE pg_fixture.readsets SET generation=generation+1 WHERE learner_id=%s',(ACTOR_A,))
                await admin.execute("INSERT INTO pg_fixture.asset_catalog SELECT learner_id,content_id,revision_ref,'asset:new','r1','EXPLANATION',repeat('a',64) FROM pg_fixture.readsets WHERE learner_id=%s",(ACTOR_A,))
                after=(await (await c.execute('SELECT generation FROM pg_fixture.readsets')).fetchone())[0]
                count_after=(await (await c.execute('SELECT count(*) FROM pg_fixture.asset_catalog')).fetchone())[0]
                self.assertEqual(before,after);self.assertEqual(count_before,count_after)
            async with self.reader._transaction(self.principal) as (c,_):
                self.assertEqual((await (await c.execute('SELECT generation FROM pg_fixture.readsets')).fetchone())[0],before+1)
                self.assertEqual((await (await c.execute('SELECT count(*) FROM pg_fixture.asset_catalog')).fetchone())[0],count_before+1)
        finally:await admin.close()

    async def test_read_committed_control_observes_intervening_commit(self):
        c=await connect('sl_reader_a');admin=await connect('fixture_admin')
        try:
            await c.execute('BEGIN ISOLATION LEVEL READ COMMITTED READ ONLY')
            first=(await (await c.execute('SELECT generation FROM pg_fixture.readsets')).fetchone())[0]
            await admin.execute('UPDATE pg_fixture.readsets SET generation=generation+1 WHERE learner_id=%s',(ACTOR_A,))
            second=(await (await c.execute('SELECT generation FROM pg_fixture.readsets')).fetchone())[0]
            self.assertEqual(second,first+1)
        finally:await c.rollback();await c.close();await admin.close()

    async def test_inventory_and_source_omission_hold(self):
        admin=await connect('fixture_admin')
        try:
            await admin.execute("DELETE FROM pg_fixture.asset_catalog WHERE learner_id=%s AND asset_id='asset:rubric'",(ACTOR_A,))
            with self.assertRaisesRegex(PortHold,'INVENTORY_INCOMPLETE'):await self.reader.fetch(self.request,self.principal)
            await seed()
            await admin.execute('DELETE FROM pg_fixture.source_index WHERE learner_id=%s',(ACTOR_A,))
            with self.assertRaises(PortHold):await self.reader.fetch(self.request,self.principal)
        finally:await admin.close()

    async def test_public_bytes_tamper_hold(self):
        admin=await connect('fixture_admin')
        try:
            await admin.execute("UPDATE pg_fixture.public_blobs SET payload=%s WHERE learner_id=%s AND asset_id='asset:body'",(b'tampered',ACTOR_A))
            with self.assertRaisesRegex(PortHold,'PUBLIC_BLOB_DIGEST_MISMATCH'):await self.reader.fetch(self.request,self.principal)
        finally:await admin.close()

    async def test_statement_timeout_then_new_read_healthy(self):
        with self.assertRaises(psycopg.errors.QueryCanceled) as caught:
            async with LocalPgReader(lambda:connect('sl_reader_a'),statement_ms=20)._transaction(self.principal) as (c,_):await c.execute('SELECT pg_sleep(0.2)')
        self.assertEqual(caught.exception.sqlstate,'57014');EVENTS.append({'check':'statement_timeout','sqlstate':'57014'})
        await self.reader.fetch(self.request,self.principal)

    async def test_lock_timeout_then_new_read_healthy(self):
        admin=await connect('fixture_admin')
        try:
            await admin.execute('BEGIN');await admin.execute('LOCK TABLE pg_fixture.readsets IN ACCESS EXCLUSIVE MODE')
            with self.assertRaises(psycopg.errors.LockNotAvailable) as caught:
                async with LocalPgReader(lambda:connect('sl_reader_a'),lock_ms=20)._transaction(self.principal) as (c,_):await c.execute('SELECT * FROM pg_fixture.readsets')
            self.assertEqual(caught.exception.sqlstate,'55P03');EVENTS.append({'check':'lock_timeout','sqlstate':'55P03'})
            with self.assertRaises(PortHold):await LocalPgReader(lambda:connect('sl_reader_a'),lock_ms=20).fetch(self.request,self.principal)
            await admin.rollback()
            await self.reader.fetch(self.request,self.principal)
        finally:await admin.rollback();await admin.close()

    async def test_missing_private_grading_port_keeps_repository_hold(self):
        with self.assertRaisesRegex(PortHold,'PRIVATE_GRADING_PORT_UNAVAILABLE'):await self.reader(self.request,self.principal)
        async def auth():return copy.deepcopy(self.principal)
        clock=iter([1000,1000,1100])
        model=create_repository_example(read_principal=auth,read_set=self.reader,now=lambda:next(clock),max_age_ms=300,read_timeout_ms=1000)
        result=await model(self.request)
        self.assertEqual(result['modelDecision'],'HOLD')
        for key in ('operationalAllowed','writeAllowed','projectionAllowed'):self.assertIs(result[key],False)

    async def test_role_flags_rls_and_catalog_grants(self):
        admin=await connect('fixture_admin')
        try:
            flags=await (await admin.execute("SELECT rolname,rolsuper,rolbypassrls,rolinherit,rolcreatedb,rolcreaterole FROM pg_roles WHERE rolname IN ('sl_reader_a','sl_reader_b') ORDER BY rolname")).fetchall()
            self.assertEqual(len(flags),2);self.assertTrue(all(not any(row[1:]) for row in flags))
            rls=await (await admin.execute("SELECT relname,relrowsecurity,relforcerowsecurity FROM pg_class WHERE relnamespace='pg_fixture'::regnamespace AND relkind='r'")).fetchall()
            self.assertEqual(len(rls),5);self.assertTrue(all(row[1] and row[2] for row in rls))
            granted=await (await admin.execute("SELECT has_table_privilege('sl_reader_a','pg_fixture.readsets','SELECT'),has_table_privilege('sl_reader_a','pg_fixture.readsets','INSERT'),has_table_privilege('sl_reader_a','pg_fixture.private_answer_keys','SELECT')")).fetchone()
            self.assertEqual(granted,(True,False,False))
        finally:await admin.close()
