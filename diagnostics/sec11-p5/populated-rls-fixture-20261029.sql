-- SEC-11 ISOLATED FIXTURE CANDIDATE. psql -X -v ON_ERROR_STOP=1 -f <file>
-- Execute ONLY in a newly created, disposable PostgreSQL database as an admin.
-- No production/Supabase deployment target is allowed. All changes ROLLBACK.
\set ON_ERROR_STOP on
BEGIN;
CREATE ROLE sec11_fixture_reader NOLOGIN NOINHERIT NOBYPASSRLS;
CREATE ROLE sec11_fixture_snapshot NOLOGIN NOINHERIT NOBYPASSRLS;
CREATE SCHEMA sec11_fixture;
GRANT USAGE ON SCHEMA sec11_fixture TO sec11_fixture_reader, sec11_fixture_snapshot;
CREATE TABLE sec11_fixture.evidence (
  id integer PRIMARY KEY, learner_id uuid NOT NULL, content_version text NOT NULL);
CREATE TABLE sec11_fixture.binding (
  id integer PRIMARY KEY, content_id text NOT NULL);
CREATE TABLE sec11_fixture.attestation (
  id integer PRIMARY KEY, content_id text NOT NULL,
  state text NOT NULL CHECK (state IN ('AUTHORIZED','RESTRICTED','DENIED','EXPIRED')),
  effective_at timestamptz NOT NULL, expires_at timestamptz,
  binding_id integer REFERENCES sec11_fixture.binding(id));
CREATE TABLE sec11_fixture.answer_key (id integer PRIMARY KEY, answer text NOT NULL);
CREATE TABLE sec11_fixture.content_target (content_id text PRIMARY KEY, version_id text NOT NULL, complete boolean NOT NULL);
INSERT INTO sec11_fixture.evidence VALUES
 (1,'00000000-0000-4000-8000-0000000000a1','v1'),
 (2,'00000000-0000-4000-8000-0000000000b2','v1');
INSERT INTO sec11_fixture.binding VALUES
 (1,'with-rights'),(2,'revoked'),(3,'expired'),(4,'wrong-version'),
 (5,'future-only'),(6,'future-after-restricted'),(7,'future-after-authorized'),
 (8,'effective-boundary'),(9,'expiry-boundary');
INSERT INTO sec11_fixture.attestation VALUES
 (1,'with-rights','AUTHORIZED','2026-01-01 00:00:00+00',NULL,1),
 (2,'revoked','AUTHORIZED','2026-01-01 00:00:00+00',NULL,2),
 (3,'revoked','RESTRICTED','2026-02-01 00:00:00+00',NULL,2),
 (4,'expired','AUTHORIZED','2026-01-01 00:00:00+00','2026-03-01 00:00:00+00',3),
 (5,'wrong-version','AUTHORIZED','2026-01-01 00:00:00+00',NULL,4),
 (6,'future-only','AUTHORIZED','2026-10-29 00:00:01+00',NULL,5),
 (7,'future-after-restricted','RESTRICTED','2026-01-01 00:00:00+00',NULL,6),
 (8,'future-after-restricted','AUTHORIZED','2026-10-29 00:00:01+00',NULL,6),
 (9,'future-after-authorized','AUTHORIZED','2026-01-01 00:00:00+00',NULL,7),
 (10,'future-after-authorized','AUTHORIZED','2026-10-29 00:00:01+00',NULL,7),
 (11,'effective-boundary','AUTHORIZED','2026-10-29 00:00:00+00','2026-10-29 00:00:01+00',8),
 (12,'expiry-boundary','AUTHORIZED','2026-01-01 00:00:00+00','2026-10-29 00:00:00+00',9);
INSERT INTO sec11_fixture.answer_key VALUES(1,'PRIVATE');
INSERT INTO sec11_fixture.content_target VALUES
 ('with-rights','v1',true),('revoked','v1',true),('expired','v1',true),
 ('wrong-version','v2',true),('incomplete','v1',false),('missing','v1',true),
 ('future-only','v1',true),('future-after-restricted','v1',true),
 ('future-after-authorized','v1',true),('effective-boundary','v1',true),
 ('expiry-boundary','v1',true);
ALTER TABLE sec11_fixture.evidence ENABLE ROW LEVEL SECURITY;
ALTER TABLE sec11_fixture.evidence FORCE ROW LEVEL SECURITY;
ALTER TABLE sec11_fixture.binding ENABLE ROW LEVEL SECURITY;
ALTER TABLE sec11_fixture.binding FORCE ROW LEVEL SECURITY;
ALTER TABLE sec11_fixture.attestation ENABLE ROW LEVEL SECURITY;
ALTER TABLE sec11_fixture.attestation FORCE ROW LEVEL SECURITY;
ALTER TABLE sec11_fixture.content_target ENABLE ROW LEVEL SECURITY;
ALTER TABLE sec11_fixture.content_target FORCE ROW LEVEL SECURITY;
ALTER TABLE sec11_fixture.answer_key ENABLE ROW LEVEL SECURITY;
ALTER TABLE sec11_fixture.answer_key FORCE ROW LEVEL SECURITY;
GRANT SELECT ON sec11_fixture.evidence,sec11_fixture.binding TO sec11_fixture_reader;
GRANT SELECT ON sec11_fixture.binding,sec11_fixture.attestation,sec11_fixture.content_target TO sec11_fixture_snapshot;
CREATE POLICY fixture_evidence_select ON sec11_fixture.evidence
 FOR SELECT TO sec11_fixture_reader
 USING (learner_id = nullif(current_setting('request.jwt.claim.sub',true),'')::uuid);
-- Deliberately NO reader SELECT policy on binding.
CREATE POLICY fixture_snapshot_binding ON sec11_fixture.binding
 FOR SELECT TO sec11_fixture_snapshot USING (true);
CREATE POLICY fixture_snapshot_attestation ON sec11_fixture.attestation
 FOR SELECT TO sec11_fixture_snapshot USING (true);
CREATE POLICY fixture_snapshot_target ON sec11_fixture.content_target
 FOR SELECT TO sec11_fixture_snapshot USING (true);

SET LOCAL ROLE sec11_fixture_reader;
SELECT set_config('request.jwt.claim.sub','00000000-0000-4000-8000-0000000000a1',true);
DO $$ BEGIN
 IF (SELECT count(*) FROM sec11_fixture.evidence) <> 1 OR
    (SELECT count(*) FROM sec11_fixture.evidence WHERE id=1) <> 1 OR
    (SELECT count(*) FROM sec11_fixture.evidence WHERE id=2) <> 0 THEN
   RAISE EXCEPTION 'A evidence isolation failed';
 END IF;
 IF (SELECT count(*) FROM sec11_fixture.binding) <> 0 THEN
   RAISE EXCEPTION 'binding RLS failed on populated table';
 END IF;
 BEGIN
   PERFORM 1 FROM sec11_fixture.answer_key;
   RAISE EXCEPTION 'answer-key access unexpectedly succeeded';
 EXCEPTION WHEN insufficient_privilege THEN NULL;
 END;
END $$;
SELECT set_config('request.jwt.claim.sub','00000000-0000-4000-8000-0000000000b2',true);
DO $$ BEGIN
 IF (SELECT count(*) FROM sec11_fixture.evidence) <> 1 OR
    (SELECT count(*) FROM sec11_fixture.evidence WHERE id=2) <> 1 OR
    (SELECT count(*) FROM sec11_fixture.evidence WHERE id=1) <> 0 THEN
   RAISE EXCEPTION 'B evidence isolation failed';
 END IF;
END $$;
RESET ROLE;

-- Test the candidate rights snapshot decision using a distinct, narrowly granted fixture role.
-- This is NOT the deployed server-owned function, JWT authentication, or real policy.
SET LOCAL ROLE sec11_fixture_snapshot;
DO $$
DECLARE
 -- Fixed UTC decision time shared by start/expiry checks; never wall-clock now().
 decision_at CONSTANT timestamptz := '2026-10-29 00:00:00+00'::timestamptz;
 name text; expected text; got text; checked integer := 0;
BEGIN
 FOR name, expected IN SELECT * FROM (VALUES
   ('with-rights','ELIGIBLE'),('missing','HOLD'),('revoked','HOLD'),
   ('expired','HOLD'),('wrong-version','HOLD'),('incomplete','HOLD'),
   ('future-only','HOLD'),('future-after-restricted','HOLD'),
   ('future-after-authorized','HOLD'),('effective-boundary','ELIGIBLE'),
   ('expiry-boundary','HOLD')
 ) AS cases(content_id, verdict) LOOP
   SELECT CASE WHEN t.version_id IS DISTINCT FROM 'v1' OR t.complete IS DISTINCT FROM true THEN 'HOLD'
               WHEN a.id IS NULL THEN 'HOLD'
               WHEN a.state <> 'AUTHORIZED' THEN 'HOLD'
               WHEN a.effective_at IS NULL OR a.effective_at > decision_at THEN 'HOLD'
               WHEN a.expires_at IS NOT NULL AND a.expires_at <= decision_at THEN 'HOLD'
               WHEN b.id IS NULL THEN 'HOLD'
               ELSE 'ELIGIBLE' END
     INTO got
     FROM sec11_fixture.content_target t
     LEFT JOIN LATERAL (
       SELECT * FROM sec11_fixture.attestation x
        WHERE x.content_id=t.content_id
        -- Select first, then validate. Filtering future rows here would allow
        -- fallback to an older approval and violate the fail-closed contract.
        ORDER BY x.effective_at DESC,x.id DESC LIMIT 1
     ) a ON true
     LEFT JOIN sec11_fixture.binding b ON b.id=a.binding_id AND b.content_id=t.content_id
    WHERE t.content_id=name;
   IF got IS DISTINCT FROM expected THEN
     RAISE EXCEPTION 'rights fixture % expected %, got % at %',name,expected,got,decision_at;
   END IF;
   checked := checked + 1;
   RAISE NOTICE 'SYNTHETIC rights fixture %: % at %',name,got,decision_at;
 END LOOP;
 IF checked <> 11 THEN
   RAISE EXCEPTION 'rights fixture case count: expected 11, got %',checked;
 END IF;
 RAISE NOTICE 'SYNTHETIC rights assertions PASS: %; operational permission remains HOLD',checked;
END $$;
RESET ROLE;
ROLLBACK;
-- End: no roles, tables, grants, policies, or data survive a successful run.

