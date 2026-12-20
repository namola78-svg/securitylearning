"""Native PostgreSQL read probe for the five-table disposable fixture ONLY.

Not an adapter for ontology/Supabase and not an authentication implementation.
Reader credentials are supplied by a closed server-side connection factory.
"""
from contextlib import asynccontextmanager
import copy
import hashlib
import psycopg
from manifest_receipts import exact, validate_scope

class PortHold(Exception):
    pass

class LocalPgReader:
    def __init__(self, connect_reader, *, statement_ms=200, lock_ms=100):
        if not callable(connect_reader) or any(type(v) is not int or not 1 <= v <= 1000 for v in (statement_ms,lock_ms)):
            raise ValueError("LOCAL_CONFIGURATION")
        self._connect=connect_reader;self._statement_ms=statement_ms;self._lock_ms=lock_ms

    @asynccontextmanager
    async def _transaction(self, principal):
        connection=await self._connect()
        try:
            await connection.execute("BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY")
            await connection.execute("SELECT set_config('statement_timeout',%s,true), set_config('lock_timeout',%s,true)",
                                     (str(self._statement_ms),str(self._lock_ms)))
            row=await (await connection.execute("SELECT current_user,pg_fixture.actor_id()::text,current_setting('transaction_read_only'),current_setting('transaction_isolation'),pg_current_snapshot()::text")).fetchone()
            if row[0] not in ('sl_reader_a','sl_reader_b') or row[1]!=principal.get('userId') or row[2]!='on' or row[3]!='repeatable read':
                raise PortHold("DB_CONTEXT_MISMATCH")
            yield connection,{'role':row[0],'readOnly':True,'isolation':row[3],'snapshot':row[4]}
        finally:
            try:await connection.rollback()
            finally:await connection.close()

    async def fetch(self,target,principal):
        """Return bounded metadata/raw bytes, never an operational eligibility verdict."""
        try:
            exact(target,"contentId revisionRef programmeId programmeVersionId conceptId eventKind","TARGET_FIELDS")
            target=copy.deepcopy(target);principal=copy.deepcopy(principal)
            validate_scope({**target,'learnerId':principal['userId']})
            async with self._transaction(principal) as (c,meta):
                key=(principal['userId'],target['contentId'],target['revisionRef'])
                row=await (await c.execute("SELECT generation,CASE WHEN octet_length(payload::text)<=262144 THEN payload ELSE NULL END FROM pg_fixture.readsets WHERE learner_id=%s AND content_id=%s AND revision_ref=%s AND event_kind=%s",(*key,target['eventKind']))).fetchone()
                if row is None or row[1] is None:raise PortHold("READSET_UNAVAILABLE")
                catalog=await (await c.execute("SELECT asset_id,asset_revision,sha256,kind FROM pg_fixture.asset_catalog WHERE learner_id=%s AND content_id=%s AND revision_ref=%s ORDER BY asset_id LIMIT 65",key)).fetchall()
                sources=await (await c.execute("SELECT source_ref,sha256 FROM pg_fixture.source_index WHERE learner_id=%s AND content_id=%s AND revision_ref=%s ORDER BY source_ref LIMIT 65",key)).fetchall()
                blobs=await (await c.execute("SELECT asset_id,asset_revision,CASE WHEN octet_length(payload)<=2097152 THEN payload ELSE NULL END FROM pg_fixture.public_blobs WHERE learner_id=%s AND content_id=%s AND revision_ref=%s ORDER BY asset_id LIMIT 65",key)).fetchall()
                if not 1<=len(catalog)<=64 or not 1<=len(sources)<=64 or len(blobs)>64 or any(b[2] is None for b in blobs) or sum(len(b[2]) for b in blobs)>2097152:
                    raise PortHold("LOCAL_READ_BOUND")
                data=copy.deepcopy(row[1]);manifest=data['manifest']
                if any(data['scope'].get(k)!=v for k,v in {**target,'learnerId':principal['userId']}.items()):
                    raise PortHold("TARGET_MISMATCH")
                inventory=[{'id':a[0],'revision':a[1],'sha256':a[2]} for a in catalog]
                expected=sorted((a['id'],a['revision'],a['sha256']) for a in manifest['assets'])
                if sorted((a['id'],a['revision'],a['sha256']) for a in inventory)!=expected:
                    raise PortHold("INVENTORY_INCOMPLETE")
                source_inventory=[{'sourceRef':a[0],'sha256':a[1]} for a in sources]
                if sorted((a['sourceRef'],a['sha256']) for a in data['sourceFacts'])!=sorted(sources):
                    raise PortHold("SOURCE_INVENTORY_INCOMPLETE")
                expected_public={(a[0],a[1]) for a in catalog if a[3] not in ('ANSWER_KEY','RUBRIC')}
                if {(b[0],b[1]) for b in blobs}!=expected_public:
                    raise PortHold("PUBLIC_BLOB_INCOMPLETE")
                hashes={(a[0],a[1]):a[2] for a in catalog}
                if any(hashlib.sha256(bytes(b[2])).hexdigest()!=hashes[(b[0],b[1])] for b in blobs):
                    raise PortHold("PUBLIC_BLOB_DIGEST_MISMATCH")
                return {'metadata':meta,'generation':str(row[0]),'data':data,'inventory':inventory,
                        'sourceInventory':source_inventory,'publicBlobs':{(b[0],b[1]):bytes(b[2]) for b in blobs},
                        'privateGradingRequired':any(a[3] in ('ANSWER_KEY','RUBRIC') for a in catalog),
                        'operationalAllowed':False,'writeAllowed':False,'projectionAllowed':False}
        except PortHold:raise
        except (psycopg.Error,ValueError,TypeError,KeyError):raise PortHold("LOCAL_READ_UNAVAILABLE") from None

    async def __call__(self,target,principal):
        raw=await self.fetch(target,principal)
        if raw['privateGradingRequired']:
            raise PortHold("PRIVATE_GRADING_PORT_UNAVAILABLE")
        # Even a hypothetical ungraded fixture cannot become a canonical adapter.
        raise PortHold("CANONICAL_FACT_ADAPTER_UNIMPLEMENTED")
