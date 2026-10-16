# Publishability state machine

Status: proposed server contract. No transition was applied to a database or external service.

## State flow

```text
PROPOSED -> SOURCE_VERIFIED -> EXPERT_APPROVED -> PUBLISHABLE
    |               |                  |                 |
 REJECTED       REJECTED           REJECTED          SUPERSEDED
```

`REJECTED` and `SUPERSEDED` are terminal for that record version. A correction creates a new assertion/version with a new audit trail; it does not reopen or silently edit a published edge. `PUBLISHABLE` can be revoked through a separate withdrawal event, which removes it from all read projections and increments their invalidation generations.

## Server transition contract

| Requested transition | Server must load and verify | Deny when |
|---|---|---|
| `PROPOSED -> SOURCE_VERIFIED` | Exact official or licensed source document; digest when acquired; pinpoint locator; source status/review date; applicable validity; endpoint IDs exist; relation contract version and digest match | Catalogue-only evidence is substituted for an unread document; source/locator unresolved; source expired or requires recheck; endpoint missing; relation contract not reviewed |
| `SOURCE_VERIFIED -> EXPERT_APPROVED` | Authenticated human reviewer distinct from automated importer; semantic rationale; type/domain/range and direction review; mapping scope comparison; prerequisite acyclicity; no unresolved conflict | Reviewer is absent/untrusted; relationship is reversed or unsupported; scope difference is unresolved; cycle exists; reviewer state came only from client payload |
| `EXPERT_APPROVED -> PUBLISHABLE` | All prior facts remain current; required source and rights gates pass; reviewer approval event exists; target lane is OPERATIONAL; mapping version is active for the asserted date | Source/currentness or rights expired; source locator missing; record is SYNTHETIC; automated origin lacks human approval; type/range invalid; API client requested a state directly |

The server ignores client `reviewState`, `publishable`, `rightsState`, `reviewerId`, `sourceVerified`, and approval booleans. A request names the desired operation and expected row version only. The server loads all evidence and actor identity from trusted storage/authentication, validates it in one transaction, appends a transition event, performs an optimistic version check, and writes an audit record.

## Required database controls

- Revoke direct update privileges on lifecycle, rights, lane, reviewer, and source verification fields from API/editor roles.
- Expose narrowly scoped transition procedures owned by a non-login database role; pin `search_path`; check trusted caller identity; write audit and transition rows atomically.
- Use FK/check constraints for IDs, allowed state values, date order, digest shape, and typed entity identity.
- Use transaction triggers/procedures for relation type/lane equality, current source and rights status, criterion version activity, cycle checks, and state transitions.
- Concurrent cycle writes share a transaction lock keyed by relation type or graph partition; version overlaps lock the parent credential. Retry serialization failures and rerun all checks.
- Publication/read APIs require `review_state=PUBLISHABLE`, current source, current rights for content, and `dataset_lane=OPERATIONAL` at query time. Expiry or withdrawal invalidates caches and exports.

## Stable denial codes

`INVALID_REVIEW_STATE_TRANSITION`, `EXPERT_APPROVAL_REQUIRED`, `SOURCE_NOT_CURRENT`, `PUBLISHABLE_SOURCE_REQUIRED`, `RELATION_ENDPOINT_TYPE_MISMATCH`, `RELATION_DIRECTION_REVIEW_REQUIRED`, `PREREQUISITE_CYCLE`, `UNREVIEWED_MAPPING_NOT_PUBLISHABLE`, `RIGHTS_NOT_CURRENT`, `SYNTHETIC_PUBLICATION_BLOCKED`, `CRITERION_VERSION_NOT_ACTIVE`, `OPTIMISTIC_VERSION_CONFLICT`.

The local Python tests exercise this policy model with synthetic records. They are not proof that SQL functions, database roles, row-level security, or concurrent transactions enforce it; those remain `UNVERIFIED`.
