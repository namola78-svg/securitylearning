# Demo Data Contract

## Provenance

All records in `web/lib/data.ts` are original synthetic learning examples created for this MVP. They are not extracted from an exam, official source, JLabs, or a production system. Each visible learning route identifies demo content. Publication/review status is HOLD.

## Types and separation

- `Course`: local route key, display name, category, description, and synthetic progress counts.
- `Concept`: local ID, one demo course association, unit, summary, definition, example, related concept IDs, and prerequisite IDs.
- `flashcards`, `quizQuestions`, and `exams`: synthetic exercise data. Quiz answer indices are zero-based. They do not model any credential's verified evaluation scheme.
- Browser learning state is separate from fixture records: `{ completed: string[]; wrong: string[]; reviewed: string[] }`. It is a learner interaction projection, not evidence of competency.
- `LearningDataSource` is the typed access boundary. `syntheticLearningDataSource` is its local implementation; screens use its typed listing and lookup helpers. A future database implementation must preserve these DTO boundaries and metadata requirements.

## Persistence boundary

`security-learning-state` is a disposable localStorage key. No API, user identity, external persistence, or canonical ontology is created. Invalid/missing storage falls back to empty state. If storage is unavailable, in-session interactions remain usable.

## Future adapter boundary

Screens consume typed local records through `web/lib/data.ts`. Replace these fixture accessors with a repository adapter that returns versioned concept/course DTOs from the Slot 02 PostgreSQL canonical ontology. Preserve source reference, rights/license, version, and review status fields; keep learner evidence and mastery projections separate; reject unresolved authority/provenance/currentness; keep publication HOLD by default. Do not treat local IDs or current relations as canonical keys.
