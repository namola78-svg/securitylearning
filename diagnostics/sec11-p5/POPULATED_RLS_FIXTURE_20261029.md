# SEC-11 populated-RLS / Snapshot isolated fixture candidate (2026-10-29)

**Status: CODE_CANDIDATE; DB_EXECUTION=NOT_RUN; operational integration/merge=HOLD.**

## Basis and limits
Compare with [2026-10-28 rights read contract](../../ontology/SEC11_RIGHTS_READ_CONTRACT_PROPOSAL_20261028.md) and [read-only database role probe](role-select-tests-20261028.sql). Existing deployed catalog shows `sl_api_reader` SELECT grant on `ontology.rights_evidence_binding`, but no applicable SELECT RLS policy. The previously observed zero rows cannot by themselves prove populated-row denial. `learning_evidence` has an RLS predicate based on `current_auth_user_id()`. Nothing here changes these deployed policies.

## Run
Create a **fresh disposable PostgreSQL database**, with admin rights to create roles. Do not run against production, staging, the existing named Supabase test project, or any database containing user data. Run:

```sh
psql -X -v ON_ERROR_STOP=1 -d "$SEC11_DISPOSABLE_DB_URL" -f diagnostics/sec11-p5/populated-rls-fixture-20261029.sql
```

The file starts a transaction, creates unique fixture roles/schema and test rows, exercises RLS, then ROLLBACKs. A failed assertion stops the run and the session rollback discards the transaction. The caller must check exit code 0 and end-of-run ROLLBACK. Never set the disposable DB URL to a live project.

## Cases and expected result
| Case | Expected |
|---|---|
| Reader SELECT grant, populated binding table, no reader policy | Zero visible rows |
| A JWT-sub claim and 2 populated Evidence rows | A visible, B hidden |
| B JWT-sub claim and 2 populated Evidence rows | B visible, A hidden |
| Reader direct answer key SELECT | SQLSTATE 42501, caught as expected |
| No rights binding | HOLD |
| Superseding restricted rights | HOLD (never reuse earlier authorized record) |
| Expired rights | HOLD |
| Wrong target/version | HOLD |
| Incomplete Snapshot | HOLD |
| Current valid rights | ELIGIBLE **in synthetic fixture only**, never operational permission |

The script sets synthetic session claim text, **not signed JWTs**, and compares a synthetic rights decision; it cannot prove live request identity validation, deployed `current_auth_user_id()`, source/reviewer joins, actual version-resolution, real Snapshot-read function, production Projection blocking, or atomic writer behavior. The `ELIGIBLE` fixture case is not an actual approval. No dedicated SECURITY DEFINER function is deployed.

## Evidence accounting
- **HISTORICAL**: 2026-10-27 PR #136 local Vitest 446 PASS; do not relabel as rerun.
- **HISTORICAL**: 2026-10-28 non-production role SELECT: content 9, Evidence 0, binding 0; answer key SQLSTATE 42501.
- **NEW CANDIDATE**: this file + fixture SQL authored 2026-10-29. DB execution **NOT_RUN** until exit code, PostgreSQL version, disposable DB identification, script SHA, and redacted run log are recorded.
- **NOT_RUN**: real signed JWT A/B, actual deployed populated table access, real rights revocation, live server-owned Snapshot, write-time generation checks, operational Projection.

No operational database, GRANT/RLS, Canonical Authority or Projection should be changed without separate authorization. External expert approval is not a mandatory prerequisite for continuing isolated candidate work.
