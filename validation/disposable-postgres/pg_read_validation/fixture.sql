-- DISPOSABLE LOCAL SYNTHETIC CLUSTER ONLY. Not a production migration.
CREATE ROLE sl_fixture_owner NOLOGIN NOINHERIT NOSUPERUSER NOBYPASSRLS;
CREATE ROLE sl_reader_a LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
CREATE ROLE sl_reader_b LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
CREATE SCHEMA pg_fixture AUTHORIZATION sl_fixture_owner;
REVOKE ALL ON SCHEMA pg_fixture FROM PUBLIC;
GRANT USAGE ON SCHEMA pg_fixture TO sl_reader_a, sl_reader_b;
CREATE FUNCTION pg_fixture.actor_id() RETURNS uuid
LANGUAGE sql STABLE SECURITY INVOKER SET search_path = '' AS $$
 SELECT CASE current_user
  WHEN 'sl_reader_a' THEN '00000000-0000-4000-8000-000000000001'::uuid
  WHEN 'sl_reader_b' THEN '00000000-0000-4000-8000-000000000002'::uuid
  ELSE NULL::uuid END
$$;
ALTER FUNCTION pg_fixture.actor_id() OWNER TO sl_fixture_owner;
REVOKE ALL ON FUNCTION pg_fixture.actor_id() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION pg_fixture.actor_id() TO sl_reader_a, sl_reader_b;
CREATE TABLE pg_fixture.readsets (
 learner_id uuid NOT NULL, content_id text NOT NULL, revision_ref text NOT NULL,
 event_kind text NOT NULL, generation bigint NOT NULL CHECK (generation >= 0),
 payload jsonb NOT NULL,
 PRIMARY KEY (learner_id, content_id, revision_ref, event_kind)
);
CREATE TABLE pg_fixture.asset_catalog (
 learner_id uuid NOT NULL, content_id text NOT NULL, revision_ref text NOT NULL,
 asset_id text NOT NULL, asset_revision text NOT NULL, kind text NOT NULL,
 sha256 text NOT NULL,
 PRIMARY KEY (learner_id, content_id, revision_ref, asset_id)
);
CREATE TABLE pg_fixture.public_blobs (
 learner_id uuid NOT NULL, content_id text NOT NULL, revision_ref text NOT NULL,
 asset_id text NOT NULL, asset_revision text NOT NULL, payload bytea NOT NULL,
 PRIMARY KEY (learner_id, content_id, revision_ref, asset_id)
);
CREATE TABLE pg_fixture.source_index (
 learner_id uuid NOT NULL, content_id text NOT NULL, revision_ref text NOT NULL,
 source_ref text NOT NULL, sha256 text NOT NULL,
 PRIMARY KEY (learner_id, content_id, revision_ref, source_ref)
);
CREATE TABLE pg_fixture.private_answer_keys (
 learner_id uuid NOT NULL, content_id text NOT NULL, revision_ref text NOT NULL,
 asset_id text NOT NULL, payload bytea NOT NULL,
 PRIMARY KEY (learner_id, content_id, revision_ref, asset_id)
);
ALTER TABLE pg_fixture.readsets OWNER TO sl_fixture_owner;
ALTER TABLE pg_fixture.asset_catalog OWNER TO sl_fixture_owner;
ALTER TABLE pg_fixture.public_blobs OWNER TO sl_fixture_owner;
ALTER TABLE pg_fixture.source_index OWNER TO sl_fixture_owner;
ALTER TABLE pg_fixture.private_answer_keys OWNER TO sl_fixture_owner;
ALTER TABLE pg_fixture.readsets ENABLE ROW LEVEL SECURITY;
ALTER TABLE pg_fixture.readsets FORCE ROW LEVEL SECURITY;
ALTER TABLE pg_fixture.asset_catalog ENABLE ROW LEVEL SECURITY;
ALTER TABLE pg_fixture.asset_catalog FORCE ROW LEVEL SECURITY;
ALTER TABLE pg_fixture.public_blobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE pg_fixture.public_blobs FORCE ROW LEVEL SECURITY;
ALTER TABLE pg_fixture.source_index ENABLE ROW LEVEL SECURITY;
ALTER TABLE pg_fixture.source_index FORCE ROW LEVEL SECURITY;
ALTER TABLE pg_fixture.private_answer_keys ENABLE ROW LEVEL SECURITY;
ALTER TABLE pg_fixture.private_answer_keys FORCE ROW LEVEL SECURITY;
CREATE POLICY own_readsets ON pg_fixture.readsets FOR SELECT TO sl_reader_a, sl_reader_b
 USING (learner_id = pg_fixture.actor_id());
CREATE POLICY own_catalog ON pg_fixture.asset_catalog FOR SELECT TO sl_reader_a, sl_reader_b
 USING (learner_id = pg_fixture.actor_id());
CREATE POLICY own_blobs ON pg_fixture.public_blobs FOR SELECT TO sl_reader_a, sl_reader_b
 USING (learner_id = pg_fixture.actor_id());
CREATE POLICY own_sources ON pg_fixture.source_index FOR SELECT TO sl_reader_a, sl_reader_b
 USING (learner_id = pg_fixture.actor_id());
-- No policy or SELECT grant for private_answer_keys.
GRANT SELECT ON pg_fixture.readsets, pg_fixture.asset_catalog,
 pg_fixture.public_blobs, pg_fixture.source_index TO sl_reader_a, sl_reader_b;
