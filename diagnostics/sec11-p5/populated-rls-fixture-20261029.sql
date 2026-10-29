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
INSERT INTO sec11_fixture.binding VALUES (1,'with-rights'),(2,'revoked'),(3,'expired'),(4,'wrong-version');
INSERT INTO sec11_fixture.attestation VALUES
 (1,'with-rights','AUTHORIZED','2026-01-01',NULL,1),
 (2,'revoked','AUTHORIZED','2026-01-01',NULL,2),
 (3,'revoked','RESTRICTED','2026-02-01',NULL,2),
 (4,'expired','AUTHORIZED','2026-01-01','2026-03-01',3),
 (5,'wrong-version','AUTHORIZED','2026-01-01',NULL,4);
INSERT INTO sec11_fixture.answer_key VALUES(1,'PRIVATE');
INSERT INTO sec11_fixture.content_target VALUES
 ('with-rights','v1',true),('revoked','v1',true),('expired','v1',true),
 ('wrong-version','v2',true),('incomplete','v1',false),('missing','v1',true);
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
DECLARE name text; got text;
BEGIN
 FOR name IN SELECT unnest(ARRAY['with-rights','missing','revoked','expired','wrong-version','incomplete']) LOOP
   SELECT CASE WHEN t.version_id IS DISTINCT FROM 'v1' OR t.complete IS DISTINCT FROM true THEN 'HOLD'
               WHEN a.id IS NULL THEN 'HOLD'
               WHEN a.state <> 'AUTHORIZED' THEN 'HOLD'
               WHEN a.expires_at IS NOT NULL AND a.expires_at <= '2026-10-29'::timestamptz THEN 'HOLD'
               WHEN b.id IS NULL THEN 'HOLD'
               ELSE 'ELIGIBLE' END
     INTO got
     FROM sec11_fixture.content_target t
     LEFT JOIN LATERAL (
       SELECT * FROM sec11_fixture.attestation x
        WHERE x.content_id=t.content_id
        ORDER BY x.effective_at DESC,x.id DESC LIMIT 1
     ) a ON true
     LEFT JOIN sec11_fixture.binding b ON b.id=a.binding_id AND b.content_id=t.content_id
    WHERE t.content_id=name;
   IF got IS DISTINCT FROM CASE WHEN name='with-rights' THEN 'ELIGIBLE' ELSE 'HOLD' END THEN
     RAISE EXCEPTION 'rights fixture % expected HOLD/ELIGIBLE, got %',name,got;
   END IF;
 END LOOP;
END $$;
RESET ROLE;
ROLLBACK;
-- End: no roles, tables, grants, policies, or data survive a successful run.
