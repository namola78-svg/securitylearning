# Publication and Response Policy — Candidate v1

**Policy status: candidate design only.** The local Python checks below exercise this policy model; they do not prove SQL, RLS, triggers, service authorization or concurrent transaction behavior.

## Authority boundary

The request carries identifiers and learner actions only. The trusted server loads canonical records, current sources, relation registry contracts, rights attestations, audience rules, review events and authenticated learner identity. Client-sent `reviewState`, `publicationStatus`, `rightsStatus`, `dataLane`, `sourceCurrent`, `rightsCurrent`, `reviewerId`, `approved`, `learnerId` or similar claims never grant permission. Unknown or missing server facts deny/omit by default.

## Operational response predicate

For each candidate record, include it only when all relevant conditions hold:

1. `dataLane == OPERATIONAL` and the record belongs to the requested canonical ID/version.
2. `reviewState == PUBLISHABLE`; all required source locators are present, current, in-period and verified.
3. For content/questions: `publicationStatus == PUBLISHABLE`, `rightsStatus == AUTHORIZED`, a current rights attestation covers the intended display/audience/use, and content review is current.
4. For relations: relation type/version/digest is supported, endpoint types and IDs are valid, direction matches stored subject/object, source is current, interval is active, and review state is publishable.
5. For official criteria/questions: explicit programme and standard version are active for the effective date; an item ID remains distinct from mapped concept IDs; every item-to-concept mapping is explicit, current and `PUBLISHABLE`. Automated mapping requires a trusted human approval event and rationale.
6. For evidence and projections: caller has trusted learner ownership; evidence is eligible; derived projection generation is current and not dirty. Public/other learners’ responses omit these private values.

Any failed, stale, expired, unresolved, unsupported or absent gate returns omission/HOLD. Return stable denial codes in trusted logs; do not disclose another learner’s existence or state.

## Synthetic demo lane

`DEMO_SYNTHETIC` is an explicit, visibly labeled local response mode. It may return only `SYNTHETIC` data and may not label it official. `OPERATIONS` never returns `SYNTHETIC`, even if the caller sends approval claims or a fixture happens to contain `PUBLISHABLE` text. Do not fall back to the demo lane when an operational query fails.

## Question handling

The public `Question` DTO contains prompt and choices but no answer key. The server grades submissions using protected current content and returns a result DTO only after the attempt. The schema rejects unrecognized `answerKey` or `clientApproved` fields. Official question rights require their own rights review; public availability is not a license.

## Evidence/projection behavior

`LearningEvidence` is append-only and learner-scoped. Invalidation/correction marks dependent projection generations dirty. `ConceptMasteryProjection` and `SkillStateProjection` are recomputed from eligible evidence plus the current approved mapping/projection algorithm; dirty or mismatched generations are omitted. `mastery` and `confidence` describe estimates, not a competence claim. Do not aggregate progress across credential/programme versions.

## Fail-closed outcomes

| Condition | Operational outcome |
|---|---|
| Unknown DTO or relation-contract version/type/direction | Reject validation; omit record |
| Required field/source missing or malformed | Reject DTO; omit record |
| Relation not `PUBLISHABLE` or source/interval stale | Omit relation |
| Rights unknown, pending, restricted without policy, denied or expired | Omit content; HOLD |
| Client claims approval/rights/identity | Ignore claim; reload trusted server facts |
| Synthetic record requested in operations mode | Omit; `SYNTHETIC_PUBLICATION_BLOCKED` in internal test model |
| Learner identity/ownership unresolved or projection stale | Omit private response/projection |

## Enforcement gap

This is an application policy contract, not proven database enforcement. Preserve `ontology/SQL_ENFORCEMENT_GAP_MATRIX.md` and `ontology/POSTGRES_HARDENING_PROPOSAL.sql` as separate design artifacts. Actual enforcement requires review plus authorized disposable PostgreSQL validation of constraints, transaction ordering, roles, RLS and race behavior; no such validation occurred in this task.
