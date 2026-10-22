# PR15 Development timeout investigation

This isolated follow-up starts at PR15 `6adbe5be46e0524a50c298cdc58a4251dc411ec5`.
CI #67 failed its Development CLI body warmup, HTTP startup and first search
navigation. Its original failure, reports and attempts remain unchanged.

While this comparison was prepared, PR15 advanced to
`34305359bfa944d4078d7f670ab54f0d0a822f40` with an owned-worker IPC readiness
fix. This candidate incorporates that parent without rewriting it. The CI
matrix therefore validates the readiness-fixed source on both Node versions;
the original-source local controls below remain separate historical evidence.

## Observed facts and uncertainty

- CI #67 Web used Node 24.21.0 and Next 16.4.0. Its first CLI Development body
  warmup timed out with zero lifecycle cases; HTTP startup also timed out, and
  search `page.goto` exceeded its existing 60-second deadline.
- CI #66 used Node 24.22.0 and passed those steps, but it tested the different
  PR13 source. That comparison alone cannot attribute the failures to Node.
- An exact reconstruction of all 169 PR15 Git blobs matched tree
  `bc65754dc255cd4756de92ba14e609f9f63962fa`. The unmodified Development CLI body
  verifier passed locally on Node 24.19.0 (also with CI=true after a Production
  build), Node 24.21.0 with an empty Development output directory, and Node
  24.22.0. Each run passed all five existing lifecycle cases without extending
  deadlines. Local commit identities differ; tree and source hashes bind them.
- The original Development HTTP suite also passed 59/59 on local Node 24.21.0.
  Local search-browser execution was unavailable because the Chromium download
  was truncated; it is not counted as a browser pass. The separate CI matrix
  must provide that execution evidence.
- The original CI failure has not yet been reproduced under controlled CI
  conditions. Neither a Node defect nor a deterministic PR15 code regression
  is established. A new green execution would show non-reproduction, not prove
  a historical root cause or retroactively change CI #67.
- Installed Next 16.4.0 source explicitly prints the Ready banner before loading
  configuration; its worker sends nextServerReady after startServer completes.
  The parent's 20 readiness/provenance regression cases passed locally. These
  establish the synchronization gap and its test contract, not a controlled
  reproduction of every historical timeout.

## Controlled GitHub comparison

The separate `dev-runtime-diagnostics.yml` workflow runs only for the named
diagnostic branch targeting PR15. It uses independent Ubuntu runners pinned to
Node 24.21.0 and 24.22.0, fail-fast disabled and a 20-minute budget per runner.
The existing PR CI and its Web 15-minute / flashcard 20-minute budgets stay
unchanged. No Node version is adopted as a product fix.

Each matrix job installs the same lockfile, builds Production, then runs the
existing Development body, HTTP and search commands in their original order,
using the parent's initialized-worker readiness contract.
It sends no extra warmup requests and retains the original assertions and
30/60-second request/navigation deadlines. Later probes still run after an
earlier failure when their prerequisites succeeded. A failed command remains
a failed job; tee uses GitHub's explicit bash pipefail semantics.

Before installation, the existing dependency-free provenance helper records
requested HEAD, actual checkout/tree, run/attempt and every tracked web source
hash. The report also records both workflow hashes, actual Node/npm versions,
Node component versions and initial runner resources. Always-run steps retain
command/build/install logs, step outcomes, existing body/search reports, browser
version/checkpoints/failure and the available Next Development trace for 30 days.
Artifacts have distinct Node/head/run/attempt names. This is diagnostic evidence,
not a replacement for the full PR CI or historical CI artifacts.

## Scope

Only this workflow and note are added relative to PR15 at `34305359`. Product
files, package/lockfile, existing verifiers, normal PR CI, publication policy and
DTO V1 are byte-unchanged from that parent. The parent's test-harness changes
are identified separately above. No PR10 archival integration, PR13 creation-recovery merge or PR6 diagnostic
reconciliation is claimed. Keep Draft / SYNTHETIC / UNKNOWN / PROPOSED / HOLD.
