# Publication Boundary Report

## Implementation scope

The assessment behavior below describes the reviewed integration candidate [PR #43 at `1c39cd3266e0777d75c4b5580413cc623660251f`](https://github.com/namola78-svg/securitylearning/tree/1c39cd3266e0777d75c4b5580413cc623660251f), not a deployed service. The `main` baseline `0026f3bd3ca9d53aab732cad796a4f19ac514215` predates that server grading implementation. This independent documentation correction does not bring the candidate's code into `main` or assert that its behavior is already available there.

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
- Question DTOs and pre-submission attempt responses contain prompts and choices without answer keys or explanations. In the reviewed candidate, synthetic demo grading runs on the Next.js server through `/api/demo/assessments/attempts` route handlers. The existing synthetic keys and explanations are held in [`web/lib/server/demo-assessment-fixture.ts`](https://github.com/namola78-svg/securitylearning/blob/1c39cd3266e0777d75c4b5580413cc623660251f/web/lib/server/demo-assessment-fixture.ts), protected by `import "server-only"`, rather than a client grading fixture.
- The server releases correct choices and explanations only in a successfully submitted result, including a later authorized read of that retained result. Server-only grading does not mean that submitted-result feedback is never sent to the browser. See the candidate's [assessment flow and boundaries](https://github.com/namola78-svg/securitylearning/blob/1c39cd3266e0777d75c4b5580413cc623660251f/web/DEMO_ASSESSMENT.md).
- Attempts and results are stored in a process-local in-memory Map, with a 30-minute lifetime from creation, at most 128 attempts per process and 16 per creation group. A restart, another worker or another server instance cannot recover them; there is no durable database integration. Per-attempt HttpOnly/SameSite=Strict access cookies and server checks constrain demo reads/submissions, but do not establish authenticated learner identity. The shared grouping cookie is for capacity grouping, not learner authentication or a hard per-browser quota.
- Creation, read and submission require current eligible synthetic fixtures; changed or withdrawn manifests fail closed. Results remain `SYNTHETIC / UNKNOWN / PROPOSED / HOLD` with `competenceClaim: false`. Browser learning state is editable display convenience, not trusted learning evidence. Synthetic server grading supplies neither operational assessment authorization nor content publication permission.
- No official or rights-unverified third-party learning content was added.

## Required before any operational use

1. Approve and lock Canonical DTO v1 and the relation registry/version digest.
2. Implement a server-only repository that loads current canonical records and returns only verified, publishable records with current rights/review/source checks.
3. Add trusted authentication and learner ownership; ignore client-supplied lane, approval, rights, reviewer, learner, and publication claims.
4. Enforce programme and standard version scope for progress, evidence, and projections; rebuild projections after evidence invalidation and reject stale generations.
5. Retain the candidate's server-only synthetic answer-key and grading isolation. Before operational assessment use, implement and validate a trusted operational grading boundary with authenticated learner ownership, authorization and current content eligibility checks; the demo capability cookies are not a substitute.
6. Implement and validate durable, learner-scoped storage for operational attempts, results and evidence, including consistency across restarts/workers/instances. Do not promote process-local demo results or editable browser history into canonical evidence.
7. Validate SQL/RLS/transaction enforcement on authorized disposable PostgreSQL. This work did not connect to a database or validate its controls.

**Boundary status:** the previously reviewed local DEMO isolation remains separate from operational publication authorization **HOLD**. This documentation correction is not a new product execution result, main integration approval, merge authorization, operational deployment approval or content publication permission.
