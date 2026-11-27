# SEC-11 rights evidence read contract — 2026-10-28

**Status: PARTIAL / operational integration and merge HOLD.** This is a review proposal only. No migration, grant, policy, function, Evidence row, or Projection change was applied.

## Scope and inputs

- Existing Draft: PR #136, base main, reviewed head before this supplement: 6f6cbf92cd96a70fbd8858e4a1d205a79727c44b.
- Catalog observation from 2026-10-27: [test-db-catalog-20261027.json](../diagnostics/sec11-p5/test-db-catalog-20261027.json), produced by the two read-only catalog queries in [catalog-review.sql](../diagnostics/sec11-p5/catalog-review.sql).
- Re-executed read-only role checks on 2026-10-28 against the named non-production Supabase project securitylearning-gate3b-test (PostgreSQL 17.11.0.003). No content, learner, auth user, Evidence, attestation, or binding values were returned.
- Repository main contains review/design SQL, not an applied migration for this reader path. Supabase reports only 20261020043357_gate3b_p4_auth_identity_acl_authenticated_only; the catalog's deployed schema has additional objects and constraints. Reconcile both before authoring any migration.
- A Supabase development branch could not be created because the connected plan does not support branching. The named non-production test project was used only for read-only transactions.

## Facts from the current catalog and role execution

| Check | Observation | What it establishes |
| --- | --- | --- |
| Role flags | sl_api_reader is NOLOGIN, NOINHERIT, NOBYPASSRLS. No membership grants it another reader role. The catalog membership entry is the database administrator as a member of sl_api_reader, not sl_api_reader inheriting a role. | A direct SET ROLE sl_api_reader test is possible from the administrative SQL connection; no reader role inheritance was found. |
| RLS | The selected 14 tables have both RLS and FORCE RLS. | Table owners do not silently bypass row policies in ordinary execution. This does not by itself prove a row-level allow/deny result. |
| Grants | sl_api_reader has SELECT grants on content, Evidence, rights attestation, rights binding, source, review-transition, reviewer, and credential-version tables. It has no SELECT grant on question_answer_key. | SQL privileges exist on the inputs, but SELECT grants alone do not make rows visible through RLS. |
| Rights binding policy | The only policy returned for rights_evidence_binding is ALL for sl_review_function_owner with USING (true) / WITH CHECK (true). No SELECT policy applies to sl_api_reader, PUBLIC, or an inherited reader role. | The direct reader has no policy path to binding rows under FORCE RLS. A catalog conclusion is distinct from a role-executed result. |
| SET ROLE read | Under SET LOCAL ROLE sl_api_reader, content SELECT COUNT(*) returned 9; Evidence and rights-binding SELECT COUNT(*) each returned 0. Only aggregate counts were returned. | Direct SELECT executes as the target role. The rights-binding result is fail-closed for the current database state, but zero rows alone cannot distinguish an empty table from rows filtered by RLS. Combined with the catalog policy set, the reader cannot obtain binding rows through this direct query. |
| Answer-key denial | Under SET LOCAL ROLE sl_api_reader, SELECT count(*) FROM ontology.question_answer_key failed with SQLSTATE 42501 (permission denied). | Direct-table privilege denial was exercised at runtime for this table. |
| Synthetic subject claims | The same reader query against learning_evidence returned 0 rows with each of two synthetic request.jwt.claim.sub UUID values. | These are not signed JWTs and there were no test fixture Evidence rows. This is not a cross-learner isolation proof. |
| Existing rights writer | record_rights_attestation exists as SECURITY DEFINER owned by sl_review_function_owner. It checks an active reviewer, source and locator binding, and latest-attestation supersession, then writes a binding, attestation, and audit event. Rights enum values are UNKNOWN, PENDING, AUTHORIZED, RESTRICTED, DENIED, EXPIRED. | This is an attestation write path, not an Eligibility Snapshot read contract. It was not invoked. |

### Runtime distinction

The sl_api_reader role did execute SELECTs against the test database. For rights_evidence_binding, the observed zero count is consistent with the missing SELECT policy; the catalog shows no applicable policy. Since there was no fixture row, the query did not prove how an existing binding row behaves. The answer-key 42501 result is a direct privilege-denial observation.

Two synthetic claim settings both returning zero do not prove that learner A can read A's fixture while being denied learner B's fixture. That needs two synthetic learner rows in a disposable isolated database and real request identity propagation. None were created here.

## Narrow server-owned Snapshot contract candidate

Do not add a table-wide SELECT policy for sl_api_reader or reuse sl_review_function_owner's ALL policy/function. Candidate boundary for a separately reviewed implementation:

1. Add a dedicated NOLOGIN, NOINHERIT, NOBYPASSRLS role such as sl_eligibility_snapshot_owner. It must not be a member of the review, ingest, worker, owner, or service-role roles.
2. Give that role only the SELECT grants and SELECT RLS policies needed for the explicitly enumerated Snapshot read-set. Keep FORCE RLS. Keep all INSERT/UPDATE/DELETE denied. Do not give the API reader direct SELECT on answer keys or broader database grants.
3. Expose one narrowly typed SECURITY DEFINER read function owned by that role. Pin an empty search_path, fully qualify object names, revoke EXECUTE from PUBLIC/anon/authenticated, and grant only EXECUTE to the server's sl_api_reader. Keep the function role non-login and non-inheritable. The reader must not be able to SET ROLE to the function owner.
4. Resolve the immutable content revision, programme/version, concept, lane and authenticated learner from server-owned state. Reject missing, ambiguous, stale or mismatched target identity. Do not take rights status, reviewer status, snapshot completeness, or a learner ID claim from the request body.
5. Read the complete evidence set in one consistent database snapshot and return only the fields needed by the server decision. Bind each attestation to its evidence binding, content, lane, locator, active reviewer and valid interval. Select the latest superseding attestation deterministically; do not fall back to an older AUTHORIZED row when the current row is RESTRICTED, DENIED, EXPIRED, absent, or malformed.
6. **2026-10-30 temporal clarification (candidate):** At one server-owned decision timestamp, require `effective_at <= decision_at` and either no expiry or `decision_at < expires_at`. Missing or future `effective_at` yields HOLD. Select the latest superseding row **before** checking this interval; do not filter out future rows and fall back to an older AUTHORIZED row. This conservative candidate returns HOLD even if that older row was authorized. The synthetic fixture fixes `decision_at` to `2026-10-29 00:00:00+00`; this is a test input, not a proposed frozen runtime clock. Treat absent, withdrawn/restricted, expired, incomplete, contradictory, stale, or unbound rights evidence as HOLD in the outer Eligibility contract unless a separately approved policy defines a verified REJECT case. Recheck relevant revision and rights generations at the write boundary before any future Evidence commit.
7. Keep learner Evidence under its current learner_id = current_auth_user_id() policy. Rights evidence is content-use authorization, not learner ownership. Return no unrelated learner rows, answer keys, raw source bodies, or unrestricted locator payloads.

### Review-only RLS/function sketch

The following illustrates a row-scoped policy shape for the binding table. It is not executable migration text; role existence, grants, and the complete read-set must be reviewed first.

```sql
-- Dedicated NOLOGIN / NOINHERIT / NOBYPASSRLS owner, used only by the
-- SECURITY DEFINER Snapshot reader. Do not grant role membership to sl_api_reader.
REVOKE SELECT ON ontology.rights_evidence_binding FROM sl_api_reader;
GRANT SELECT ON ontology.rights_evidence_binding TO sl_eligibility_snapshot_owner;

CREATE POLICY eligibility_snapshot_rights_binding_select
  ON ontology.rights_evidence_binding
  FOR SELECT TO sl_eligibility_snapshot_owner
  USING (
    dataset_lane = 'OPERATIONAL'::ontology.dataset_lane
    AND content_id = NULLIF(
      current_setting('app.sec11_snapshot_content_id', true), ''
    )
  );

-- The server-owned SECURITY DEFINER reader validates the resolved target,
-- sets the transaction-local scope itself, reads the bound evidence, then
-- returns a minimal completeness receipt. Grant EXECUTE only to sl_api_reader.
```

The function must set the scope from its validated server-resolved argument; no public setter is added. Since the binding row contains no active/withdrawn status, the function must also read and deterministically evaluate the latest matching rights attestation. Missing/invalid scope yields no visible binding and must map to HOLD. Do not reuse sl_review_function_owner or its ALL policy for this path. A separate SELECT policy for attestation/source/reviewer inputs must be scoped to the same target and justified individually.

This candidate does not yet define the immutable revision mapping, target argument set, all Snapshot tables, transaction isolation, or revocation freshness boundary. It must be reconciled with the deployed catalog, DTO v1, and the existing review function before a DDL proposal is finalized. It is not approved for application.

## Verification matrix

| Scenario | Result on 2026-10-28 |
| --- | --- |
| sl_api_reader direct content SELECT using SET ROLE | PASS for observed test database state (COUNT(*) = 9; aggregate only) |
| sl_api_reader direct rights-binding SELECT using SET ROLE | PARTIAL / fail-closed observation (0 visible rows and no applicable SELECT policy); row-with-fixture behavior NOT_RUN |
| sl_api_reader direct answer-key SELECT | PASS for denial (42501) |
| A/B cross-learner Evidence isolation with fixture rows | NOT_RUN; no rows were inserted and synthetic claims returned zero for both |
| Actual signed JWT, issuer/audience, expiry/revocation and auth-to-DB subject propagation | NOT_RUN |
| Rights withdrawal/revocation and missing-rights => HOLD through a server-owned resolver | NOT_RUN; no Eligibility Snapshot resolver was present in the inspected function set |
| Actual Next HTTP, database transaction, Evidence writer, ledger/generation atomicity and Projection | NOT_RUN |
| Existing 446 synthetic Vitest / interruption results from PR #136 | Preserved from 2026-10-27 review; not rerun in this environment |

No Evidence, learner, rights-attestation, binding, or source row values were returned; role tests reported only aggregate counts. No fixture rows were inserted. The record_rights_attestation function was not called. No operational integration, publication, merge, migration, grant, policy change, or Projection activation is authorized by this document. SEC-11 remains In Progress; operational and merge HOLD remains.


## 2026-10-30 synthetic temporal regression supplement

The [fixture execution record](../diagnostics/sec11-p5/POPULATED_RLS_FIXTURE_20261029.md#2026-10-30-temporal-regression-execution) records the new fixed-clock start/expiry assertions and PostgreSQL WASM runs. Its PASS_SCOPED result does not replace the historical 2026-10-28 observations above or establish a live server-owned Snapshot contract. Native PostgreSQL/psql and deployed integration remain NOT_RUN for this change.
