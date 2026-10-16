# Publication Boundary Report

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
- Question DTOs contain prompts and choices without answer keys. Local demo grading still reads the pre-existing synthetic answer fixture in the client because this MVP has no server; production questions must use a trusted server grading path before operational use.
- No official or rights-unverified third-party learning content was added.

## Required before any operational use

1. Approve and lock Canonical DTO v1 and the relation registry/version digest.
2. Implement a server-only repository that loads current canonical records and returns only verified, publishable records with current rights/review/source checks.
3. Add trusted authentication and learner ownership; ignore client-supplied lane, approval, rights, reviewer, learner, and publication claims.
4. Enforce programme and standard version scope for progress, evidence, and projections; rebuild projections after evidence invalidation and reject stale generations.
5. Move answer keys and grading behind the trusted server boundary.
6. Validate SQL/RLS/transaction enforcement on authorized disposable PostgreSQL. This work did not connect to a database or validate its controls.

**Boundary status:** local DEMO isolation verified; operational publication authorization **HOLD**.
