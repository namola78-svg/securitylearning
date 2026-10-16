-- DESIGN DRAFT ONLY. DO NOT EXECUTE against any database.
-- Canonical authority proposal; PostgreSQL 15+ syntax target. No extensions required.
BEGIN;
CREATE SCHEMA ontology;
CREATE TYPE ontology.programme_kind AS ENUM ('credential','program');
CREATE TYPE ontology.review_state AS ENUM ('PROPOSED','SOURCE_VERIFIED','EXPERT_APPROVED','PUBLISHABLE','REJECTED','SUPERSEDED');
CREATE TYPE ontology.rights_state AS ENUM ('UNKNOWN','PENDING','AUTHORIZED','RESTRICTED','DENIED','EXPIRED');
CREATE TYPE ontology.epistemic_kind AS ENUM ('official_fact','interpretation','hypothesis','synthetic');

CREATE TABLE ontology.authority (
  authority_id text PRIMARY KEY, name text NOT NULL, authority_kind text NOT NULL,
  source_url text, review_state ontology.review_state NOT NULL DEFAULT 'PROPOSED'
);
CREATE TABLE ontology.source_document (
  source_id text PRIMARY KEY, authority_id text REFERENCES ontology.authority,
  title text NOT NULL, canonical_url text NOT NULL, source_version text,
  published_at date, valid_from date, valid_to date, captured_at timestamptz NOT NULL DEFAULT now(),
  sha256 text, mime_type text, license_name text, rights_state ontology.rights_state NOT NULL DEFAULT 'UNKNOWN',
  notes text, CHECK (valid_to IS NULL OR valid_from IS NULL OR valid_to > valid_from)
);
CREATE TABLE ontology.source_locator (
  locator_id text PRIMARY KEY, source_id text NOT NULL REFERENCES ontology.source_document,
  locator_kind text NOT NULL, locator_value text NOT NULL, quotation_permitted boolean NOT NULL DEFAULT false,
  UNIQUE(source_id, locator_kind, locator_value)
);
CREATE TABLE ontology.credential (
  credential_id text PRIMARY KEY, programme_kind ontology.programme_kind NOT NULL,
  canonical_name text NOT NULL, status text NOT NULL DEFAULT 'active',
  CHECK ((programme_kind='credential' AND credential_id LIKE 'cred:%') OR
         (programme_kind='program' AND credential_id LIKE 'prog:%'))
);
CREATE TABLE ontology.credential_version (
  credential_version_id text PRIMARY KEY, credential_id text NOT NULL REFERENCES ontology.credential,
  authority_id text REFERENCES ontology.authority, version_label text NOT NULL,
  valid_from date, valid_to date, exam_type text, criteria_source_id text REFERENCES ontology.source_document,
  review_state ontology.review_state NOT NULL DEFAULT 'PROPOSED',
  CHECK (valid_to IS NULL OR valid_from IS NULL OR valid_to > valid_from),
  UNIQUE (credential_id, version_label)
);
CREATE TABLE ontology.subject (
  subject_id text PRIMARY KEY, credential_version_id text NOT NULL REFERENCES ontology.credential_version,
  parent_subject_id text REFERENCES ontology.subject, source_locator_id text REFERENCES ontology.source_locator,
  label text NOT NULL, ordinal integer, review_state ontology.review_state NOT NULL DEFAULT 'PROPOSED'
);
CREATE TABLE ontology.exam_item (
  exam_item_id text PRIMARY KEY, credential_version_id text NOT NULL REFERENCES ontology.credential_version,
  subject_id text REFERENCES ontology.subject, source_item_key text NOT NULL,
  label text NOT NULL, source_locator_id text REFERENCES ontology.source_locator,
  review_state ontology.review_state NOT NULL DEFAULT 'PROPOSED',
  UNIQUE (credential_version_id, source_item_key)
);
CREATE TABLE ontology.concept (
  concept_id text PRIMARY KEY, definition text NOT NULL, scope_note text,
  status text NOT NULL DEFAULT 'active', created_at timestamptz NOT NULL DEFAULT now(),
  CHECK (concept_id LIKE 'concept:%')
);
CREATE TABLE ontology.concept_label (
  concept_id text NOT NULL REFERENCES ontology.concept, language_tag text NOT NULL,
  label text NOT NULL, label_kind text NOT NULL DEFAULT 'prefLabel',
  PRIMARY KEY (concept_id, language_tag, label_kind), UNIQUE(language_tag, label)
);
CREATE TABLE ontology.fact (
  fact_id text PRIMARY KEY, subject_concept_id text REFERENCES ontology.concept,
  predicate text NOT NULL, object_value jsonb NOT NULL, epistemic_kind ontology.epistemic_kind NOT NULL,
  source_locator_id text REFERENCES ontology.source_locator, confidence numeric(4,3),
  review_state ontology.review_state NOT NULL DEFAULT 'PROPOSED', valid_from date, valid_to date,
  CHECK(confidence IS NULL OR confidence BETWEEN 0 AND 1),
  CHECK(valid_to IS NULL OR valid_from IS NULL OR valid_to > valid_from)
);
CREATE TABLE ontology.relation_type (
  relation_type_id text PRIMARY KEY, inverse_type_id text REFERENCES ontology.relation_type,
  subject_kind text NOT NULL, object_kind text NOT NULL, symmetric boolean NOT NULL DEFAULT false,
  transitive boolean NOT NULL DEFAULT false, acyclic boolean NOT NULL DEFAULT false,
  definition text NOT NULL, rdf_predicate text
);
CREATE TABLE ontology.concept_relation (
  relation_id text PRIMARY KEY, subject_concept_id text NOT NULL REFERENCES ontology.concept,
  relation_type_id text NOT NULL REFERENCES ontology.relation_type,
  object_concept_id text NOT NULL REFERENCES ontology.concept,
  confidence numeric(4,3), review_state ontology.review_state NOT NULL DEFAULT 'PROPOSED',
  valid_from date, valid_to date, asserted_at timestamptz NOT NULL DEFAULT now(),
  reviewer_id text, supersedes_relation_id text REFERENCES ontology.concept_relation,
  CHECK(subject_concept_id <> object_concept_id), CHECK(confidence IS NULL OR confidence BETWEEN 0 AND 1),
  CHECK(valid_to IS NULL OR valid_from IS NULL OR valid_to > valid_from)
);
CREATE TABLE ontology.relation_evidence (
  relation_id text NOT NULL REFERENCES ontology.concept_relation,
  locator_id text NOT NULL REFERENCES ontology.source_locator, evidence_note text,
  PRIMARY KEY(relation_id, locator_id)
);
CREATE TABLE ontology.credential_concept_mapping (
  mapping_id text PRIMARY KEY, exam_item_id text NOT NULL REFERENCES ontology.exam_item,
  concept_id text NOT NULL REFERENCES ontology.concept, mapping_kind text NOT NULL,
  relation_type_id text REFERENCES ontology.relation_type, confidence numeric(4,3),
  review_state ontology.review_state NOT NULL DEFAULT 'PROPOSED', source_locator_id text REFERENCES ontology.source_locator,
  reviewer_id text, valid_from date, valid_to date, supersedes_mapping_id text REFERENCES ontology.credential_concept_mapping,
  CHECK(confidence IS NULL OR confidence BETWEEN 0 AND 1),
  CHECK(valid_to IS NULL OR valid_from IS NULL OR valid_to > valid_from)
);
CREATE TABLE ontology.learning_content (
  content_id text PRIMARY KEY, content_kind text NOT NULL CHECK(content_kind IN ('lesson','question','explanation','practical_exercise')),
  title text NOT NULL, body_ref text, author_id text, source_locator_id text REFERENCES ontology.source_locator,
  review_state ontology.review_state NOT NULL DEFAULT 'PROPOSED', rights_state ontology.rights_state NOT NULL DEFAULT 'UNKNOWN',
  publishable boolean NOT NULL DEFAULT false, version_label text NOT NULL,
  CHECK(NOT publishable OR (review_state='PUBLISHABLE' AND rights_state='AUTHORIZED'))
);
CREATE TABLE ontology.content_concept (
  content_id text NOT NULL REFERENCES ontology.learning_content, concept_id text NOT NULL REFERENCES ontology.concept,
  relation_type_id text NOT NULL REFERENCES ontology.relation_type, PRIMARY KEY(content_id, concept_id, relation_type_id)
);
CREATE TABLE ontology.rights_attestation (
  attestation_id text PRIMARY KEY, content_id text NOT NULL REFERENCES ontology.learning_content,
  rights_state ontology.rights_state NOT NULL, basis text NOT NULL, evidence_locator_id text REFERENCES ontology.source_locator,
  reviewer_id text, effective_at timestamptz, expires_at timestamptz,
  CHECK(expires_at IS NULL OR effective_at IS NULL OR expires_at > effective_at)
);
CREATE TABLE ontology.skill (
  skill_id text PRIMARY KEY, label text NOT NULL, definition text NOT NULL, review_state ontology.review_state NOT NULL DEFAULT 'PROPOSED'
);
CREATE TABLE ontology.role (
  role_id text PRIMARY KEY, label text NOT NULL, definition text NOT NULL, review_state ontology.review_state NOT NULL DEFAULT 'PROPOSED'
);
CREATE TABLE ontology.skill_relation (
  skill_relation_id text PRIMARY KEY, subject_kind text NOT NULL CHECK(subject_kind IN ('concept','content','skill')),
  subject_id text NOT NULL, relation_type_id text NOT NULL REFERENCES ontology.relation_type,
  skill_id text NOT NULL REFERENCES ontology.skill, source_locator_id text REFERENCES ontology.source_locator,
  review_state ontology.review_state NOT NULL DEFAULT 'PROPOSED', confidence numeric(4,3)
);
CREATE TABLE ontology.role_skill (
  role_id text NOT NULL REFERENCES ontology.role, skill_id text NOT NULL REFERENCES ontology.skill,
  proficiency_threshold text, source_locator_id text REFERENCES ontology.source_locator,
  review_state ontology.review_state NOT NULL DEFAULT 'PROPOSED', PRIMARY KEY(role_id, skill_id)
);
CREATE TABLE ontology.learning_evidence (
  evidence_id uuid PRIMARY KEY, learner_id uuid NOT NULL, event_kind text NOT NULL,
  concept_id text REFERENCES ontology.concept, content_id text REFERENCES ontology.learning_content,
  credential_version_id text REFERENCES ontology.credential_version, event_at timestamptz NOT NULL,
  ingested_at timestamptz NOT NULL DEFAULT now(), rubric_version text, outcome jsonb NOT NULL,
  authority_kind text NOT NULL CHECK(authority_kind IN ('SYNTHETIC','LEARNER','ASSESSOR','OFFICIAL')),
  invalidates_evidence_id uuid REFERENCES ontology.learning_evidence, provenance jsonb NOT NULL DEFAULT '{}'
);
CREATE TABLE ontology.evidence_projection (
  learner_id uuid NOT NULL, concept_id text NOT NULL REFERENCES ontology.concept,
  algorithm_version text NOT NULL, mastery numeric(5,4), confidence numeric(5,4), evidence_count integer NOT NULL,
  input_watermark timestamptz NOT NULL, computed_at timestamptz NOT NULL DEFAULT now(), details jsonb NOT NULL DEFAULT '{}',
  PRIMARY KEY(learner_id, concept_id, algorithm_version),
  CHECK(mastery IS NULL OR mastery BETWEEN 0 AND 1), CHECK(confidence IS NULL OR confidence BETWEEN 0 AND 1), CHECK(evidence_count >= 0)
);
CREATE TABLE ontology.audit_event (
  audit_id uuid PRIMARY KEY, actor_id text NOT NULL, action text NOT NULL, entity_type text NOT NULL,
  entity_id text NOT NULL, happened_at timestamptz NOT NULL DEFAULT now(), before_data jsonb, after_data jsonb,
  source_locator_id text REFERENCES ontology.source_locator
);
CREATE INDEX concept_relation_subject_idx ON ontology.concept_relation(subject_concept_id, relation_type_id);
CREATE INDEX concept_relation_object_idx ON ontology.concept_relation(object_concept_id, relation_type_id);
CREATE INDEX mapping_exam_item_idx ON ontology.credential_concept_mapping(exam_item_id, review_state);
CREATE INDEX evidence_learner_concept_time_idx ON ontology.learning_evidence(learner_id, concept_id, event_at);
-- Deferred validation jobs/triggers still required: graph cycles, inverse consistency,
-- complete provenance for publishable states, version-window overlaps, evidence immutability,
-- rights attestations current at publication time, and active duplicate label review.
ROLLBACK; -- Guard rail: this file is a schema sketch, never an executable migration.
