# Disposable PostgreSQL validation candidate

This independent validation change starts from main
`3d8985622cd61150a8f735eef23e7a58a9a49a4c`. It adds a standalone workflow and
synthetic fixtures. No application route, DTO, ontology SQL, production role,
deployment, ingestion writer or Projection is connected or changed.

The workflow is intended to run the 16 native PostgreSQL cases that could not
start in the local development environment. That environment mapped only
UID/GID 0; a non-root PostgreSQL identity was unavailable. A local preflight
HOLD is not a database test pass. Runner allocation and workflow completion
must be verified separately.

## Two independent validation scopes

- **85 model tests:** offline, synthetic policy/manifest/receipt/repository
  examples. Their proposed event profiles, hash formats and rights/review
  currentness rules are not approved operational contracts. Every result
  keeps operational, writing and Projection permits false.
- **16 native cases:** a new local, socket-only PostgreSQL cluster with five
  synthetic tables. These test role-bound row access, read-only transactions,
  snapshot reads with a concurrent writer, inventory and byte integrity,
  timeouts, and failure recovery. The two fixture roles/UUIDs do not implement
  account authentication, JWT verification or a real Supabase session.

`pg_fixture` is a disposable test schema, not the project's `ontology` schema.
The reader's private grading port is deliberately unavailable. The integration
case must preserve HOLD rather than grant general reader access to answer keys.
A native fixture pass cannot approve the canonical adapter, actual source/rights/
human review evidence, real Auth/RLS, an ingestion transaction or publication.
PR #52's independent TypeScript model and fixed gates are not included or changed.

## Run locally in a suitable Linux environment

Use a non-root Linux user, or root with a mapped nobody UID/GID. The harness
accepts no external DSN and initializes a fresh `/tmp/sl-pg-disposable-*` cluster.
It creates only a private Unix socket with `listen_addresses=''`. Fixture DDL,
GRANTs, seed writes and privileged negative controls apply only to that cluster.
Its finally path stops and removes its own cluster; cleanup failure must keep
validation on HOLD. No root-identity shim or cloud resource is used.

From this directory, with Python 3.12 and Node.js 24:

```sh
python3 -m pip install --only-binary=:all: --require-hashes --target local-pg-runtime/python -r requirements-ci.txt
mkdir -p local-pg-runtime/packages
npm pack --ignore-scripts --json --pack-destination local-pg-runtime/packages @embedded-postgres/linux-x64@17.10.0-beta.17 > local-pg-runtime/package-receipt.json
python3 pg_read_validation/static_validate.py
python3 run_models.py
python3 run_models.py --gate
python3 pg_read_validation/run_native.py
python3 collect_evidence.py
```

The PostgreSQL package is locked independently by its committed SHA-512/SHA-1
metadata; Python validation wheels are hash-locked for Linux x86_64/Python 3.12.
Dependencies, binary archives, generated receipts and evidence are not committed.
No production application dependency or lockfile changes are required.

The dedicated workflow uses `pull_request`, read-only repository permission,
pinned actions and credentials-free checkout. Its artifact retains only these
fixture sources, receipts, synthetic test logs and a SHA-256 inventory. Current
run ID, attempt, source head and tested merge commit are recorded independently
of old CI evidence. Existing PR CI and all operational/content publication HOLDs
remain unchanged. No historical CI result validates this new tree.

The 9 offline evidence-gate regressions have their own receipt and are separate
from the 85 model tests and 16 native DB cases. The evidence collector writes
its summary and hash inventory before exiting
with code 2 on `VALIDATION_HOLD`. Missing/malformed receipts, source or run/attempt
mismatches, skipped/expected-failure tests, and unproved cluster cleanup cannot
produce a successful evidence step. Offline gate regression fixtures deliberately
fabricate receipt inputs; they validate the collector's exit/artifact behavior,
and do not count as execution of any native PostgreSQL case.
