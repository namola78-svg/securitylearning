# Ontology and fixture validation review

Review basis: existing design files at baseline `57e4c5d`, source registry recorded in `official-source-registry.md`, and existing fixture `ontology/fixtures/synthetic-concepts.json`. No database was connected and no SQL was executed.

## Preservation snapshot

The ten pre-existing untracked design/fixture files were opened before changes and remain byte-identical; only four new files are staged.

| Existing file | SHA-256 |
|---|---|
| `CANONICAL_DATA_MODEL.md` | `A95BE98F5A64A927CCC346E5784D92B06F5433C33F30A803425B9AECFB0DDE51` |
| `CONCEPT_MAPPING_SPEC.md` | `69F3FC598CAE829CCA4AB12882FF8035A708C7D1C4C19A4EBBC82163DB083937` |
| `CONTENT_RIGHTS_GATE.md` | `22728E892B57D4C72E25D10A49B5C878057FB3DBB45008F057BAC3C58B772134` |
| `POSTGRES_SCHEMA_DRAFT.sql` | `630B68F1C3506929C18E17A64273906D76F85CB8CD0E9A58413E2FCBECB0CB2F` |
| `RELATION_TYPE_CONTRACT.md` | `26455A7D3A5CE3EDFD7D3D0519CE7650B5D88D514EAC5ABDEA16692AD6887630` |
| `SEVEN_CREDENTIAL_ONTOLOGY.md` | `08D9C0F10410E4FA799549785BEBE43812FB35D84729A70AD143783B7915E624` |
| `SHACL_VALIDATION_PLAN.md` | `FE040DDDA1EE4EF1E1368F79D4A486A04C46E45D3A6FB2D24EAAEEAE638B56B5` |
| `SKOS_PROJECTION_SPEC.md` | `EDA2DB1BCD49F2E174255AD285C25E0D5B1C99D3D2D357E7F2B0707BB4F6B62B` |
| `UI_INTEGRATION_CONTRACT.md` | `E08E78BAC2BD3BFB870CDEAABEB77B804CA4DDC633D485BE7D14C279C0CBED81` |
| `ontology/fixtures/synthetic-concepts.json` | `3092A56D4CE658DC10B5EF702DA6F4AF573C9FDE7D478144DF1559937A7B1637` |

## Invariant review

| Invariant | Design finding | Local validation / status |
|---|---|---|
| Credential versus Program | Separate `programme_kind` values and `cred:` / `prog:` ID prefixes are defined; version type is inherited from its credential. | Schema draft check is clear. A future data validator should assert kind remains immutable across versions. |
| Criterion-version validity | Half-open interval is specified and SQL checks end after start. | Local validator treats `validTo` as exclusive. SQL does not prevent overlapping active versions or prove an item is active at mapping time. |
| Canonical Concept ID uniqueness | Concept primary key and `concept:` prefix are defined. | Local validator rejects duplicate and malformed IDs. |
| Exam item versus shared concept | Separate entities joined only by a versioned mapping are explicit. | Design is coherent; fixture has no official items or mappings, by intent. |
| Relation direction / endpoint type | Relation type contract records direction and intended domain/range. SQL stores only text domain/range declarations and concept-to-concept endpoints; it has no constraint or trigger that enforces type compatibility or inverse consistency. | Direction needs a reviewed relation contract. Local test catches a reversed prerequisite against its declared expected orientation; label similarity cannot infer direction. |
| `prerequisiteOf` cycles | Design requires active reviewed graph to be acyclic. | Local validator detects cycles among source-verified/approved/publishable edges. SQL draft has no cycle enforcement. |
| Dangling concepts | SQL foreign keys cover persisted concept references. | Local validator rejects dangling fixture endpoints. Polymorphic `skill_relation.subject_id` is not protected by a foreign key and needs application validation or typed junctions. |
| Approval before relation publication | Lifecycle is documented. | Local validator rejects a source-less published edge and automated publishable mapping. Database checks do not enforce reviewer/rationale/status transitions. |
| SYNTHETIC isolation | Documents require isolation. | Fixture is labeled SYNTHETIC and validator requires that label and rejects non-SYNTHETIC relation authority. Draft `concept_relation` has no authority/provenance-kind field, so isolation is not enforceable in that table yet. |
| Rights/source gate | Content documents require independent, current rights attestations and source provenance. | Test rejects PENDING rights. SQL's boolean/check only compares content state and rights state; it does not ensure attestation evidence, currentness, or all content-specific sources. |
| Evidence invalidation | Canonical model says rebuild projections excluding invalidated evidence. | SQL records invalidation links and projection watermark, but no invalidation closure/rebuild worker or event ID manifest is defined. Recompute behavior remains implementation work. |
| Independent programme progress | Narrative rules prohibit score aggregation across credentials. | UI contract preserves programme/version context. SQL projection key is learner+concept+algorithm and does not key a programme summary; add a separate projection keyed by credential version if programme progress is stored. Local grouping test proves the intended isolation only. |

## Relation and SKOS review

The documented custom directions are coherent: `broader` is specific concept → broader concept, `narrower` is broad → specific, and `prerequisiteOf` is prerequisite → learner-ready concept. The SKOS projection uses the standard `skos:broader`, `skos:narrower`, and symmetric `skos:related` predicates for those corresponding semantics. Do not encode prerequisite, implementation, mitigation, assessment, or curriculum mapping as SKOS hierarchy or `skos:related`; keep these as typed, reified project relations with their own direction, provenance, and review state. `owl:sameAs` remains restricted to reviewed identity, not term similarity.

## Fixture validation scope

The dependency-free tests use the existing fixture unchanged. Its two proposed edges are valid synthetic examples and deliberately lack production sources because they are not published. The tests construct isolated bad records for the ten requested gates. These checks validate JSON and rule behavior only; they do not prove SQL enforcement, official curriculum coverage, or production readiness.

## Material design gaps before production persistence

1. Add enforceable relation domain/range and direction policy, plus a cycle check before publication.
2. Add explicit authority/provenance kind to relation and mapping assertions so SYNTHETIC assertions cannot enter production exports.
3. Make publication depend on a current rights attestation with evidence and reviewer, rather than a manually set boolean/state pair.
4. Define a reproducible projection rebuild process for evidence invalidation and a programme-version-scoped progress projection.
5. Enforce non-overlapping active credential-version intervals and mapping-time validity.

These are review findings, not applied SQL changes. The SQL file remains a design draft and was not executed.

## Contract hardening run checkpoint

- Start branch and HEAD: `architecture/seven-credentials-ontology` at `57e4c5d11dc6e35e33f2f8d83fd6c56af73d3610`.
- Start status: four staged additions (`official-source-registry.md`, `validation-review.md`, `ontology_validation.py`, `test_ontology_validation.py`); the nine design documents and one JSON fixture were untracked. No unstaged tracked changes.
- Staged snapshot SHA-256s at start: registry `CA0206BA903DC7F6C822FF9EC003A4AC5159437B5D1E04BF2C7BC3BE9198519B`; review `F13683ED89913CDA645DD29D7CCC87A1D2AEF2DB6993B9473FD92FC285CB00CA`; validator `835B6576D46CAEE0DD1E65E6151D1EB5FC1944F1251341A1463FE53897CDC706`; tests `6AA225E7072CA8EF5149AC261CA4EB8C6FBF018048111248B2D1A08DFB0FA9B9`.
- All ten original file hashes matched the preservation table above. Work in this phase was added only as working-tree changes; the original staged snapshot is retained.
- Q-net catalogue/detail pages were rechecked. The existing industrial 기사 HWP at `%TEMP%\securitylearning-source-recovery-02\qnet-industrial-current.hwp` still hashes to `101CE32A74F9C88E6FF80276F3F26D4FA7CE75DDE1E39C3F4C557EFED58C4AC2`; no installed HWP reader was found, so source content remains unverified.
- No SQL was executed. PostgreSQL enforcement, RLS, trigger behavior, and concurrency guarantees remain `UNVERIFIED`.

## Contract hardening artifacts

- `SQL_ENFORCEMENT_GAP_MATRIX.md` assigns row-local invariants to constraints/FKs, cross-row and graph rules to transaction triggers/locks, and actor identity/rights interpretation to server-owned policy.
- `POSTGRES_HARDENING_PROPOSAL.sql` sketches entity/lane registry, immutable relation-contract versions, endpoint checks, criterion-window and item-version checks, source expiry, publication transitions, cycle protection, current rights attestation, and credential-version-scoped projections. It is additive review material, not executable migration code.
- `PUBLISHABILITY_STATE_MACHINE.md` specifies server-loaded evidence and the exact review-state path; client lifecycle/rights flags are untrusted.
- `EVIDENCE_RECOMPUTATION_CONTRACT.md` specifies dirty generations, invalidation closure, stale-read rejection, and course-scoped projections.
- Python policy checks now include state transitions, current source/rights, lane isolation, typed relation contracts, stale projections, progress scope and version-window overlap. These are synthetic policy tests only.
- The full test run passed: 19/19 total (all 10 baseline tests retained and passing, plus 9 new negative cases). JSON parsing and fixture semantic validation also passed. SQL enforcement remains `UNVERIFIED` because no PostgreSQL instance was used.

## Phase F verification

- Preservation: all ten original untracked-file SHA-256 values still match the Phase A table. The four staged blob hashes still exactly match the start-of-task index snapshot; their newer working-tree edits remain unstaged (`AM`).
- Files: four new hardening design documents are untracked and intact. No new file was staged, and no commit, push, or merge was made.
- Validation: 19/19 unit tests passed; fixture JSON parse passed; fixture semantic validation returned no errors. `git diff --check`, `git diff --cached --check`, and the separate 14-text-file untracked whitespace scan reported no whitespace errors.
- Scope: no PostgreSQL, Supabase, disposable database, remote service, other worktree, or Securium was accessed or changed. The SQL proposal was not executed and remains `UNVERIFIED` for actual database enforcement.
- Remaining HOLD: Q-net Information Processing Engineer 2026 and 2027-2029 criterion originals and the Information Processing Industrial Engineer HWP contents were not read. The Q-net catalogue periods are recorded separately from those originals. Source reuse rights remain unresolved, so publication stays HOLD.
