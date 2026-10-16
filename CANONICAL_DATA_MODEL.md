# Canonical data model

Status: PostgreSQL design proposal. PostgreSQL is the sole canonical authority. The SQL draft is not a migration and must not be executed against any database.

## Authority boundaries

Canonical, reviewed entities: credentials/programmes and versions, authorities, official criterion items, concepts, sources, typed relations, approved mappings, content metadata and rights attestations. Append-only learner evidence is a separate data domain with separate access controls. Derived mastery, confidence, skill graph, search index, RDF and UI DTOs are projections and are reproducible from canonical records plus eligible evidence. Generated suggestions never write directly to canonical tables.

## Entity model

- `credential` and `credential_version`: immutable identity plus dated, typed, authority/source-backed revisions. Programme and award remain distinct.
- `domain`, `subject`, `topic`, `exam_item`: official hierarchy belongs to one credential version. Preserve source item labels/ordering in source locators; no cross-credential subject merge.
- `concept`, `concept_alias`, `fact`: stable canonical identifiers, labels, atomized propositions and provenance.
- `relation_type`, `concept_relation`: typed directed edges with domain/range constraints, confidence, state, valid time, source and review history.
- `credential_concept_mapping`: an edge from a versioned exam item to a canonical concept with mapping stage and evidence.
- `source_document`, `source_locator`: bibliographic, URL, issuing authority, version, published/effective/captured dates, digest, license/rights status, and pinpoint.
- `learning_content`, `question`, `explanation`, `practical_exercise`: authored content references and rights/review metadata. A question is not assumed to be official. Explanations and exercises have their own provenance and rights.
- `learning_evidence`: append-only learner events, separated from ontology. `evidence_projection` is rebuildable and scoped to a learner, concept, and projection version.
- `skill`, `role`, `skill_relation`, `role_skill`: separately reviewed capability graph; learning activity is not proof of job competence.
- `audit_event`: append-only actor/action/time/change provenance.

## IDs and time

Use opaque stable IDs (`concept:...`, `cred:...`, `prog:...`, `item:<credential-version>:<source-item-key>`). Exam-item IDs are not canonical concept IDs. A version has `valid_from` inclusive and `valid_to` exclusive. Store `captured_at` separately from source validity. Do not overwrite a source or criterion revision: add a new version and supersession relation. Enforce unique active version windows per credential where policy requires it.

## Evidence projection and mastery

Raw evidence events are append-only: attempt/response, confidence self-report, exercise submission, review, invalidation/correction. Record event time, ingestion time, learner, content, source/provenance, scoring rubric version, and synthetic/real authority. Never store a single mutable `mastery` field on Concept. Rebuild a projection per learner/concept/algorithm version from eligible evidence. Store at least mastery estimate, confidence/uncertainty, evidence count, last evidence time, included event IDs or reproducible watermark, projection version, and computed time. Invalidated evidence is excluded on rebuild; prior projections remain auditable. Cross-credential progression is never summed.

## Skill graph

Skills and roles are distinct from exam concepts. A reviewed relation can map a concept or practical exercise to a skill, and a role can require skills at a declared proficiency threshold. Store evidence basis and confidence; learner evidence can contribute only as learning evidence, never as a competence claim without an independently defined assessment and policy.

## Read-only projections

SKOS/RDF projection and optional external graph indexes are disposable, versioned outputs. They may not write through to PostgreSQL. The database remains authoritative; every projection includes source canonical IDs, export timestamp and schema version. See `SKOS_PROJECTION_SPEC.md`.

## Privacy and access

Learner evidence should use tenant/learner ownership keys, least privilege, retention policy, and separate read roles from editorial ontology roles. Do not expose personal evidence in public RDF. Draft SQL uses learner UUIDs without defining an identity system. No real database has been provisioned or modified.
