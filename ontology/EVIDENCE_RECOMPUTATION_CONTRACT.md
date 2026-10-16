# Evidence invalidation and recomputation contract

Status: proposed derived-state contract. Evidence is learning history, not proof of competence. No learner or operational evidence was created during this task.

## Event model

1. Learning evidence is append-only. Corrections and withdrawals are new events referencing the exact event they invalidate; old rows are retained for audit.
2. A course-scoped event must include `learner_id`, `credential_version_id`, `concept_id`, event ID/time, source/content IDs, scoring rubric version, authority lane, and provenance. Unscoped practice may contribute only to a separate global concept projection and never to a credential score implicitly.
3. An invalidation event must resolve to an existing event, share the learner and scope, have a trusted actor/reason, and be idempotent. Reject cycles in invalidation references and self-invalidation.
4. SYNTHETIC evidence has an isolated lane and cannot enter operational projection inputs or counts.

## Scope generations and stale-state barrier

Maintain a monotonically increasing generation per `(learner_id, credential_version_id, concept_id, projection_kind)`. Appending evidence, invalidating an event, changing its eligibility, or withdrawing a referenced content/source increments the affected generation and marks it dirty in the same transaction. An invalidation must dirty every affected scope in which the referenced event was included; if projection lineage is unknown, dirty the learner/version/concept scope conservatively.

A recomputation worker snapshots the generation and eligible evidence set, applies the versioned algorithm and invalidation closure, then writes mastery/confidence/count plus input event IDs or a reproducible watermark and the generation. It clears `dirty` only with a compare-and-set that confirms the generation is unchanged. If new evidence arrives during calculation, the projection remains stale and a retry is scheduled.

The read path returns a projection only when all conditions hold:

- projection generation equals the current scope generation;
- scope is not dirty;
- algorithm version is supported;
- every included event is still eligible and no invalidation is unresolved;
- projection belongs to the requested credential version and learner.

Otherwise the service recomputes synchronously within limits, returns an explicit “recalculating” state, or omits mastery. It must never serve the previous value as current. Cache keys include learner, credential version, concept, projection kind, and generation; invalidation bumps generation and evicts derived search/RDF/UI caches.

## Programme isolation

Credential progress is keyed by `(learner_id, credential_version_id, concept_id, algorithm_version)`. Summaries are calculated only from evidence carrying the exact same credential version. A cross-programme query returns separate buckets and cannot sum or average them. Shared concept mastery is a different projection with an explicitly defined eligible evidence policy; it is not used as a credential score without a separate assessment rule.

## Failure and audit behavior

Evidence and invalidation insertion plus dirty marking are atomic. If the recompute queue is unavailable, leave the scope dirty and block stale reads. Record worker version, snapshot/generation, included and excluded event IDs or reproducible hashes, invalidation IDs, computed time, and errors. Rebuilds are deterministic for a fixed event snapshot and algorithm version. The learner can correct evidence; editorial roles cannot rewrite the learner event stream.

Database triggers, job delivery, generation compare-and-set, and cache invalidation remain `UNVERIFIED` until tested against a disposable PostgreSQL instance. No database may be used in this phase.
