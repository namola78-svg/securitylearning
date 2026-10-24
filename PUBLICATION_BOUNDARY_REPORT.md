# Publication Boundary Report

## Implementation scope

As of 2026-10-24 (KST), the assessment behavior below describes the repository implementation on [`main` at `2b5ec48769f6ebb9f915d0faa3de576230718352`](https://github.com/namola78-svg/securitylearning/tree/2b5ec48769f6ebb9f915d0faa3de576230718352), merged through [PR #46](https://github.com/namola78-svg/securitylearning/pull/46). This main snapshot includes the Next.js server-only synthetic answer-key and grading implementation. Repository integration is complete; it does not establish operational deployment, authenticated assessment service availability or content publication permission. Operational publication remains **HOLD**.

### Historical baselines

The earlier `main` baseline `0026f3bd3ca9d53aab732cad796a4f19ac514215` predates server grading. The previously reviewed integration candidate [PR #43 at `1c39cd3266e0777d75c4b5580413cc623660251f`](https://github.com/namola78-svg/securitylearning/tree/1c39cd3266e0777d75c4b5580413cc623660251f) and [PR #45](https://github.com/namola78-svg/securitylearning/pull/45)'s independent documentation correction are historical review inputs. At that time, the document correction alone did not integrate the implementation into main. PR #46 subsequently integrated both; that pre-merge description no longer describes the current main snapshot.

PR #45 was closed after its correction was included in PR #46, and SEC-14 is Done for that completed integration work. This follow-up addresses only the post-merge document inconsistency; it does not reopen or repeat SEC-14.

### Verification evidence scope

[CI #111, attempt 1](https://github.com/namola78-svg/securitylearning/actions/runs/40039635078) completed successfully for PR #46 HEAD `b687b147d799964d51289f2459768d1326383483`: Web checks, Browser regressions, Flashcards (production) and Flashcards (development). Its tested merge checkout `0a04232cecacec066d5cc879c4940683964ac596` and merged main `2b5ec48769f6ebb9f915d0faa3de576230718352` share tree `f10aaf5fce735cb6aa75385384582afcdc36675e`.

| Evidence | Applicability to this documentation follow-up |
| --- | --- |
| CI #111 product execution | Historical execution evidence for unchanged implementation, fixtures, dependencies, tests and workflows, after verifying their path/mode/type/blob identity against the tested tree. It is not a CI run on the revised document or the follow-up commit. |
| New document and change-scope validation | Recheck current implementation statements and pinned references, historical/current separation, unchanged publication boundaries, Markdown/whitespace, and the exact one-file delta. CI #111 cannot validate these new words. |
| New PR checks and operational use | Record any newly triggered checks under their own run and source identities. CI #111 is not a substitute for checks required on the new PR, deployment verification or operational authorization. |

## Local demo mode

The only active data mode is `DEMO_SYNTHETIC`. Slot 03's local authored lessons, relationships, questions, and candidate programme data are marked synthetic. DTO fixture content carries `publicationStatus: HOLD`, `rightsStatus: UNKNOWN`, `reviewState: PROPOSED`, `dataLane: SYNTHETIC`, and `demoLabel: true` where the v1 DTO requires those fields.

The UI may render the Slot 03 synthetic learning examples only as visibly marked DEMO content. For clarity, adapter decisions distinguish `demoUiAllowed` from `operationalAllowed`; demo rendering never implies publication permission.

## Operations mode

`loadCanonicalUiData("OPERATIONS")` returns `TRUSTED_SERVER_BOUNDARY_UNAVAILABLE`. `contentAccessDecision` and `relationAccessDecision` both keep `operationalAllowed: false`. This stays false for synthetic data and for DTOs altered to claim `PUBLISHABLE`, `AUTHORIZED`, or `OPERATIONAL`.

The client does not decide rights, review, source currentness, publication, lane, or learner identity. No operational server response exists in this MVP. There is no client-side fallback from an unavailable operations request to the demo lane.

## Relation handling

Local relation hints are `PROPOSED` / `SYNTHETIC`. The ontology may show them only as “DEMO relationship hints,” with relation type and direction retained. They are not presented as approved learning assertions. Operations access is blocked. Current relation registry digest authority and operational endpoint/access checks remain unimplemented.

## Rights and question handling

- `HOLD` or unknown-rights content is not publishable. Local synthetic material may appear only as DEMO UI fixtures with explicit labels.
- Question DTOs and pre-submission attempt responses contain prompts and choices without answer keys or explanations. In the current main implementation, synthetic demo grading runs on the Next.js server through `/api/demo/assessments/attempts` route handlers. The existing synthetic keys and explanations are held in [`web/lib/server/demo-assessment-fixture.ts`](https://github.com/namola78-svg/securitylearning/blob/2b5ec48769f6ebb9f915d0faa3de576230718352/web/lib/server/demo-assessment-fixture.ts), protected by `import "server-only"`, rather than a client grading fixture.
- The server releases correct choices and explanations only in a successfully submitted result, including a later authorized read of that retained result. Server-only grading does not mean that submitted-result feedback is never sent to the browser. See the current main snapshot's [assessment flow and boundaries](https://github.com/namola78-svg/securitylearning/blob/2b5ec48769f6ebb9f915d0faa3de576230718352/web/DEMO_ASSESSMENT.md).
- Attempts and results are stored in a process-local in-memory Map, with a 30-minute lifetime from creation, at most 128 attempts per process and 16 per creation group. A restart, another worker or another server instance cannot recover them; there is no durable database integration. Per-attempt HttpOnly/SameSite=Strict access cookies and server checks constrain demo reads/submissions, but do not establish authenticated learner identity. The shared grouping cookie is for capacity grouping, not learner authentication or a hard per-browser quota.
- Creation, read and submission require current eligible synthetic fixtures; changed or withdrawn manifests fail closed. Results remain `SYNTHETIC / UNKNOWN / PROPOSED / HOLD` with `competenceClaim: false`. Browser learning state is editable display convenience, not trusted learning evidence. Synthetic server grading supplies neither operational assessment authorization nor content publication permission.
- No official or rights-unverified third-party learning content was added.

## Required before any operational use

1. Approve and lock Canonical DTO v1 and the relation registry/version digest.
2. Implement a server-only repository that loads current canonical records and returns only verified, publishable records with current rights/review/source checks.
3. Add trusted authentication and learner ownership; ignore client-supplied lane, approval, rights, reviewer, learner, and publication claims.
4. Enforce programme and standard version scope for progress, evidence, and projections; rebuild projections after evidence invalidation and reject stale generations.
5. Retain main's server-only synthetic answer-key and grading isolation. Before operational assessment use, implement and validate a trusted operational grading boundary with authenticated learner ownership, authorization and current content eligibility checks; the demo capability cookies are not a substitute.
6. Implement and validate durable, learner-scoped storage for operational attempts, results and evidence, including consistency across restarts/workers/instances. Do not promote process-local demo results or editable browser history into canonical evidence.
7. Validate SQL/RLS/transaction enforcement on authorized disposable PostgreSQL. This work did not connect to a database or validate its controls.

**Boundary status:** PR #46's main integration is complete. The integrated synthetic DEMO implementation remains separate from operational publication authorization **HOLD**. This follow-up changes documentation only; it is not a new product execution result, further merge authorization, operational deployment approval, database-change approval or content publication permission.
