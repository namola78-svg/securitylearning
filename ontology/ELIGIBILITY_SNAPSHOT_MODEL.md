# Isolated Eligibility Snapshot Model — proposed review contract

This module is an **isolated synthetic policy model**, not an operational
eligibility resolver, approved snapshot schema or content publication approval.
It implements the already-approved decision precedence `REJECT > HOLD > ELIGIBLE`
without changing the canonical DTO v1, existing Python publication model or API.

## Authority and inputs

`web/lib/server/eligibility-snapshot-model.ts` imports `server-only`. Its factory
closes over `readPrincipal`, `loadSnapshot`, `now`, `maxSnapshotAgeMs` and
`evaluationTimeoutMs` dependency
ports. The returned function accepts only five identifiers: content, content
version, concept, programme and programme version. Extra client fields including
learner, snapshot, approval, rights, verdict and clock are refused before loading.

The dependency ports currently have **synthetic test implementations only**.
`SERVER_STUB`, `SYNTHETIC_TEST`, a schema string, a UUID and a well-formed timestamp
are labels/shape checks, not proof of JWT signature, provenance, trusted review,
current rights, repository authorization or server ownership in production.
The caller of a future integration must authenticate the principal and implement
the approved canonical repository independently. No network endpoint accepts a
snapshot or exposes this model.

## Model gates

The model snapshot contains its exact target/learner, captured time, expiration,
simulated content lane/review/publication/rights states and evidence assertions.
Required assertion kinds are fixed by the module: OWNERSHIP, PERMISSION, SOURCE,
RIGHTS, REVIEW, PROGRAMME_VERSION, MAPPING and ASSESSMENT. This decomposition is a
**proposed local representation** of existing policy requirements, not a new
approved operational contract. The ASSESSMENT port must eventually resolve trusted
grading/rubric provenance; a learner's request score cannot supply it.

Each assertion needs a distinct ID, source reference, matching snapshot ID,
learner and all five target identifiers, server-stub authority, observation time,
an active half-open `[validFrom, validUntil)` interval and a recognized verdict.
Missing, duplicate, malformed, future or expired evidence becomes HOLD. A missing,
unsupported, stale or wrong-target snapshot becomes HOLD before its assertions
are considered. Snapshot maximum age is a required **server configuration**;
the tests' numeric value does not establish an operational freshness policy.
Clock and principal expiration are checked again after the asynchronous load.

The SEC-11 follow-up adds a required, explicitly configured evaluation timeout
and an optional server-supplied `AbortSignal` as a second evaluation argument.
One timeout covers both asynchronous ports. Each port receives the same internal
signal; pre-aborted calls start neither port. Abort or timeout yields sanitized
`HOLD / MODEL_INTERRUPTED`, even if a port later resolves positively or rejects.
Timers and model-owned listeners are removed on settlement. The tests' 100/1000ms
budgets are synthetic configuration, not an approved service SLA or rights TTL.
An ignored signal cannot forcibly stop a database query or release its connection;
transport/driver cancellation, bounded row/byte counts and CPU work remain separate
integration obligations. This model does not consume or emit HTTP streams.

For a valid root snapshot, all gates are collected. A usable REJECT outranks HOLD
and ELIGIBLE regardless of assertion order; invalid/stale purported REJECT claims
are not treated as verified rejections. A known snapshot learner mismatch is
REJECT. Content approval deficiencies, including SYNTHETIC, UNKNOWN, PROPOSED or
HOLD, remain HOLD unless a separate usable REJECT gate outranks them.

Tests may model an OPERATIONAL/PUBLISHABLE/AUTHORIZED row to exercise the positive
truth table. These are invented in-memory facts and do not alter any existing
synthetic fixture's rights, review, publication or competence metadata.

## Output and integration limits

Every result is frozen, marked `ISOLATED_SYNTHETIC_MODEL`, and has
`operationalAllowed: false`, `writeAllowed: false`, `projectionAllowed: false`,
including an ELIGIBLE model verdict. Reason codes contain no learner/content
values and are intended for internal review, not a public existence oracle.

This independent change is based directly on main commit
`3d8985622cd61150a8f735eef23e7a58a9a49a4c`. It does not include the P5 evidence
API, Auth transport or gate modules. Earlier isolated candidate
`96d5c2626db840e51053c0c97b2950974c9759b4` had a fixed-HOLD
`/api/learning/evidence` route; that candidate is historical validation context,
not an ancestor of this independent change. The model is not imported by any
route; no writer, projection callback, schema migration,
permission grant, Supabase or deployment is connected. No dirty projection is
required before accepting a new learning event: ingestion and projection read
freshness remain separate contracts, preventing a dirty-state ingestion deadlock.
The existing recomputation contract still governs projection reads and workers.

Before operational integration: approve/freeze the actual snapshot/repository
contract, prove real authenticated ownership/roles and rights/review provenance,
bind versioned grading and idempotent evidence/generation/ledger transactions,
validate RLS/concurrency/rollback on an authorized disposable database, and review
publication/deployment gates separately. Do not wire this model directly to an
allowing production route. Existing production and content publication HOLD stay.

See [SEC-11 integration review](SEC11_INTEGRATION_CONTRACT_REVIEW_20261027.md)
for pinned P5 interface differences, current-source findings and remaining gates.
