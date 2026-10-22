# Review transition evidence contract

Status: local Python policy candidate based on PR #24 HEAD
`add5c4d0d0fc44430def3525a41399bc3d92da06`. No approval or lifecycle data
is written. This supplements the proposed `PUBLISHABILITY_STATE_MACHINE.md`;
its database/server controls remain UNVERIFIED.

## Stage-specific requirements

| Target | Required supplied facts | Does not establish |
| --- | --- | --- |
| SOURCE_VERIFIED | Current SOURCE_VERIFIED source; OFFICIAL or LICENSED identity, publisher, HTTPS URL and SHA-256; pinpoint locator bound to that source/digest; document inspection event bound to the exact assertion ID/version/digest and locator, inspection date and scope | Semantic expert approval, issuer signature, permission to reuse, or publication |
| EXPERT_APPROVED | All source evidence above, plus a distinct HUMAN_DIRECT_APPROVAL event with HUMAN actor, HUMAN_DIRECT method, APPROVE decision, SEMANTIC_ASSERTION scope, reviewer ID, rationale, approval/evidence IDs and date; exact assertion/source-evidence binding; matching legacy reviewer/rationale/approval IDs | Authentication or authority of the actual human |
| PUBLISHABLE | Rechecks the source/direct-event requirements and retains every prior source, locator, OPERATIONAL lane, automated-mapping approval-ID, domain/range, reviewer/rationale and content-rights denial | Runtime/DB enforcement, rights grants, or release authorization |

`sourceEvidence.kind=SOURCE_ASSERTION_VERIFICATION` describes inspection of the
specific assertion against its source location. A document-level
`SOURCE_DOCUMENT_VERIFIED` registry tag does not create this evidence. Dates
use existing inclusive-start/exclusive-end currentness rules; inspection and
approval dates must be ISO calendar dates, no later than the evaluation date,
and the approval cannot predate the inspection. Missing optional source
validity endpoints retain the existing open-ended convention.

Source bindings use `source.id`, `source.sha256`, `sourceLocator.id/sourceId/
sourceDigest/pinpoint`, and `sourceEvidence.sourceId/sourceDigest/
sourceLocatorId`. Both evidence objects bind `recordId`, `recordVersion`, and
`recordDigest` to the top-level candidate. `recordDigest` identifies the
immutable assertion payload, excluding its mutable lifecycle/evidence envelope;
the trusted loader must compute it from an agreed canonical serialization.
This validator compares supplied digests; it does not acquire or hash the source
PDF, reconstruct the assertion payload, or authenticate the publisher.

## Actual approval remains blocked

`humanApproval` is a separate event claim, never inferred from `reviewerName`,
`reviewerId`, a rationale, `humanApprovalId`, `delegatedAssessment`, document
verification, or AI_DELEGATED_BY_NAMED_REVIEWER. Existing AI history can coexist
with a later distinct direct event; history itself is never promoted.

This module has **no trusted actor-authentication adapter**. A structurally
complete REAL_WORLD_CLAIM still returns
`HUMAN_APPROVAL_AUTHENTICATION_UNVERIFIED`. Supplied authenticationStatus flags
(even VERIFIED) cannot remove that denial. Consequently this candidate cannot
authorize an operational EXPERT_APPROVED or PUBLISHABLE transition. Integrating
a real authenticated approval authority requires separate reviewed work; no
real approval or authentication result is invented here.

For deterministic tests only, `allow_synthetic_approval=True` is an explicit
keyword-only option. It requires both `datasetLane=SYNTHETIC` and
`humanApproval.evidenceOrigin=SYNTHETIC_TEST_ONLY`, as well as all direct-event
and source evidence. It can pass only the EXPERT_APPROVED policy simulation.
The PUBLISHABLE path forcibly disables the option, and the existing synthetic
publication denial remains. All test reviewers, approval IDs, URLs, hashes and
rights grants are fabricated; they are not evidence of any real expert decision.

## Failure and compatibility

`publishability_errors()` returns sorted denial codes and never mutates facts or
state. A caller must retain the previous state and HOLD on any error. There is
no production caller/transaction added here. `server_facts` is a trusted-input
contract, not a mechanism that makes a client dictionary trustworthy.

The original publication denial codes remain. New codes are
`SERVER_FACTS_REQUIRED`, `SOURCE_EVIDENCE_REQUIRED`, `SOURCE_IDENTITY_REQUIRED`,
`SOURCE_LOCATOR_BINDING_REQUIRED`, `SOURCE_ASSERTION_EVIDENCE_REQUIRED`,
`DIRECT_HUMAN_APPROVAL_REQUIRED`, `SYNTHETIC_APPROVAL_NOT_AUTHORITY`, and
`HUMAN_APPROVAL_AUTHENTICATION_UNVERIFIED`. Existing legacy-only callers now
receive evidence denials instead of a false success. Malformed evidence/dates
fail closed; missing evidence is not backfilled from registry Markdown.

The source registry, original verification note, DTO/schema/fixtures and rights
history are unchanged. One existing hypothetical rights test now expects the
additional evidence denials alongside its original RIGHTS_NOT_CURRENT denial.
The original 54 test methods remain, with 32 new regression methods covering
missing/malformed/stale/misbound evidence, AI/name/document substitutions,
synthetic versus operational authority, original final guards and no mutation.

Run `python -m unittest discover -s tests -v` (standard library only).
`ontology-transition-evidence.yml` runs Python 3.11 and 3.13 with exact PR-head
checkout, pinned actions, read-only permissions, no stored credentials, a
5-minute job budget and 30-day source-manifest/test-log artifacts. Actual CI
results must be read from the new run; PR #24's 3.12 success is not reused.

Expert approval **NOT_GRANTED**; actual approver authentication **UNVERIFIED**;
rights **UNKNOWN / NOT_ESTABLISHED**; publication **HOLD**. No main merge,
deployment, database change, real review event, or content publication.
