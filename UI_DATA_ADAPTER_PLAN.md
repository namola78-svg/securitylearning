# UI Data Adapter Plan

## Current boundary

`web/lib/data.ts` defines `LearningDataSource` and `syntheticLearningDataSource`. Screens use local synthetic records. `web/lib/learning-state.ts` stores `{ completed, wrong, reviewed }` in localStorage under `security-learning-state`; this is demo interaction state, not canonical evidence or competence. Keep the current fixture path for local use.

## Future server-side boundary

Keep UI code behind a typed repository interface. Implement a server-only canonical adapter only after Slot 02 identifiers and DTO version are approved. Next pages remain Server Components by default; interactive widgets receive serializable, already-authorized DTOs. The browser never connects to PostgreSQL or receives DB credentials.

Planned interface (not implemented):

```ts
interface LearningRepository {
  listProgrammes(): Promise<ProgrammeRef[]>;
  getConceptLearning(input: {
    conceptId: string;
    programmeVersionId?: string;
    learnerId?: string;
  }): Promise<ConceptLearningResponseV1 | null>;
  listReviewItems(input: {
    learnerId: string;
    programmeVersionId: string;
  }): Promise<ReviewQueueV1>;
}
```

## Mapping and policy rules

1. Validate `schemaVersion`; reject unknown required-field versions instead of silently coercing.
2. Use canonical opaque IDs for credentials/programmes, versions, concepts and exam items. Keep current slugs as demo route aliases.
3. Keep `exam_item` separate from `concept` and learning questions. Require explicit, versioned mappings; never infer an official item from a quiz question ID.
4. Represent relations as typed directed edges with confidence, review state, validity and source. Missing direction/type is an error or omitted edge, never an inferred relation.
5. Attach programme/version to official criteria and questions; enforce effective dates and canonical currentness.
6. Return content only when publication is `PUBLISHABLE`, rights are `AUTHORIZED`, attestation is current, reviewer approval exists, and source/audience gates pass. Unknown, expired, stale, or restricted without policy returns omission/HOLD.
7. Enforce policy on the server. Ignore client-supplied rights, approval, synthetic/official, learner ID, and authorization claims. Resolve learner identity through an approved trusted server session design.
8. Tag fixtures `SYNTHETIC`, keep them in a separate adapter/namespace, label demo mode, and exclude them from production responses.

## Progress, evidence and projections

- Store learner evidence as append-only events in a separate protected domain, scoped to learner and canonical content/programme version.
- Separate events (attempt, response, review, confidence self-report, invalidation/correction) from derived `Mastery` and `Confidence` projections.
- Recompute affected projections after evidence invalidation/correction; retain algorithm version, evidence watermark/count, computation time and uncertainty.
- Scope progress by learner and credential/programme version. Never sum or compare grades across credentials.
- Keep localStorage state demo-only. Do not migrate it into production evidence without an explicit data and consent policy.

## Failure behavior and gates

When identity, current version, source, rights, review, mapping or access is unresolved, omit the content or show an explicit not-found/HOLD state. A production canonical lookup must not fall back to synthetic content. Resolve the blockers in `INTEGRATION_READINESS_REPORT.md` before adapter implementation. No API route, database connection or migration was created in this task.
