# SEC-11 Trusted Eligibility / Fail-Closed integration review

2026-10-27 KST. **PARTIAL; operational integration, publication and SEC-11 completion HOLD.**
The model remains synthetic. No accepting operational API, writer or Projection
worker is introduced. Real JWT authentication, role-executed RLS, atomic writes,
concurrency and rollback were **NOT_RUN** in this review.

## Pinned inputs and authority

| Input | Reference / scope |
| --- | --- |
| Current main | `3d8985622cd61150a8f735eef23e7a58a9a49a4c`; re-read on 2026-10-27 |
| Original Draft PR #52 | `7be7c82536fa9a7f9f9b8c877043ce160b552da6`, tree `5907b5ae0962dec2f80a9429cf40e0295674c833`; remains open/Draft |
| P5 O28 package | `SecurityLearning_P5-O28_Stream_Gate_20261023.zip`, SHA-256 `beb4a41260f0f0aea0b0f907523d26b34926510c7cd4f64436e2e241b4ba5986` |
| P5 O27 package | `SecurityLearning_P5-O27_Next_Integration_Candidate_20261023.zip`; historical predecessor, not current main |
| Current DB observation | Named non-production `securitylearning-gate3b-test`; project identity confirmed before two catalog SELECTs; PostgreSQL 17.11.0.003 |
| Previous work reused | [P5 comparison](https://chatgpt.com/library?file_id=libfile_4d3df983710481919a89dfe7c8eed891&account_id=personal), [repository review](https://chatgpt.com/library?file_id=libfile_c35df86797fc819184c42669379b4024&account_id=personal), [isolated Next report](https://chatgpt.com/library?file_id=libfile_0885e3f347b48191afcc740a9f43214a&account_id=personal) |

The old Next candidate and its mock Auth/HTTP observations are historical evidence.
They are not this candidate's actual-JWT or Next transport results. Current main's
SQL files are design proposals; the deployed test schema has additional constraints
and roles. Neither source alone establishes the other environment's runtime state.
The Linear shared-notes call returned `Tool get_agent_context not found`; no notes
were obtained. SEC-11 itself was read successfully and remains In Progress.

## Interface comparison: no direct adapter is valid yet

| Boundary | P5 O28 isolated candidate | PR52 / current repository | Integration obligation |
| --- | --- | --- | --- |
| HTTP request | Exactly `conceptId,eventData,eventKind,idempotencyKey,learningContentId` | Model accepts exactly `contentId,contentVersionId,conceptId,programmeId,programmeVersionId`; no HTTP handler | Define a server-owned resolution of immutable content revision, programme and version; do not fill missing versions with defaults or latest |
| Principal | `verifyJwt(token)` returns `{id}`; delegates to Auth `/auth/v1/user` using test-injected fetch in tests | `readPrincipal` returns `{userId,expiresAt}` shape; UUID and epoch-ms checks, including after async snapshot read | Bind validated token subject, expected project/issuer/audience, expiry units and session/role freshness; do not decode unsigned claims to manufacture expiry |
| Resolver input | `eligibility({userId,contentId,conceptId})`; no event kind, versions or cancellation | Separate principal and target ports; fixed eight evidence kinds | Preserve event intention and server identity in the eventual contract. A wrapper cannot treat P5's userId as independently authenticated by PR52 |
| Resolver output | String verdict | Frozen result object with three permission flags always false | Never map `result.decision` alone into write permission; an object passed directly is HOLD in P5. Even the string ELIGIBLE ends at writer-not-implemented 503 |
| Time/cancellation | 5s request-body deadline; no eligibility deadline or abort forwarding | Original PR52 had no port timeout/cancellation; this candidate adds bounded synthetic evaluation | Wire genuine request/driver cancellation and resource release separately; the change does not patch or deploy P5 |
| Existing app auth | Not part of current main | Demo uses per-attempt opaque cookie capability and an in-memory attempt store | Demo cookie ownership is not an authenticated learner identity, JWT session or canonical Evidence ownership |
| Current UI adapter | Not an operational repository | `web/lib/canonical/adapter.ts:302` blocks OPERATIONS unconditionally | Keep this boundary; schema-valid DTOs and client state never authorize operations |

P5 source is preserved byte-for-byte as diagnostic fixtures, outside `web/lib` and
`web/app`. [Gate](../diagnostics/sec11-p5/fixtures/evidence-gate.mjs):19-23 authenticates
only through its dependency; :71-84 validates request shape and denies every path.
[Auth fixture](../diagnostics/sec11-p5/fixtures/evidence-auth.mjs):7-13 returns only
the id. Its 8192-character limit is checked after `response.text()` completes,
not as a streaming byte cap. A real bounded Auth response and redirect/endpoint
policy still need review. These files do not become production imports.

## Principal, ownership and all eight evidence contracts

`web/lib/server/eligibility-snapshot-model.ts` is server-only. Shape checks and
`SYNTHETIC_TEST` / `SERVER_STUB` labels are not provenance verification. A malicious
or incorrect server port can invent every positive model fact. The always-false
permission flags are therefore essential; this model is not a production resolver.

| Kind / boundary | Enforced in the isolated model | Required canonical evidence / unresolved contract |
| --- | --- | --- |
| Principal trust | UUID, safe integer epoch-ms expiry, before/after-load checks; missing/expired principal HOLD | Actual signature/JWKS or Auth validation, issuer/audience/project, revocation/session policy, verified subject-to-DB identity continuity. User-editable metadata never authorizes roles |
| OWNERSHIP | Root learner mismatch REJECT; assertion learner/snapshot/target mismatch HOLD | Evidence, attempt and trusted grading receipt must belong to the authenticated learner. Content author ownership and content-use rights are separate; learner need not be the author |
| PERMISSION | Usable REJECT dominates HOLD/ELIGIBLE | Server entitlement/audience/programme access and operation-specific role checks; fresh revocation and least privilege. A successful login alone is insufficient |
| SOURCE | Nonempty sourceRef, authority label, interval and target binding | `source_document` digest/version, review state, locator, valid dates and recheck_due. Capture time is not source verification; string reference is not a verified source |
| RIGHTS | Required assertion, interval, snapshot/learner/target match | Current attestation + binding + locator + content/lane/reviewer/revision/use scope; supersession, withdrawal/revocation and earliest expiry. `EXISTS(AUTHORIZED)` is insufficient |
| REVIEW | Required assertion and simulated PUBLISHABLE content flags | Real reviewer authorization, transition/rationale and exact revision; active reviewer UUID or client approval is not proof of a human review |
| PROGRAMME_VERSION | All five IDs must match snapshot and assertions exactly | DTO `examStandardVersionId` maps explicitly to Evidence `programmeVersionId` and DB `credential_version_id`, with programme, lane, kind and validity. Model's arbitrary nonempty string is not canonical namespace validation |
| MAPPING | Required and exactly target-bound | Current version/digest, concept vs exam-item distinction, approved relation and reviewer provenance; stale/wrong-revision mappings HOLD |
| ASSESSMENT | Required even in a model-positive result | Trusted server grade receipt, attempt owner, content/question revision, rubric and replay binding. EventData/score supplied by a learner is not trusted grading. Which events require assessment remains unresolved |

Every assertion needs a unique ID, matching snapshot/learner/all five IDs, a
recognized verdict, nonfuture checkedAt no later than capture and an active
`[validFrom, validUntil)` interval. Missing/duplicate/expired/malformed assertions
are HOLD. Valid REJECT outranks HOLD; an invalid/stale purported REJECT is not a
verified rejection. A stale/wrong-target root is HOLD before assertion processing.

Snapshot age is inclusive at maxSnapshotAgeMs; expiration is exclusive. These
checks do not verify source-specific recheck policy, complete read-set consistency,
revocations or the actual DB snapshot isolation. Operational freshness, deadline,
date-only Asia/Seoul boundaries and clock-skew policy still require a decision.

## Fresh read-only DB catalog findings

The two SELECTs read catalog/schema definitions only: 14 selected RLS tables,
101 column definitions, roles, privileges, policies, constraints and one identity
helper definition. No content/learner/auth.users rows or credentials were read.
No SET ROLE/JWT claims, DDL, DML, grants, migration or Auth request was executed.
See [query](../diagnostics/sec11-p5/catalog-review.sql) and
[observation](../diagnostics/sec11-p5/test-db-catalog-20261027.json).

| Observed fact | Consequence / limit |
| --- | --- |
| All 14 selected tables have RLS and FORCE RLS, owned by sl_ontology_owner; reader/ingest/worker are NOLOGIN, NOINHERIT, NOBYPASSRLS | Catalog configuration confirmed; role-executed allow/deny paths are NOT_RUN. Privileged catalog access is not a least-privilege API test |
| anon/authenticated lack ontology USAGE and selected table SELECT/INSERT/UPDATE/DELETE; ingest owner has USAGE but lacks selected table privileges including evidence INSERT | No audited writer established. Do not fix integration by broad grants, role membership or service-role bypass |
| sl_api_reader has USAGE and SELECT on content/evidence/rights binding, but no answer-key SELECT | Preserve answer-key isolation. A SELECT grant alone does not prove usable Snapshot access |
| rights_evidence_binding has only the selected ALL policy for sl_review_function_owner; no SELECT/PUBLIC policy applicable to sl_api_reader was returned; queried memberships give reader no such role | **Inference:** a simple reader SELECT cannot provide rights-binding evidence under these policies. No SET ROLE query was run, so runtime RLS is not claimed. A reviewed narrow read boundary is needed; do not grant it here |
| Content reader policy filters OPERATIONAL only; Evidence reader filters learner; generation reader filters learner+OPERATIONAL | Lane/learner policies do not establish current rights/review or complete response publication gating; Evidence read policy itself has no lane predicate |
| current_auth_user_id is postgres-owned SECURITY DEFINER, empty search_path, body `SELECT auth.uid()` | Helper forwards DB auth context; it does not verify a JWT signature or prove PostgREST propagation. Non-null auth.uid is not authentication evidence by itself |
| Evidence INSERT policy limits learner=current_auth_user_id, OPERATIONAL, LEARNER authority and six event kinds | Policy exists but ingest role's INSERT grant is absent; accepted event schema and correction/invalidation authority remain separate API decisions |
| Composite Evidence FK binds content+programmeVersion+programme+lane; invalidation FK binds evidence+learner+programme+version+concept+lane; learner references auth.users | Cross-scope constraints are present. FK presence does not prove right-to-use, current approvals, grading, idempotency or transaction atomicity |
| Rights attestation has five-column binding FK and same-content/lane supersession FK; reviewer references editorial_reviewer/auth.users | Referential binding exists; effective authorization and real human review are not established by metadata |
| learning_content has version_label and bigint row_version, no independent content_version_id among returned columns | PR52 contentVersionId still lacks an agreed immutable mapping. Display label and mutation generation are not equivalent to immutable revision identity |
| Matching ontology function names returned current_auth_user_id and bump_evidence_generation only | No Snapshot/Eligibility/ingestion resolver was found by that name pattern; this is not proof that no differently named function exists |

## Change in this candidate and executable evidence

The isolated factory now requires explicit `evaluationTimeoutMs` (positive safe
integer within the Node timer range). `evaluate(target, signal?)` receives optional
server execution context; both dependency ports receive one internal signal.
One timer covers identity and Snapshot reads together. Abort/deadline returns
sanitized HOLD/MODEL_INTERRUPTED, observes late rejection, ignores late positive
values, and removes model listeners/timers. No request field supplies this budget.
The existing 8-kind policy, rank and always-false permissions remain unchanged.

This bounds awaited asynchronous results. It cannot forcibly reclaim an ignored
database query, its socket/transaction or CPU-blocking work. It does not claim
transport propagation, bounded DB rows/bytes or authorization after a future commit.
The fixed eight kinds remain a model experiment, not an approved event policy.

| 2026-10-27 direct execution | Result and scope |
| --- | --- |
| Original PR52 model test before change | 106 PASS, synthetic ports |
| Modified model + new interruption tests | 124 PASS = existing 106 + new 18 |
| Full web Vitest | 35 files / 446 PASS = previous 428 + new 18 |
| TypeScript / ESLint / Webpack production build | Exit 0; build route list contains demo APIs only |
| Unchanged original O28 `node --test tests/*.mjs` | 26 PASS; includes body deadline and abort; mocked identity, native Request/Response |
| New pinned P5 regression `node --test diagnostics/sec11-p5/fail-closed.test.mjs` | 16 PASS; forged approval fields, safe errors, verdict mismatch, pre/mid-body abort, fault/UTF-8 and response cancellation |
| `node diagnostics/sec11-p5/gap-probe.mjs` | **OBSERVED_GAP**, not security PASS: after eligibility starts, abort is not forwarded and result waits for loader settlement; only userId/contentId/conceptId forwarded; after manual release final status still 503 |
| Existing CI119 re-read | Four jobs failure, runner_id=0 and steps=[]; no product checks ran |
| Actual JWT; role-executed RLS; transaction/replay/concurrency/rollback; current Next HTTP/browser transport | **NOT_RUN** |

Commands are relative to repository root except npm commands run in `web`.
Environment: Linux x86_64, Node 24.22.1, npm 11.9.0, locked Vitest 5.0.4 and
Next 16.4.2. `npm ci --ignore-scripts` installed the existing lock; dependencies
were not changed. Fake-timer cases use 100ms solely as a synthetic fixture value.
New P5 Node tests are explicit local commands, not automatically part of npm test
or the unchanged GitHub workflow. No Windows/WSL/Android or current REA result is claimed.

## Remaining integration gates

1. Freeze immutable content revision identity and its binding to rights, mappings,
   question/rubric and grade receipt. Preserve bigint precision; keep DTO v1 unchanged
   until a separately reviewed versioned change is needed.
2. Define event-specific requirements and payloads: scored responses vs attempts,
   confidence/review, unscoped practice, correction/invalidation. Do not waive one
   of the eight model requirements by guessing. Keep learner self-report separate
   from assessor/official evidence and competence claims.
3. Implement a request-scoped authentication/read adapter only after project/issuer,
   expiry/session, audience/role and least-privilege reader contracts are agreed.
   Resolve the rights-binding reader policy gap without elevating to reviewer/writer.
4. Produce a consistent server read receipt with policy/schema/source/mapping/revision
   versions and expiry; detect changes/revocations again at the write boundary.
   A server-created object or a label change from STUB to SERVER is insufficient.
5. In an authorized disposable integration scope, prove signed JWT A/B ownership,
   wrong issuer/project, expired/revoked identity, insufficient permission and
   direct-table denial. Preserve verified identity into DB; exclude answer keys.
6. Bind idempotency and canonical payload digest to learner/scope; atomic evidence,
   ledger and generation updates; conflict/replay/concurrency/rollback; no partial
   commit or Projection invocation on failure. Do not require clean Projection
   before ingestion: dirty ingestion must not deadlock future learning.
7. Prove actual request/body/response and driver cancellation, late errors, deadlines
   and cleanup in Next transport; hold stale Projection reads until generation CAS.
8. Obtain a new CI result for the submitted tree; review merge and operational/content
   release gates separately. Keep SEC-11 In Progress and publication HOLD.

Sources: [DTO V1](INTEGRATION_CONTRACT_V1.md):50-60,
[schema](integration-contract-v1.schema.json):123-185,
[recomputation](EVIDENCE_RECOMPUTATION_CONTRACT.md):8-36,
[SQL gap matrix](SQL_ENFORCEMENT_GAP_MATRIX.md):15-30,
[original PR52](https://github.com/namola78-svg/securitylearning/pull/52),
[CI119](https://github.com/namola78-svg/securitylearning/actions/runs/40089026373),
[SEC-11](https://linear.app/securitylearning/issue/SEC-11/trusted-eligibilityfail-closed-api-통합-상태-검증).
Official authentication reference reviewed: [Supabase server-side auth](https://supabase.com/docs/guides/auth/server-side/advanced-guide)
and [RLS](https://supabase.com/docs/guides/database/postgres/row-level-security).
The changelog markdown endpoint could not be fetched in this environment; no
Supabase SDK/API/schema implementation is introduced in this candidate.
