-- REVIEW-ONLY SQL DESIGN. DO NOT EXECUTE.
-- Additive contract proposal over POSTGRES_SCHEMA_DRAFT.sql; not a migration.
-- No database was connected. Review object names, grants, locking, and RLS before implementation.

-- Cross-table identity makes subject/object kinds and dataset lanes FK-checkable.
CREATE TYPE ontology.dataset_lane AS ENUM ('SYNTHETIC', 'OPERATIONAL');
CREATE TYPE ontology.entity_kind AS ENUM (
  'credential', 'program', 'credential_version', 'authority', 'domain',
  'subject', 'topic', 'exam_item', 'concept', 'source_document',
  'source_locator', 'content', 'skill', 'role'
);

CREATE TABLE ontology.entity_registry (
  entity_id text PRIMARY KEY,
  entity_kind ontology.entity_kind NOT NULL,
  dataset_lane ontology.dataset_lane NOT NULL,
  registered_at timestamptz NOT NULL DEFAULT clock_timestamp(),
  UNIQUE (entity_id, entity_kind, dataset_lane)
);
-- Trusted repository inserts the identity and its typed row in one transaction;
-- uniqueness is global across entity kinds and lanes. Endpoint assertions may
-- reference only registered identities through the composite foreign keys.

-- New contract versions are immutable. A semantic direction change creates a
-- new version/digest; old assertions keep their original version and review.
CREATE TABLE ontology.relation_type_contract (
  relation_type_id text NOT NULL,
  contract_version integer NOT NULL CHECK (contract_version > 0),
  subject_kind ontology.entity_kind NOT NULL,
  object_kind ontology.entity_kind NOT NULL,
  direction_definition text NOT NULL,
  contract_digest text NOT NULL,
  symmetric boolean NOT NULL DEFAULT false,
  transitive boolean NOT NULL DEFAULT false,
  acyclic boolean NOT NULL DEFAULT false,
  -- Only an approved immutable contract is inserted into this runtime registry.
  review_state ontology.review_state NOT NULL CHECK (review_state = 'PUBLISHABLE'),
  PRIMARY KEY (relation_type_id, contract_version),
  UNIQUE (relation_type_id, contract_version, contract_digest)
);

CREATE OR REPLACE FUNCTION ontology.reject_relation_contract_mutation()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION 'RELATION_TYPE_CONTRACT_IMMUTABLE_CREATE_NEW_VERSION' USING ERRCODE = '55000';
END $$;
CREATE TRIGGER relation_type_contract_immutable
BEFORE UPDATE OR DELETE ON ontology.relation_type_contract
FOR EACH ROW EXECUTE FUNCTION ontology.reject_relation_contract_mutation();

CREATE TABLE ontology.typed_relation_assertion (
  relation_id text PRIMARY KEY,
  relation_type_id text NOT NULL,
  contract_version integer NOT NULL,
  contract_digest text NOT NULL,
  subject_id text NOT NULL,
  subject_kind ontology.entity_kind NOT NULL,
  object_id text NOT NULL,
  object_kind ontology.entity_kind NOT NULL,
  dataset_lane ontology.dataset_lane NOT NULL,
  origin text NOT NULL CHECK (origin IN ('human', 'automated', 'imported')),
  review_state ontology.review_state NOT NULL DEFAULT 'PROPOSED',
  source_locator_id text REFERENCES ontology.source_locator,
  reviewer_id text,
  rationale text,
  confidence numeric(4,3) CHECK (confidence IS NULL OR confidence BETWEEN 0 AND 1),
  valid_from date,
  valid_to date,
  row_version bigint NOT NULL DEFAULT 1,
  created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
  CHECK (subject_id <> object_id),
  CHECK (valid_to IS NULL OR valid_from IS NULL OR valid_to > valid_from),
  FOREIGN KEY (subject_id, subject_kind, dataset_lane)
    REFERENCES ontology.entity_registry(entity_id, entity_kind, dataset_lane),
  FOREIGN KEY (object_id, object_kind, dataset_lane)
    REFERENCES ontology.entity_registry(entity_id, entity_kind, dataset_lane),
  FOREIGN KEY (relation_type_id, contract_version, contract_digest)
    REFERENCES ontology.relation_type_contract(relation_type_id, contract_version, contract_digest)
);

CREATE TABLE ontology.assertion_source (
  relation_id text NOT NULL REFERENCES ontology.typed_relation_assertion,
  locator_id text NOT NULL REFERENCES ontology.source_locator,
  evidence_note text,
  PRIMARY KEY (relation_id, locator_id)
);

-- Version-pinned, typed successor for the baseline untyped mapping row. The
-- ExamItem remains owned by one credential version; the Concept remains shared.
CREATE TABLE ontology.typed_credential_concept_mapping (
  mapping_id text PRIMARY KEY,
  exam_item_id text NOT NULL REFERENCES ontology.exam_item,
  concept_id text NOT NULL REFERENCES ontology.concept,
  exam_item_kind ontology.entity_kind NOT NULL DEFAULT 'exam_item' CHECK (exam_item_kind = 'exam_item'),
  concept_kind ontology.entity_kind NOT NULL DEFAULT 'concept' CHECK (concept_kind = 'concept'),
  dataset_lane ontology.dataset_lane NOT NULL,
  mapping_kind text NOT NULL CHECK (mapping_kind IN ('IDENTICAL_SCOPE', 'OVERLAPPING_SCOPE', 'PREREQUISITE', 'RELATED', 'CONTRADICTORY', 'UNRESOLVED')),
  origin text NOT NULL CHECK (origin IN ('human', 'automated', 'imported')),
  review_state ontology.review_state NOT NULL DEFAULT 'PROPOSED',
  source_locator_id text REFERENCES ontology.source_locator,
  reviewer_id text,
  rationale text,
  valid_from date,
  valid_to date,
  row_version bigint NOT NULL DEFAULT 1,
  CHECK (valid_to IS NULL OR valid_from IS NULL OR valid_to > valid_from),
  FOREIGN KEY (exam_item_id, exam_item_kind, dataset_lane)
    REFERENCES ontology.entity_registry(entity_id, entity_kind, dataset_lane),
  FOREIGN KEY (concept_id, concept_kind, dataset_lane)
    REFERENCES ontology.entity_registry(entity_id, entity_kind, dataset_lane)
);

CREATE OR REPLACE FUNCTION ontology.enforce_mapping_lane_and_approval()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.review_state = 'PUBLISHABLE' THEN
    IF NEW.dataset_lane <> 'OPERATIONAL' THEN
      RAISE EXCEPTION 'SYNTHETIC_PUBLICATION_BLOCKED' USING ERRCODE = '42501';
    END IF;
    IF NEW.origin = 'automated' AND NOT EXISTS (
      SELECT 1 FROM ontology.review_transition t
       WHERE t.entity_kind = 'typed_credential_concept_mapping'
         AND t.entity_id = NEW.mapping_id AND t.to_state = 'EXPERT_APPROVED'
         AND t.actor_id = NEW.reviewer_id
    ) THEN
      RAISE EXCEPTION 'UNREVIEWED_MAPPING_NOT_PUBLISHABLE' USING ERRCODE = '42501';
    END IF;
  END IF;
  RETURN NEW;
END $$;

CREATE TABLE ontology.review_transition (
  transition_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  entity_kind text NOT NULL,
  entity_id text NOT NULL,
  from_state ontology.review_state NOT NULL,
  to_state ontology.review_state NOT NULL,
  actor_id text NOT NULL,
  rationale text NOT NULL,
  happened_at timestamptz NOT NULL DEFAULT clock_timestamp(),
  source_locator_id text REFERENCES ontology.source_locator
);

-- The baseline source table has dates and rights but no verification/currentness
-- state. These are source-record fields, distinct from re-use authorization.
ALTER TABLE ontology.source_document
  ADD COLUMN source_review_state text NOT NULL DEFAULT 'UNVERIFIED'
    CHECK (source_review_state IN ('UNVERIFIED', 'SOURCE_VERIFIED', 'WITHDRAWN')),
  ADD COLUMN source_reviewed_at timestamptz,
  ADD COLUMN recheck_due date;

-- Ensure an ExamItem subject, when present, belongs to the same exact version.
ALTER TABLE ontology.subject
  ADD CONSTRAINT subject_id_version_unique UNIQUE (subject_id, credential_version_id);
ALTER TABLE ontology.exam_item
  ADD CONSTRAINT exam_item_subject_same_version
  FOREIGN KEY (subject_id, credential_version_id)
  REFERENCES ontology.subject(subject_id, credential_version_id);

CREATE OR REPLACE FUNCTION ontology.enforce_mapping_version_and_source()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  cv ontology.credential_version%ROWTYPE;
  src ontology.source_document%ROWTYPE;
  item_source text;
BEGIN
  IF TG_TABLE_NAME = 'credential_concept_mapping' AND NEW.review_state = 'PUBLISHABLE' THEN
    RAISE EXCEPTION 'USE_TYPED_CREDENTIAL_CONCEPT_MAPPING' USING ERRCODE = '55000';
  END IF;
  SELECT v.* INTO STRICT cv
    FROM ontology.exam_item i
    JOIN ontology.credential_version v USING (credential_version_id)
   WHERE i.exam_item_id = NEW.exam_item_id;
  IF NEW.review_state = 'PUBLISHABLE' THEN
    IF NEW.valid_from IS NULL OR NEW.valid_to IS NULL
       OR NEW.valid_from < cv.valid_from OR NEW.valid_to > cv.valid_to THEN
      RAISE EXCEPTION 'CRITERION_VERSION_NOT_ACTIVE' USING ERRCODE = '23514';
    END IF;
    IF NEW.source_locator_id IS NULL OR cv.criteria_source_id IS NULL THEN
      RAISE EXCEPTION 'PUBLISHABLE_SOURCE_REQUIRED' USING ERRCODE = '23514';
    END IF;
    SELECT d.* INTO src FROM ontology.source_locator l
      JOIN ontology.source_document d USING (source_id)
     WHERE l.locator_id = NEW.source_locator_id;
    IF NOT FOUND THEN
      RAISE EXCEPTION 'PUBLISHABLE_SOURCE_REQUIRED' USING ERRCODE = '23514';
    END IF;
    item_source := src.source_id;
    IF item_source IS DISTINCT FROM cv.criteria_source_id THEN
      RAISE EXCEPTION 'MAPPING_SOURCE_VERSION_MISMATCH' USING ERRCODE = '23514';
    END IF;
    IF src.source_review_state <> 'SOURCE_VERIFIED'
       OR (src.valid_from IS NOT NULL AND src.valid_from > timezone('Asia/Seoul', clock_timestamp())::date)
       OR (src.valid_to IS NOT NULL AND src.valid_to <= timezone('Asia/Seoul', clock_timestamp())::date)
       OR (src.recheck_due IS NOT NULL AND src.recheck_due <= timezone('Asia/Seoul', clock_timestamp())::date) THEN
      RAISE EXCEPTION 'SOURCE_NOT_CURRENT' USING ERRCODE = '23514';
    END IF;
    IF NEW.reviewer_id IS NULL THEN
      RAISE EXCEPTION 'EXPERT_APPROVAL_REQUIRED' USING ERRCODE = '23514';
    END IF;
    IF NULLIF(NEW.rationale, '') IS NULL THEN
      RAISE EXCEPTION 'APPROVAL_RATIONALE_REQUIRED' USING ERRCODE = '23514';
    END IF;
  END IF;
  RETURN NEW;
END $$;

CREATE TRIGGER credential_mapping_version_guard
BEFORE INSERT OR UPDATE ON ontology.credential_concept_mapping
FOR EACH ROW EXECUTE FUNCTION ontology.enforce_mapping_version_and_source();

CREATE TRIGGER typed_mapping_version_guard
BEFORE INSERT OR UPDATE ON ontology.typed_credential_concept_mapping
FOR EACH ROW EXECUTE FUNCTION ontology.enforce_mapping_version_and_source();
CREATE TRIGGER typed_mapping_lane_guard
BEFORE INSERT OR UPDATE ON ontology.typed_credential_concept_mapping
FOR EACH ROW EXECUTE FUNCTION ontology.enforce_mapping_lane_and_approval();

-- Version collisions require serialization around the parent credential row.
-- Run this check in a BEFORE trigger while holding SELECT ... FOR UPDATE on
-- ontology.credential. The date intervals are half-open: [valid_from, valid_to).
CREATE OR REPLACE FUNCTION ontology.reject_credential_version_overlap()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.valid_from IS NULL OR NEW.valid_to IS NULL OR NEW.valid_to <= NEW.valid_from THEN
    RAISE EXCEPTION 'CRITERION_VERSION_INTERVAL_INVALID' USING ERRCODE = '23514';
  END IF;
  PERFORM 1 FROM ontology.credential c
   WHERE c.credential_id = NEW.credential_id FOR UPDATE;
  IF EXISTS (
    SELECT 1 FROM ontology.credential_version v
     WHERE v.credential_id = NEW.credential_id
       AND v.credential_version_id <> NEW.credential_version_id
       AND daterange(v.valid_from, v.valid_to, '[)') && daterange(NEW.valid_from, NEW.valid_to, '[)')
  ) THEN
    RAISE EXCEPTION 'CREDENTIAL_VERSION_OVERLAP' USING ERRCODE = '23P01';
  END IF;
  RETURN NEW;
END $$;

CREATE TRIGGER credential_version_no_overlap
BEFORE INSERT OR UPDATE OF credential_id, valid_from, valid_to
ON ontology.credential_version
FOR EACH ROW EXECUTE FUNCTION ontology.reject_credential_version_overlap();

-- Guard type/lane/provenance and current source at the publication boundary.
CREATE OR REPLACE FUNCTION ontology.enforce_relation_contract_and_publication()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  c ontology.relation_type_contract%ROWTYPE;
  s ontology.source_document%ROWTYPE;
BEGIN
  SELECT * INTO STRICT c FROM ontology.relation_type_contract
   WHERE relation_type_id = NEW.relation_type_id
     AND contract_version = NEW.contract_version
     AND contract_digest = NEW.contract_digest;
  IF NEW.subject_kind <> c.subject_kind OR NEW.object_kind <> c.object_kind THEN
    RAISE EXCEPTION 'RELATION_ENDPOINT_TYPE_MISMATCH' USING ERRCODE = '23514';
  END IF;
  IF NEW.review_state = 'PUBLISHABLE' THEN
    IF NEW.dataset_lane <> 'OPERATIONAL' THEN
      RAISE EXCEPTION 'SYNTHETIC_PUBLICATION_BLOCKED' USING ERRCODE = '42501';
    END IF;
    IF NEW.source_locator_id IS NULL OR NEW.reviewer_id IS NULL OR NULLIF(NEW.rationale, '') IS NULL THEN
      RAISE EXCEPTION 'PUBLISHABLE_SOURCE_OR_APPROVAL_REQUIRED' USING ERRCODE = '23514';
    END IF;
    SELECT d.* INTO s FROM ontology.source_locator l
      JOIN ontology.source_document d USING (source_id)
     WHERE l.locator_id = NEW.source_locator_id;
    IF NOT FOUND THEN
      RAISE EXCEPTION 'PUBLISHABLE_SOURCE_REQUIRED' USING ERRCODE = '23514';
    END IF;
    IF s.source_review_state <> 'SOURCE_VERIFIED'
       OR (s.valid_from IS NOT NULL AND s.valid_from > timezone('Asia/Seoul', clock_timestamp())::date)
       OR (s.valid_to IS NOT NULL AND s.valid_to <= timezone('Asia/Seoul', clock_timestamp())::date)
       OR (s.recheck_due IS NOT NULL AND s.recheck_due <= timezone('Asia/Seoul', clock_timestamp())::date) THEN
      RAISE EXCEPTION 'SOURCE_NOT_CURRENT' USING ERRCODE = '23514';
    END IF;
    IF NEW.origin = 'automated' AND NOT EXISTS (
      SELECT 1 FROM ontology.review_transition t
       WHERE t.entity_kind = 'typed_relation_assertion'
         AND t.entity_id = NEW.relation_id
         AND t.to_state = 'EXPERT_APPROVED'
         AND t.actor_id = NEW.reviewer_id
    ) THEN
      RAISE EXCEPTION 'UNREVIEWED_MAPPING_NOT_PUBLISHABLE' USING ERRCODE = '42501';
    END IF;
    IF c.review_state <> 'PUBLISHABLE' THEN
      RAISE EXCEPTION 'RELATION_TYPE_CONTRACT_NOT_PUBLISHABLE' USING ERRCODE = '23514';
    END IF;
  END IF;
  RETURN NEW;
END $$;

CREATE TRIGGER typed_relation_contract_guard
BEFORE INSERT OR UPDATE ON ontology.typed_relation_assertion
FOR EACH ROW EXECUTE FUNCTION ontology.enforce_relation_contract_and_publication();

-- Acyclic edge insertion is serialized for this relation type. The trigger
-- above is extended with this check after the endpoint and status checks.
CREATE OR REPLACE FUNCTION ontology.reject_prerequisite_cycle()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  is_acyclic boolean;
  reaches_subject boolean;
BEGIN
  IF NEW.review_state <> 'PUBLISHABLE' OR NEW.dataset_lane <> 'OPERATIONAL' THEN
    RETURN NEW;
  END IF;
  SELECT acyclic INTO is_acyclic FROM ontology.relation_type_contract
   WHERE relation_type_id = NEW.relation_type_id
     AND contract_version = NEW.contract_version;
  IF NOT COALESCE(is_acyclic, false) THEN
    RETURN NEW;
  END IF;
  PERFORM pg_advisory_xact_lock(hashtextextended(NEW.relation_type_id, 0));
  WITH RECURSIVE reachable(entity_id) AS (
    SELECT NEW.object_id
    UNION
    SELECT r.object_id FROM ontology.typed_relation_assertion r
      JOIN reachable p ON r.subject_id = p.entity_id
     WHERE r.relation_type_id = NEW.relation_type_id
       AND r.review_state = 'PUBLISHABLE'
       AND r.dataset_lane = 'OPERATIONAL'
       AND r.relation_id <> NEW.relation_id
  )
  SELECT EXISTS (SELECT 1 FROM reachable WHERE entity_id = NEW.subject_id)
    INTO reaches_subject;
  IF reaches_subject THEN
    RAISE EXCEPTION 'PREREQUISITE_CYCLE' USING ERRCODE = '23514';
  END IF;
  RETURN NEW;
END $$;

CREATE TRIGGER typed_relation_cycle_guard
BEFORE INSERT OR UPDATE ON ontology.typed_relation_assertion
FOR EACH ROW EXECUTE FUNCTION ontology.reject_prerequisite_cycle();

-- State mutation procedure outline. The actor is loaded from a trusted,
-- transaction-scoped authentication context; it is not a caller parameter.
CREATE OR REPLACE FUNCTION ontology.transition_typed_relation(
  p_relation_id text,
  p_target_state ontology.review_state,
  p_expected_row_version bigint,
  p_rationale text
) RETURNS bigint LANGUAGE plpgsql SECURITY DEFINER SET search_path = ontology, pg_temp AS $$
DECLARE
  r ontology.typed_relation_assertion%ROWTYPE;
  v_actor text := NULLIF(current_setting('app.authenticated_actor_id', true), '');
  v_allowed ontology.review_state;
BEGIN
  IF v_actor IS NULL THEN
    RAISE EXCEPTION 'AUTHENTICATED_ACTOR_REQUIRED' USING ERRCODE = '42501';
  END IF;
  SELECT * INTO STRICT r FROM ontology.typed_relation_assertion
   WHERE relation_id = p_relation_id FOR UPDATE;
  IF r.row_version <> p_expected_row_version THEN
    RAISE EXCEPTION 'OPTIMISTIC_VERSION_CONFLICT' USING ERRCODE = '40001';
  END IF;
  v_allowed := CASE r.review_state
    WHEN 'PROPOSED' THEN 'SOURCE_VERIFIED'::ontology.review_state
    WHEN 'SOURCE_VERIFIED' THEN 'EXPERT_APPROVED'::ontology.review_state
    WHEN 'EXPERT_APPROVED' THEN 'PUBLISHABLE'::ontology.review_state
    ELSE NULL END;
  IF v_allowed IS DISTINCT FROM p_target_state THEN
    RAISE EXCEPTION 'INVALID_REVIEW_STATE_TRANSITION' USING ERRCODE = '23514';
  END IF;
  IF NULLIF(p_rationale, '') IS NULL THEN
    RAISE EXCEPTION 'APPROVAL_RATIONALE_REQUIRED' USING ERRCODE = '23514';
  END IF;
  INSERT INTO ontology.review_transition(entity_kind, entity_id, from_state, to_state, actor_id, rationale, source_locator_id)
  VALUES ('typed_relation_assertion', r.relation_id, r.review_state, p_target_state,
          v_actor, p_rationale, r.source_locator_id);
  UPDATE ontology.typed_relation_assertion
     SET review_state = p_target_state,
         reviewer_id = CASE WHEN p_target_state IN ('EXPERT_APPROVED', 'PUBLISHABLE') THEN v_actor ELSE reviewer_id END,
         rationale = p_rationale,
         row_version = row_version + 1
   WHERE relation_id = p_relation_id;
  RETURN r.row_version + 1;
END $$;

-- Runtime roles must not UPDATE lifecycle columns directly. Revoke PUBLIC and
-- grant EXECUTE only to the trusted service role after that role is provisioned.
REVOKE ALL ON FUNCTION ontology.transition_typed_relation(text, ontology.review_state, bigint, text) FROM PUBLIC;

-- Typed endpoint checks, provenance, lane, status transitions, and graph cycle
-- checks belong in a BEFORE INSERT/UPDATE trigger or SECURITY DEFINER procedure.
-- Serialize acyclic relation writes with pg_advisory_xact_lock(hashtextextended(
--   relation_type_id, 0)); recursively test whether NEW.subject_id is reachable
-- from NEW.object_id through existing PUBLISHABLE edges before accepting NEW.
-- This same transaction must validate current source validity/recheck date and
-- reject any dataset_lane other than OPERATIONAL at publication time.

-- Publish transitions are performed only through a server-owned procedure:
--   lock record FOR UPDATE; compare expected row_version; require the only
--   legal edge PROPOSED -> SOURCE_VERIFIED -> EXPERT_APPROVED -> PUBLISHABLE;
--   load source, review, rights and lane facts from canonical tables; append a
--   review_transition; update state/version; write audit_event; commit.
-- A direct client-supplied state, reviewer, rights flag, or rationale is never
-- trusted as proof. An automated proposal must have a separate authenticated
-- human approval event before EXPERT_APPROVED.

-- Rights authorizations are append-only, scoped per content asset and checked
-- for state=AUTHORIZED, evidence locator, reviewer, effective_at <= decision
-- time, and expiry > decision time in the same publication transaction.
-- Do not rely on learning_content.publishable booleans as authority.
CREATE OR REPLACE FUNCTION ontology.has_current_content_rights(
  p_content_id text, p_at timestamptz
) RETURNS boolean LANGUAGE sql STABLE AS $$
  SELECT EXISTS (
    SELECT 1 FROM ontology.rights_attestation a
     WHERE a.content_id = p_content_id
       AND a.rights_state = 'AUTHORIZED'
       AND NULLIF(a.basis, '') IS NOT NULL
       AND a.reviewer_id IS NOT NULL
       AND a.evidence_locator_id IS NOT NULL
       AND (a.effective_at IS NULL OR a.effective_at <= p_at)
       AND (a.expires_at IS NULL OR a.expires_at > p_at)
  )
$$;

CREATE OR REPLACE FUNCTION ontology.enforce_content_publication_gate()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  lane ontology.dataset_lane;
  source_row ontology.source_document%ROWTYPE;
BEGIN
  IF NOT NEW.publishable THEN
    RETURN NEW;
  END IF;
  SELECT dataset_lane INTO lane FROM ontology.entity_registry
   WHERE entity_id = NEW.content_id AND entity_kind = 'content';
  IF lane IS DISTINCT FROM 'OPERATIONAL'::ontology.dataset_lane THEN
    RAISE EXCEPTION 'SYNTHETIC_PUBLICATION_BLOCKED' USING ERRCODE = '42501';
  END IF;
  IF NEW.review_state <> 'PUBLISHABLE' OR NEW.rights_state <> 'AUTHORIZED'
     OR NEW.source_locator_id IS NULL
     OR NOT ontology.has_current_content_rights(NEW.content_id, clock_timestamp()) THEN
    RAISE EXCEPTION 'RIGHTS_NOT_CURRENT' USING ERRCODE = '23514';
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM ontology.review_transition t
     WHERE t.entity_kind = 'learning_content'
       AND t.entity_id = NEW.content_id
       AND t.from_state = 'EXPERT_APPROVED'
       AND t.to_state = 'PUBLISHABLE'
  ) THEN
    RAISE EXCEPTION 'EXPERT_APPROVAL_REQUIRED' USING ERRCODE = '42501';
  END IF;
  SELECT d.* INTO source_row FROM ontology.source_locator l
    JOIN ontology.source_document d USING (source_id)
   WHERE l.locator_id = NEW.source_locator_id;
  IF NOT FOUND THEN
    RAISE EXCEPTION 'PUBLISHABLE_SOURCE_REQUIRED' USING ERRCODE = '23514';
  END IF;
  IF source_row.source_review_state <> 'SOURCE_VERIFIED'
     OR (source_row.valid_from IS NOT NULL AND source_row.valid_from > timezone('Asia/Seoul', clock_timestamp())::date)
     OR (source_row.valid_to IS NOT NULL AND source_row.valid_to <= timezone('Asia/Seoul', clock_timestamp())::date)
     OR (source_row.recheck_due IS NOT NULL AND source_row.recheck_due <= timezone('Asia/Seoul', clock_timestamp())::date) THEN
    RAISE EXCEPTION 'SOURCE_NOT_CURRENT' USING ERRCODE = '23514';
  END IF;
  RETURN NEW;
END $$;

CREATE TRIGGER content_publication_gate
BEFORE INSERT OR UPDATE ON ontology.learning_content
FOR EACH ROW EXECUTE FUNCTION ontology.enforce_content_publication_gate();

-- Programme progress gets an explicitly scoped derived projection. Concept
-- mastery that is intentionally global remains a distinct projection type.
CREATE TABLE ontology.credential_progress_projection (
  learner_id uuid NOT NULL,
  credential_version_id text NOT NULL REFERENCES ontology.credential_version,
  concept_id text NOT NULL REFERENCES ontology.concept,
  algorithm_version text NOT NULL,
  mastery numeric(5,4) CHECK (mastery IS NULL OR mastery BETWEEN 0 AND 1),
  confidence numeric(5,4) CHECK (confidence IS NULL OR confidence BETWEEN 0 AND 1),
  evidence_count integer NOT NULL CHECK (evidence_count >= 0),
  dataset_lane ontology.dataset_lane NOT NULL CHECK (dataset_lane = 'OPERATIONAL'),
  evidence_generation bigint NOT NULL,
  computed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (learner_id, credential_version_id, concept_id, algorithm_version, dataset_lane)
);

CREATE TABLE ontology.evidence_scope_generation (
  learner_id uuid NOT NULL,
  credential_version_id text NOT NULL REFERENCES ontology.credential_version,
  concept_id text NOT NULL REFERENCES ontology.concept,
  dataset_lane ontology.dataset_lane NOT NULL,
  generation bigint NOT NULL DEFAULT 0,
  dirty boolean NOT NULL DEFAULT true,
  PRIMARY KEY (learner_id, credential_version_id, concept_id, dataset_lane)
);

-- Every evidence append/invalidation increments exactly the affected scoped
-- generation and marks it dirty. Recompute reads an event snapshot and current
-- invalidation closure, writes a projection for that generation, then clears
-- dirty only if the generation has not changed. The read API returns mastery
-- only when projection.evidence_generation equals current generation and
-- dirty=false; otherwise it recomputes or omits the projection.
ALTER TABLE ontology.learning_evidence
  ADD COLUMN dataset_lane ontology.dataset_lane;

CREATE OR REPLACE FUNCTION ontology.bump_evidence_scope(
  p_learner uuid, p_credential_version text, p_concept text, p_lane ontology.dataset_lane
) RETURNS void LANGUAGE plpgsql AS $$
BEGIN
  IF p_credential_version IS NULL OR p_concept IS NULL THEN
    RETURN; -- Unscoped events never silently contribute to programme progress.
  END IF;
  INSERT INTO ontology.evidence_scope_generation(
    learner_id, credential_version_id, concept_id, dataset_lane, generation, dirty
  ) VALUES (p_learner, p_credential_version, p_concept, p_lane, 1, true)
  ON CONFLICT (learner_id, credential_version_id, concept_id, dataset_lane)
  DO UPDATE SET generation = ontology.evidence_scope_generation.generation + 1, dirty = true;
END $$;

CREATE OR REPLACE FUNCTION ontology.mark_evidence_scope_dirty()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  lane ontology.dataset_lane;
  invalidated_lane ontology.dataset_lane;
  invalidated ontology.learning_evidence%ROWTYPE;
BEGIN
  lane := COALESCE(NEW.dataset_lane,
    CASE WHEN NEW.authority_kind = 'SYNTHETIC' THEN 'SYNTHETIC'::ontology.dataset_lane
         ELSE 'OPERATIONAL'::ontology.dataset_lane END);
  IF (NEW.authority_kind = 'SYNTHETIC' AND lane <> 'SYNTHETIC')
     OR (NEW.authority_kind <> 'SYNTHETIC' AND lane <> 'OPERATIONAL') THEN
    RAISE EXCEPTION 'EVIDENCE_DATASET_LANE_MISMATCH' USING ERRCODE = '23514';
  END IF;
  PERFORM ontology.bump_evidence_scope(NEW.learner_id, NEW.credential_version_id, NEW.concept_id, lane);
  IF NEW.invalidates_evidence_id IS NOT NULL THEN
    SELECT * INTO STRICT invalidated FROM ontology.learning_evidence
     WHERE evidence_id = NEW.invalidates_evidence_id;
    invalidated_lane := COALESCE(invalidated.dataset_lane,
      CASE WHEN invalidated.authority_kind = 'SYNTHETIC' THEN 'SYNTHETIC'::ontology.dataset_lane
           ELSE 'OPERATIONAL'::ontology.dataset_lane END);
    IF invalidated.learner_id <> NEW.learner_id
       OR invalidated.credential_version_id IS DISTINCT FROM NEW.credential_version_id
       OR invalidated.concept_id IS DISTINCT FROM NEW.concept_id
       OR invalidated_lane <> lane THEN
      RAISE EXCEPTION 'EVIDENCE_INVALIDATION_SCOPE_MISMATCH' USING ERRCODE = '23514';
    END IF;
    PERFORM ontology.bump_evidence_scope(
      invalidated.learner_id, invalidated.credential_version_id, invalidated.concept_id, invalidated_lane);
  END IF;
  RETURN NEW;
END $$;

CREATE TRIGGER evidence_append_invalidates_projection
AFTER INSERT ON ontology.learning_evidence
FOR EACH ROW EXECUTE FUNCTION ontology.mark_evidence_scope_dirty();

CREATE VIEW ontology.current_credential_progress AS
SELECT p.learner_id, p.credential_version_id, p.concept_id, p.algorithm_version,
       p.mastery, p.confidence, p.evidence_count, p.computed_at, p.evidence_generation
  FROM ontology.credential_progress_projection p
  JOIN ontology.evidence_scope_generation g
    ON g.learner_id = p.learner_id
   AND g.credential_version_id = p.credential_version_id
   AND g.concept_id = p.concept_id
   AND g.dataset_lane = p.dataset_lane
 WHERE p.dataset_lane = 'OPERATIONAL'
   AND p.evidence_generation = g.generation
   AND NOT g.dirty;
-- Runtime reads must be granted through this freshness-filtered view (or an
-- equivalent RLS-aware service query); do not grant direct projection SELECT.

CREATE OR REPLACE FUNCTION ontology.reject_evidence_mutation()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION 'LEARNING_EVIDENCE_APPEND_ONLY' USING ERRCODE = '55000';
END $$;
CREATE TRIGGER learning_evidence_append_only
BEFORE UPDATE OR DELETE ON ontology.learning_evidence
FOR EACH ROW EXECUTE FUNCTION ontology.reject_evidence_mutation();

-- Database-level execution is intentionally UNVERIFIED. No SQL in this file
-- has been run or syntax-checked against a PostgreSQL server.
