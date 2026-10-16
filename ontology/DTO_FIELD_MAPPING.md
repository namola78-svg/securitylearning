# DTO Field Mapping — Candidate v1

Slot 03 sources were read only: `ONTOLOGY_CONTRACT_COMPATIBILITY.md`, `UI_DATA_ADAPTER_PLAN.md`, `DEMO_DATA_CONTRACT.md`, `ONTOLOGY_UI_CONTRACT.md`, and `INTEGRATION_READINESS_REPORT.md`. `web/lib/data.ts` and `web/lib/learning-state.ts` were also inspected. Slot 03 files and code were not changed. This mapping describes adapter work that remains; it does not claim the UI is connected.

| Slot 03 field/behavior | Candidate v1 target | Mapping rule / current gap |
|---|---|---|
| `Course.id` route slug | `CredentialSummary.id` (`cred:` or `prog:`) | Do not treat slugs as canonical keys. Resolve a reviewed explicit alias map; preserve `kind`. |
| `Course.name`, category | `displayName`, `kind`, optional server authority reference | Display names are not IDs or proof of award type. Slot 02 draft classifies SW weakness diagnostician as `program`. |
| `Course.progress`, `studied`, `lessons` | `UserCredentialProgress` plus per-version `ConceptMasteryProjection` | Current progress percentages/counts are synthetic fixture presentation; do not migrate them as real learning evidence. Scope each row by learner/programme/version. |
| `Concept.id`, title | `ConceptSummary.id`, `preferredLabel`, `language` | Local slug (for example `least-privilege`) is not a canonical `concept:` ID. Require explicit mapping. |
| `Concept.definition`, summary | `ConceptDetail.definition` and source references | Current local text has no per-claim provenance/review fields. Candidate response requires reviewed sources before operational publication. |
| `Concept.related[]`, `prerequisites[]` | `ConceptRelation` | Local arrays lack relation type/direction/source/state/validity/confidence. Convert only from reviewed canonical edges; never infer type or reverse direction. |
| `quizQuestions[].id` (`q-*`) | `Question.id` (`question:`) | Preserve as generated learning-question identity; do not re-label as an official `item:`. |
| `quizQuestions[].conceptId` | `Question.conceptIds[]` | Map to stable concept IDs through an explicit verified mapping. Current local IDs are demo-only. |
| `quizQuestions[].explanation` | Separate `Explanation` DTO linked by `questionId` and `learningContentId` | Keep explanation rights, review, source, publication and lane checks independent from its question. Do not return an answer key with the question. |
| Official criterion / `ExamItem` | `Question.examItemId` (`item:`), `ExamStandardVersion`, `Question.examItemMappings[]` | Keep item and concept identities separate. Each mapping ref carries both IDs, programme version, mapping state/origin, source and review evidence fields; only a server-verified `PUBLISHABLE` mapping can support an operational question. Current MVP has no official item DTO. |
| `flashcards`, quiz and exam fixture records | `LearningContent` plus optional `Question` | Preserve `SYNTHETIC`, `HOLD` and visible DEMO marking. Current per-record rights/source/review metadata is absent. |
| `security-learning-state.completed/wrong/reviewed` | Local demo state only; future append-only `LearningEvidence` events | The hook stores three arrays under one localStorage key. Do not serialize this shape directly into canonical evidence. Define consent, identity, event schema and retention first. |
| No current mastery projection | `ConceptMasteryProjection` | Build from eligible evidence on the server, with input generation, dirty flag, algorithm version and lineage; block stale generations and never persist a client-edited mastery scalar. |
| No current skill-state projection | `SkillStateProjection` | Requires reviewed skill mapping and eligible evidence; carry the same generation/dirty barrier and must not imply professional competence. |
| No publication/access boundary | Server-side filter before DTO serialization | Client-provided rights/review/approval fields must be ignored. No auth or server repository exists in current MVP. |

## Direct compatibility status

`LearningDataSource` is a useful local fixture seam, but its current data types are not structurally or semantically compatible with these DTOs. A future adapter must add ID mapping, explicit relation conversion, version/provenance/right fields, learner scoping and server gates. No direct cast or fallback mapping is safe. Missing or ambiguous values fail closed as omitted/HOLD.

The accompanying `INTEGRATION_READINESS_REPORT.md` already marks local MVP verification PASS and canonical/operational integration HOLD. This candidate closes only the DTO-shape and local fixture-contract gap; it does not change that report's findings about auth, server access control, database enforcement, source verification or rights.
