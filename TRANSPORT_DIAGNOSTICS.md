# Search recovery transport diagnostics (Draft; publication HOLD)

This candidate is based on PR #43 (`1c39cd3266e0777d75c4b5580413cc623660251f`, tree `88704817effd0ef514d4f839817c9b1601034ad2`). It adds observation of the original standalone search recovery runner. All product code, dependencies, security settings, HTTP assertions, six search recovery groups, failure-evidence controller and other existing checks remain unchanged.

The historical Development `ECONNRESET` happened during the API overflow POST following browser capacity feedback. Three subsequent six-group runs and five idle-boundary conditions did not reproduce it. This candidate does not establish a cause or implement a product fix. Its synthetic reset fixture is observer calibration, not historical reproduction.

## Execution and evidence

From `web`, run `BROWSER_MODE=development node ../diagnostics/run-search-transport.mjs` (or `production`, with its normal build prerequisite). It starts the unchanged runner with a process-specific preload. No `NODE_OPTIONS` is used, so Next CLI children and browsers are not instrumented. There is no added retry, request mutation, response body reader, timeout or keep-alive setting. Existing intentional browser interceptions in later groups remain present.

The observer records runner `node:http.request` calls to loopback demo assessment endpoints and the matched owned Next CLI's parent-side lifecycle. Browser networking, `fetch`/Undici, HTTPS, Next descendants and unrelated processes/endpoints are outside its scope. Events contain normalized endpoint kind, method, monotonic time, local sequence IDs, status, socket reuse/idle state and allowlisted error codes. It excludes request URLs, assessment IDs, headers, cookies, bodies, process paths/arguments/environment and arbitrary error text. Source context contains tracked repository paths and hashes, Git commit/tree/parents, requested PR head, CI run/attempt, mode and Node version.

`web/test-results/search-transport/<mode>/` contains `context.json`, bounded `events.jsonl` (maximum 5000 events), `probe-outcome.json` and `runner-outcome.json`. The wrapper rejects stale directories. The preloader requires a clean tracked checkout, verifies the requested head is the checkout or a raw direct parent (also valid at shallow depth 1), or checks deeper ancestry when objects are available, and in CI matches `GITHUB_SHA`. After the unchanged runner finishes its own cleanup, the wrapper checks source hashes, trace/context digests and agreement with the original result commit/tree/mode. A passing runner must retain all six groups.

Recording errors never throw from asynchronous observation callbacks: they mark failure and allow the original runner to finish cleanup. Storage failure, a trace limit, missing/invalid evidence or a nonzero runner result makes the step fail. Startup evidence errors fail before the runner starts. A synchronous fallback records direct exit, which the wrapper rejects as incomplete. Abrupt kill, cancellation, resource exhaustion or host loss may leave partial evidence or prevent upload; completeness is never claimed in that case. Synchronous writes/listeners can change timing. A passing observation run cannot disprove an intermittent race.

The existing four CI jobs and every original check/artifact step remain. Only the two normal search recovery command lines are wrapped. An additive Node calibration step covers actual reused-socket reset, private-data exclusion, non-target exclusion, write failure, trace limit, summary failure, preservation of runner failure and refusal to overwrite evidence, and shallow-checkout acceptance/rejection before startup. A separate `always()` upload retains the trace for 30 days, including failed runs. The existing PR #38 failure injection steps are not preloaded and retain their separate artifacts.

## Boundaries

This is a separate Draft diagnostic candidate. This follow-up does not modify or merge PR #37/#38/#39/#40/#43/#44, main or production. P5 Supabase INSERT permission remains HOLD. No database, RLS, migration, deployment, approval or publication action is included. Next.js stays pinned to 16.4.2 with `experimental.agentUpgrade: 'security'` from PR #43. Future `ECONNRESET` evidence needs evaluation at the same source/run/attempt; do not add retries or declare a root cause from the calibration fixture.

## Initial CI failure and correction

CI #109 on `e005166abacc09f49fc5c9b8304f19bfd7b6cfcc` failed both preloaded normal runs before application startup: the depth-1 checkout lacked the requested parent object required by `merge-base`. Its logs, failed outcomes and remaining test results are retained separately. The correction reads parent IDs from the checkout commit object (`cat-file -p`), without changing checkout depth or weakening source identity. Positive/negative depth-1 fixture tests verify that a raw direct parent is accepted and an unrelated requested head is rejected. This diagnostic startup failure is separate from the historical transport reset.

## SEC-15 owned CLI lifecycle follow-up

The follow-up starts from fixed PR #44 `cd83997738b2b49a68ea737d608416b8d56e875d`. It fills a diagnostic evidence gap: the earlier HTTP trace could observe a socket close without recording when the runner asked its own Next CLI to stop or observed its exit. It does not reproduce or establish the cause of the historical reset.

The process-specific preloader also observes `node:child_process.spawn` and the returned owned child's `kill` calls. It matches only the current Node executable, the resolved Next CLI path, the runner's web working directory and its exact mode/hostname/port argument structure. The executable, arguments, environment, port and operating-system PID are not serialized. Next/browser children receive no preload or `NODE_OPTIONS`. The original standalone runner and all web files are unchanged.

The existing `events.jsonl` gains `server-created`, `server-spawn`, `server-kill-request`, `server-kill-result` or `server-kill-error`, `server-error`, `server-exit` and `server-close` events. A local serverId and the **same monotonic atMs clock as request/socket events** allow comparison of the parent-observed sequence. Only allowlisted signal/error names, boolean kill acceptance and integer/null exit codes are recorded. Unknown signal/error values are normalized; the original return value or thrown error is passed back unchanged. Observation storage/limit failure still allows owned cleanup and fails the diagnostic result afterward. Finalization restores the HTTP, spawn and per-child kill functions.

The wrapper requires exactly one complete owned CLI lifecycle (created/spawned/exited/closed), no process observation error, matching event counts/IDs, and a monotonic trace, in addition to all existing source/trace/runner/six-group checks. A path/layout mismatch or missing lifecycle cannot silently produce a passing diagnostic run. It does not require a forced stop: an unrequested exit can be recorded separately.

Interpretation limits:

- A kill request is a call made by the runner; an accepted return does not by itself prove signal receipt or termination. Exit/close observations remain distinct.
- Spawn does not establish application readiness. CLI exit does not identify the exact listener or internal worker shutdown time, and descendants remain unobserved.
- Event order is the order observed in the runner process, not proof of kernel ordering or causation. Synchronous observation can still affect timing.
- A synthetic server terminated during a pending request calibrates pre-header reset and post-header body-abort visibility; it is not the original application error.

Dependency-free local calibration uses real loopback HTTP sockets and synthetic Node child processes. The new nine cases cover both mode argument shapes, pre-/post-header interruption, unrequested nonzero exit, original signal errors/kill return values, unrelated/near-match process exclusion, private-data exclusion, write/limit failures with owned cleanup and hook restoration. Together with the unchanged eight existing observer/source-identity cases:

```sh
node --test diagnostics/transport.test.mjs diagnostics/server-lifecycle.test.mjs
```

The existing calibration CI step runs both files; no original CI check, artifact, permission, request policy, retry, timeout or keep-alive setting is removed or changed. A fresh instrumented application run must be reported with its own HEAD/checkout/tree; previous CI #110 does not verify this new lifecycle code.
