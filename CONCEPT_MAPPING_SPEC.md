# Concept mapping specification

## Separation

`Concept` is the reusable ontology node. `ExamItem` is a source-located entry in exactly one `CredentialVersion`. `CredentialConceptMapping` joins them. Do not copy official curriculum into the shared concept hierarchy, and do not equate programmes because terms match.

## Candidate lifecycle

`PROPOSED → SOURCE_VERIFIED → EXPERT_APPROVED → PUBLISHABLE`; terminal/revision states are `REJECTED` and `SUPERSEDED`. A proposed/automated map cannot be shown as settled curriculum. `SOURCE_VERIFIED` requires the exact official source, revision, item locator, validity interval, and evidence passage/summary. `EXPERT_APPROVED` requires a named human reviewer, rationale, and semantic comparison. `PUBLISHABLE` additionally requires source and content usage rights to permit the intended display.

Record match kind: `IDENTICAL_SCOPE`, `OVERLAPPING_SCOPE`, `PREREQUISITE`, `RELATED`, `CONTRADICTORY`, `UNRESOLVED`. Only `IDENTICAL_SCOPE` may support `sameAs`, and only after expert approval. The mapping has direction from exam item to concept; broader/narrower mapping direction is represented explicitly, not guessed from labels.

## Candidate analysis areas

Seed candidates in these areas: information security management; privacy; authentication, authorization and access control; operating systems; networking; databases; software development lifecycle; secure coding; cryptography; vulnerability diagnosis; testing and quality; laws and regulation. These are topic buckets, not verified exam items. Create narrower concepts only with definitions, scope notes, aliases, source basis and distinctness review. Label common terms in Korean and English where useful; preserve source terminology and language tags.

## Validation and display

Reject dangling concept or exam-item references, overlapping active mappings that imply incompatible scope without an explicit relation, and any mapping to a criterion version outside its validity window. An unreviewed automated suggestion stays hidden from learner-facing mappings. A learning screen may traverse only `PUBLISHABLE` mappings and relations, display both programme/version labels, and offer related questions only when each question, explanation and rights attestation independently passes. Keep programme-specific scores separate.

The prompt's path “Information Processing Engineer database → Information Security Engineer database security → ISMS-P access control” is a `SYNTHETIC` discovery scenario only. No official connection is asserted here.
