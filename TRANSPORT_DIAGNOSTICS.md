# Search recovery transport diagnostics (Draft; publication HOLD)

This independent main-target Draft candidate adds fixed PR #47 `74f9cbac79f991a7ba7ef8c3861dc919fcce1272` owned CLI lifecycle observation to main after the PR #49 merge, `3d8985622cd61150a8f735eef23e7a58a9a49a4c` (tree `c94734bb701dfc26c0b5c07c49ae724ff9627002`). PR #49 already integrated the original PR #44 transport probe. The incremental change is seven paths: this document, the calibration workflow argument, three existing diagnostic modules and two new lifecycle fixture/test files. All other 196 main files, including all 152 web files, remain mode/type/blob identical. The publication-boundary report remains blob `bcdf385fe9df1b7e69217e818621170d5fe6b7bc`. JavaScript and workflow bytes are copied exactly from fixed PR #47; source PRs are unchanged.

CI #112 validates the earlier PR #47/PR #44 stack. CI #117 validates the exact tree merged by PR #49. Neither is execution evidence for this new combined tree. Local review commit `934cc8fd606340ab500c8cfddd553d52f22c0d0b` passed 17 diagnostic cases, 92 existing Node regression cases and 39 Python cases, plus 203-file source identity checks in both modes. The submission changes only this document from that reviewed tree; code and workflow are identical. Product build, browser and GitHub CI results require a fresh source-bound execution; local calibration cannot stand in for them. The PR execution record must distinguish unstarted CI from an executed failure. Main integration and operational publication remain separate.

The historical Development `ECONNRESET` happened during the API overflow POST following browser capacity feedback. Three subsequent six-group runs and five idle-boundary conditions did not reproduce it. This candidate does not establish a cause or implement a product fix. Its synthetic reset fixture is observer calibration, not historical reproduction.

## Execution and evidence

From `web`, run `BROWSER_MODE=development node ../diagnostics/run-search-transport.mjs` (or `production`, with its normal build prerequisite). It starts the unchanged runner with a process-specific preload. No `NODE_OPTIONS` is used, so Next CLI children and browsers are not instrumented. There is no added retry, request mutation, response body reader, timeout or keep-alive setting. Existing intentional browser interceptions in later groups remain present.

The observer records runner `node:http.request` calls to loopback demo assessment endpoints and the matched owned Next CLI's parent-side lifecycle. Browser networking, `fetch`/Undici, HTTPS, Next descendants and unrelated processes/endpoints are outside its scope. Events contain normalized endpoint kind, method, monotonic time, local sequence IDs, status, socket reuse/idle state and allowlisted error codes. It excludes request URLs, assessment IDs, headers, cookies, bodies, process paths/arguments/environment and arbitrary error text. Source context contains tracked repository paths and hashes, Git commit/tree/parents, requested PR head, CI run/attempt, mode and Node version.

`web/test-results/search-transport/<mode>/` contains `context.json`, bounded `events.jsonl` (maximum 5000 events), `probe-outcome.json` and `runner-outcome.json`. The wrapper rejects stale directories. The preloader requires a clean tracked checkout, verifies the requested head is the checkout or a raw direct parent (also valid at shallow depth 1), or checks deeper ancestry when objects are available, and in CI matches `GITHUB_SHA`. After the unchanged runner finishes its own cleanup, the wrapper checks source hashes, trace/context digests and agreement with the original result commit/tree/mode. A passing runner must retain all six groups.

Recording errors never throw from asynchronous observation callbacks: they mark failure and allow the original runner to finish cleanup. Storage failure, a trace limit, missing/invalid evidence or a nonzero runner result makes the step fail. Startup evidence errors fail before the runner starts. A synchronous fallback records direct exit, which the wrapper rejects as incomplete. Abrupt kill, cancellation, resource exhaustion or host loss may leave partial evidence or prevent upload; completeness is never claimed in that case. Synchronous writes/listeners can change timing. A passing observation run cannot disprove an intermittent race.

The existing four CI jobs and every original check/artifact step remain. Only the two normal search recovery command lines are wrapped. An additive Node calibration step covers actual reused-socket reset, private-data exclusion, non-target exclusion, write failure, trace limit, summary failure, preservation of runner failure and refusal to overwrite evidence, and shallow-checkout acceptance/rejection before startup. A separate `always()` upload retains the trace for 30 days, including failed runs. The existing PR #38 failure injection steps are not preloaded and retain their separate artifacts.

## Boundaries

This is an independent Draft diagnostic composition. It does not merge any source PR, main or production. P5 Supabase INSERT permission remains HOLD. No database, RLS, migration, deployment, approval or publication action is included. Next.js stays pinned to 16.4.2 with `experimental.agentUpgrade: 'security'` from PR #43. Future `ECONNRESET` evidence needs evaluation at the same source/run/attempt; do not add retries or declare a root cause from the calibration fixture.

## Initial CI failure and correction

CI #109 on `e005166abacc09f49fc5c9b8304f19bfd7b6cfcc` failed both preloaded normal runs before application startup: the depth-1 checkout lacked the requested parent object required by `merge-base`. Its logs, failed outcomes and remaining test results are retained separately. The correction reads parent IDs from the checkout commit object (`cat-file -p`), without changing checkout depth or weakening source identity. Positive/negative depth-1 fixture tests verify that a raw direct parent is accepted and an unrelated requested head is rejected. This diagnostic startup failure is separate from the historical transport reset.

## SEC-15 owned CLI lifecycle follow-up

The lifecycle portion comes from PR #47, which was originally reviewed against fixed PR #44 `cd83997738b2b49a68ea737d608416b8d56e875d`. It fills a diagnostic evidence gap: the earlier HTTP trace could observe a socket close without recording when the runner asked its own Next CLI to stop or observed its exit. It does not reproduce or establish the cause of the historical reset.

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

The existing calibration CI step runs both files; no original CI check, artifact, permission, request policy, retry, timeout or keep-alive setting is removed or changed. If this composition is submitted to CI, its results must bind its own HEAD/checkout/tree and run/attempt. Prior CI #112 validates the lifecycle input, and CI #117 validates the merged main input; neither validates a CI execution of this composition. Do not add an automatic retry or weaken source binding to reuse those results.

## SEC-15 capacity request-stage follow-up

The capacity-recovery runner now wraps its Node-side capacity-fill and explicit overflow POST calls in an in-process `AsyncLocalStorage` diagnostic context. The allowlisted `scenario` value is written on the existing `request` event beside its `requestId`: `capacity-fill`, `capacity-overflow`, or `unspecified`. It adds no header, query parameter, body field, retry, timeout, agent option, or server behavior. The HTTP request and response assertions are unchanged. Browser-owned transport is still outside this observer; the label applies only if that request traverses the instrumented Node `http.request` path.

Response status remains a `response` event attached to the same request ID. A completed response (including a normal HTTP 503 rejection) is distinct from `request-error` with `failureStage: before-headers` and from `response-aborted` / `response-error` with `failureStage: response-body`. Existing server `exit` and `close` events use the same monotonic clock so their observed order can be compared with a request failure; order alone does not establish causation. The synthetic loopback regression covers tagged successful fill, tagged complete 503 overflow, pre-header ECONNRESET and post-header body interruption. These fixtures calibrate event classification only.

Local `node --test diagnostics/transport.test.mjs diagnostics/server-lifecycle.test.mjs` passed 20/20 on Node v24.22.1; syntax checks passed for the three changed JavaScript modules. The full browser recovery runner and actual historical failure were not run or reproduced in this environment. Historical ECONNRESET cause remains **UNDETERMINED**. This follow-up does not change retained earlier PR evidence, product data, operational settings, or the publication HOLD.


## Startup regression fixture correction (2026-11-01)

On the earlier follow-up HEAD `b170159f5b81785e8fadc10917540bf5650fa01d`, PR CI run 41257561259 passed transport calibration, ESLint, ontology/DTO tests and TypeScript, but its Web checks job failed in the standalone startup regression. The fixture copied the recovery runner into a temporary checkout without copying its newly imported `diagnostics/http-transport.mjs`; the recorded symptom was missing `results.json` files. Commit `8b482c90e0ae79bd66545c2383dc94c39dc608ed` updates that fixture to copy the diagnostic module. The exact startup suite then passed 7/7 locally. No workflow run for this correction was visible when recorded; the earlier CI failure is retained as failed evidence and is not relabeled.


The lifecycle regression also covers a request made after the matched CLI has exited: the observer records the separate `server-exit` event first, then records the subsequent `ECONNREFUSED` as a before-headers request error with `ownedServerExitObserved: true`. This records observed timing only; it does not claim the process exit caused the connection error. The combined transport/lifecycle suites now pass 20/20, and the startup regression remains 7/7.
