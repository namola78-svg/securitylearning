# SEC-11 populated-RLS / Snapshot isolated fixture candidate (2026-10-29)

**Status (2026-10-30): CODE_CANDIDATE; PGLITE_WASM_EXECUTION=PASS_SCOPED; NATIVE_POSTGRES_PSQL=NOT_RUN; operational integration/merge=HOLD.**

## Basis and limits
Compare with [2026-10-28 rights read contract](../../ontology/SEC11_RIGHTS_READ_CONTRACT_PROPOSAL_20261028.md) and [read-only database role probe](role-select-tests-20261028.sql). Existing deployed catalog shows `sl_api_reader` SELECT grant on `ontology.rights_evidence_binding`, but no applicable SELECT RLS policy. The previously observed zero rows cannot by themselves prove populated-row denial. `learning_evidence` has an RLS predicate based on `current_auth_user_id()`. Nothing here changes these deployed policies.

## Run
Create a **fresh disposable PostgreSQL database**, with admin rights to create roles. Do not run against production, staging, the existing named Supabase test project, or any database containing user data. Run:

```sh
psql -X -v ON_ERROR_STOP=1 -d "$SEC11_DISPOSABLE_DB_URL" -f diagnostics/sec11-p5/populated-rls-fixture-20261029.sql
```

PowerShell equivalent (only after creating a fresh disposable local database and setting its URL):

```powershell
if (-not $env:SEC11_DISPOSABLE_DB_URL) { throw 'Set the fresh disposable local database URL first' }
psql -X -v ON_ERROR_STOP=1 -d $env:SEC11_DISPOSABLE_DB_URL -f diagnostics/sec11-p5/populated-rls-fixture-20261029.sql
if ($LASTEXITCODE -ne 0) { throw 'SEC-11 fixture failed' }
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
| Future-effective AUTHORIZED row only | HOLD |
| Restricted row superseded by future-effective AUTHORIZED | HOLD |
| Authorized row superseded by future-effective AUTHORIZED | HOLD; no fallback to the older authorization |
| Authorization starts exactly at decision time and expires later | ELIGIBLE in synthetic fixture only |
| Authorization expires exactly at decision time | HOLD |
| Current valid rights | ELIGIBLE **in synthetic fixture only**, never operational permission |

All 11 rights cases use one constant `decision_at = '2026-10-29 00:00:00+00'::timestamptz`. Start is inclusive; expiry is exclusive. Fixture timestamps explicitly specify UTC, so changing the session timezone does not move a boundary. The latest row is selected by `effective_at DESC, id DESC` **before** checking its interval; a future latest row causes HOLD rather than fallback. Each assertion emits a synthetic-only notice. Existing learner isolation, populated-binding denial and answer-key denial assertions are preserved.

The script sets synthetic session claim text, **not signed JWTs**, and compares a synthetic rights decision; it cannot prove live request identity validation, deployed `current_auth_user_id()`, source/reviewer joins, actual version-resolution, real Snapshot-read function, production Projection blocking, or atomic writer behavior. The `ELIGIBLE` fixture case is not an actual approval. No dedicated SECURITY DEFINER function is deployed.

## Evidence accounting
- **HISTORICAL**: 2026-10-27 PR #136 local Vitest 446 PASS; do not relabel as rerun.
- **HISTORICAL**: 2026-10-28 non-production role SELECT: content 9, Evidence 0, binding 0; answer key SQLSTATE 42501.
- **HISTORICAL CANDIDATE**: this file + fixture SQL authored 2026-10-29; that version was DB execution **NOT_RUN**. The new execution below does not retroactively change that record.
- **NOT_RUN**: real signed JWT A/B, actual deployed populated table access, real rights revocation, live server-owned Snapshot, write-time generation checks, operational Projection.

No operational database, GRANT/RLS, Canonical Authority or Projection should be changed without separate authorization. External expert approval is not a mandatory prerequisite for continuing isolated candidate work.

## 2026-10-30 temporal regression execution

Reviewed input: PR #136 head `e2250b02417ecfc99a33af17ca3adf55fb525f0a`, SQL blob `80bd7c111f3dc785fb80eee24f9dc0ce1b6e3d7e`, rights-read-contract blob `bfc90063dd2f0dea953430811ee55a795c3da147`. The missing start-time check was in this non-operational synthetic decision; this is not a demonstrated deployed vulnerability.

Native `psql`, a native PostgreSQL server and Docker were unavailable. A separate temporary tool directory installed exact `@electric-sql/pglite@0.5.13` with install scripts disabled. No repository package manifest, lockfile, workflow or application dependency was changed. The optional [runner](run-populated-fixture-pglite.mjs) creates a fresh in-memory PostgreSQL WASM database for **each** scenario, accepts a local SQL file only, removes the sole psql `ON_ERROR_STOP` directive, and executes the remaining SQL without rewriting its policies or decision query. SQL errors reject the run. The backend reports PostgreSQL 18.6 / PGlite 0.5.13; Node v24.22.1 on Linux.

New result: **6/6 runner scenarios PASS_SCOPED**, exit code 0. See [machine-readable execution log](populated-rls-fixture-pglite-20261030.json) for exact SQL SHA-256, backend version, notices, expected mutation failures and rollback checks.

| Scenario | New observed result |
| --- | --- |
| Full SQL with session timezone UTC | All 11 rights assertions and original synthetic role/RLS assertions passed |
| Full SQL with session timezone Asia/Seoul | Same assertions passed |
| Remove future-effective guard | Expected SQLSTATE P0001 at future-only: expected HOLD, got ELIGIBLE |
| Filter future rows before selecting latest | Expected P0001 at future-after-authorized: expected HOLD, got ELIGIBLE |
| Change start rejection `>` to `>=` | Expected P0001 at effective-boundary: expected ELIGIBLE, got HOLD |
| Change expiry rejection `<=` to `<` | Expected P0001 at expiry-boundary: expected HOLD, got ELIGIBLE |

After every successful or intentionally failing transaction, catalog queries found **0 fixture roles and 0 fixture schemas**. The negative variants exist only in runner memory and are never saved to the fixture. Mutation PASS means the runner observed the intended failure, not that the broken SQL passed.

To reproduce from the repository root in PowerShell, install the optional test engine outside the repository:

```powershell
$sql = (Resolve-Path diagnostics/sec11-p5/populated-rls-fixture-20261029.sql).Path
$kit = Join-Path ([IO.Path]::GetTempPath()) ('sec11-pglite-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $kit | Out-Null
npm install --prefix $kit --ignore-scripts --no-audit --no-fund --save-exact '@electric-sql/pglite@0.5.13'
if ($LASTEXITCODE -ne 0) { throw 'PGlite tool installation failed' }
Copy-Item diagnostics/sec11-p5/run-populated-fixture-pglite.mjs $kit
node (Join-Path $kit 'run-populated-fixture-pglite.mjs') $sql
if ($LASTEXITCODE -ne 0) { throw 'SEC-11 WASM regression failed' }
```

Native PostgreSQL/psql execution remains **NOT_RUN**. WASM is a single-process, single-connection execution of the synthetic SQL, not native server compatibility, signed JWT/auth propagation, concurrent sessions, deployed RLS, a live Snapshot resolver, real rights approval, writer atomicity or production integration evidence. The historical 2026-10-27/28 results above were not rerun or relabeled. SEC-11 stays In Progress; merge, operational integration and publication remain HOLD.

