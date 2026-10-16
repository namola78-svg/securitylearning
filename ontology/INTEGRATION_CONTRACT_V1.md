# SecurityLearning Canonical Integration Contract v1 (Candidate)

**Status: CANDIDATE — NOT APPROVED FOR OPERATIONS.** This contract is a local design and validation artifact. It is not a database schema migration, a grant of content rights, an assertion that sources are verified, or approval to connect Slot 03 to a database. PostgreSQL remains the proposed sole canonical authority. The JSON Schema at `ontology/integration-contract-v1.schema.json` is the machine-readable shape; this document defines its policy semantics.

## Version and compatibility

Every DTO carries `dtoType` and `schemaVersion: "1"`. A consumer must reject an unknown version, DTO type, enum value, missing required field, wrong ID namespace, unexpected field, or invalid relationship direction. No silent coercion or fallback to a synthetic record is permitted in operational mode. A breaking change requires a new schema version and explicit adapter mapping.

`SourceRef.capturedAt` records when the source snapshot was captured. For `ExamStandardVersion`, `validFrom` is inclusive and `validTo` is exclusive; a null `validTo` means no declared end, not proof of currentness. Currentness is a server-side source/review check.

## Programme catalogue and identity

`CredentialSummary` uses a stable namespaced `id` plus a distinct `kind` (`credential` or `program`). The current Slot 02 draft catalogue contains these candidate IDs and classifications:

| Candidate ID | Kind | Draft display name |
|---|---|---|
| `cred:isms_p_auditor` | credential | ISMS-P Auditor |
| `cred:cppg` | credential | CPPG |
| `cred:info_sec_engineer` | credential | Information Security Engineer |
| `cred:info_sec_industrial_engineer` | credential | Information Security Industrial Engineer |
| `prog:sw_weakness_diagnostician` | program | SW Security Weakness Diagnostician |
| `cred:info_process_engineer` | credential | Information Processing Engineer |
| `cred:info_process_industrial_engineer` | credential | Information Processing Industrial Engineer |

These are catalogue identifiers from `SEVEN_CREDENTIAL_ONTOLOGY.md`, not evidence that every authority or criterion is verified. Credential and concept ID namespaces cannot be substituted for each other. `CredentialDetail` provides description, authority reference and standard-version IDs; programme/award type is not inferred from a display label.

## DTO catalogue

| DTO | Candidate v1 contract meaning |
|---|---|
| `CredentialSummary` | Stable credential/program ID, immutable kind, display label, review/data lane and source references. |
| `CredentialDetail` | Summary identity plus descriptive detail and linked standard-version IDs. |
| `ExamStandardVersion` | One programme’s versioned examination/standard scope, label, half-open effective interval, capture time, review state, lane and source references. Different periods are separate records. |
| `ConceptSummary` | Stable `concept:` ID, preferred label/language, server review state, lane and sources. |
| `ConceptDetail` | Concept summary fields plus definition. Labels and definitions do not serve as IDs. |
| `ConceptRelation` | A typed concept-to-concept assertion with contract version/digest, direction, subject/object, anchor/related concept IDs, confidence, validity, review state, lane and at least one source reference. v1 relation types are `broader`, `narrower`, `related`, `prerequisiteOf`, `implements`, and `mitigates`. Other relation families such as item mappings or assessment links need their own explicit reviewed DTO/contract. |
| `LearningContent` | Lesson, question reference, explanation or exercise metadata, programme/version context, server publication/rights/review state, lane, demo label and source references. |
| `Question` / `Explanation` | Separate DTOs with distinct `question:` and `explanation:` IDs, explicit question/content references, optional `item:` ExamItem ID, `concept:` IDs, versioned `examItemMappings`, and publication/rights/review/source fields. A question contains no answer key. A question ID or exam-item ID never stands in for a concept ID. Automated mappings require a human reviewer, rationale and approval before publication. |
| `LearningEvidence` | Append-only, learner-scoped event with event/content/concept/programme/version, event times, evidence state and lane. It is not a mutable mastery field or a competence claim. |
| `ConceptMasteryProjection` | Rebuildable learner/concept/programme-version projection derived from evidence, with estimate, confidence, evidence IDs/count, input generation, projection version, computed time and dirty marker. `competenceClaim` is always false. |
| `SkillStateProjection` | Rebuildable learner/skill/programme-version projection tied to evidence and approved mapping IDs. It is not a verified job/credential competence claim. |
| `UserCredentialProgress` | One row for one learner, one credential/program ID and one standard version. `scopeKey` is the tuple `learnerId|programmeId|programmeVersionId`; cross-version or cross-programme aggregation is rejected. |

## Relationship orientation

The relation registry remains authoritative for type semantics, inverse policy, endpoint constraints and relation contract digest. For this v1 UI projection, `OUTGOING` means `subjectId = anchorConceptId` and `objectId = relatedConceptId`. `INCOMING` means the stored subject is `relatedConceptId` and object is `anchorConceptId`. The UI must not flip direction based on a label or guess an inverse. Unknown type, stale relation contract version/digest, endpoint mismatch, inactive period, missing source, or state other than `PUBLISHABLE` is omitted from operational responses.

## Server-owned state and lanes

`reviewState`, `publicationStatus`, `rightsStatus`, `dataLane`, source-currentness and learner authorization are server-owned facts. Returned DTO fields are descriptive output, never authority to write or publish. The server reloads current canonical facts and rights attestations for every response/transition; it ignores client fields claiming approval, rights, reviewer identity, verification, lane, learner identity or publication state.

Only `OPERATIONAL` records passing current review/source/rights/audience/access checks may enter operational responses. `SYNTHETIC` fixtures are isolated in a visibly labeled demo response and must never appear in operational responses, even if a client claims that the content is approved. Proposed and unverified records remain HOLD. See `PUBLICATION_RESPONSE_POLICY.md`.

## Evidence and progress boundary

Evidence is append-only and learner-protected. Mastery, confidence and skill-state values are projections with explicit projection version and evidence lineage. Invalidation or correction increments the relevant evidence generation and makes previous projections stale until rebuilt; stale projections are omitted. Never present learning activity as competence certification. Progress keys include the programme and its version; do not combine grades across credentials or programmes.

## Candidate limitations

The required UI DTO does not define auth/session implementation, database privileges, row-level security, SQL constraints/triggers, transactional approval, evidence retention, or a standalone `ExamItem` catalogue DTO. Mapping references are carried with a `Question`; canonical mapping persistence remains the separate reviewed `credential_concept_mapping` model. These remain separate design and implementation work. Existing SQL enforcement gaps stay recorded in `ontology/SQL_ENFORCEMENT_GAP_MATRIX.md`; no SQL was changed or executed here.
