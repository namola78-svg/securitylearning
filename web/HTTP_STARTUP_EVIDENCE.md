# HTTP startup probe evidence

`npm run test:http` keeps the existing HTTP assertions and request deadlines.
Only its first GET `/` startup probe adds phase observations. General test
requests are unchanged. Development still waits for PR #18's owned worker IPC;
Production still uses its existing Ready banner gate. No retry or extra warmup
is added. The first probe still consumes its body and must return HTTP 200.

## Evidence

Each mode writes `test-results/http-startup/<mode>/results.json`, including when
the startup `before` hook fails. The `after` hook attempts to persist the report
before stopping its owned server. A persistence error does not skip cleanup or
silently turn into a pass. The startup outcome is separate from the later
59-case HTTP suite's result; PASS means the startup probe passed, not the suite.

The report records requested HEAD, actual checkout/tree, run/attempt, tracked
web changes and SHA-256 of every tracked web file using the existing source
collector. No URL, request/response headers, cookie, response body or arbitrary
error message is included. The probe path is the constant `/`.

| Event | Meaning |
| --- | --- |
| `spawn` | The harness observed its CLI process creation and reserved port |
| `ready-banner-observed` | The harness received a Ready banner; not handler readiness |
| `ready` | Existing readiness gate passed; channel is IPC or banner |
| `probe-send` | About to call fetch; existing 30,000 ms signal starts here |
| `probe-headers` | fetch resolved with a response; records numeric status only |
| `probe-body-complete` | response.text() completed; no content is recorded |
| `probe-abort` | Deadline signal fired, with await-headers or await-body phase |
| `probe-error` | Probe rejected; distinguishes signal abort from other errors |
| `startup-pass` / `startup-fail` | Startup boundary outcome, separate from suite outcome |

Events use an ordinal, monotonic elapsed milliseconds and wall-clock receipt
time. They record harness observations, not internal compiler/handler timing.
In particular, `probe-send` is not proof that a request reached the application.
An abort before headers cannot distinguish connection, handler initialization
or first-render delay without additional server-side observations.

No new claim is made about the historical CI #68 attempt-1 timeout. New source
and CI results must retain their own HEAD and run/attempt identity. A terminated
process that cannot run teardown may leave no report; the always-upload step
warns when files are absent rather than fabricating successful evidence.

## CI and regression checks

The existing Node source/readiness regression command also runs
`scripts/verify-http-startup-probe.mjs`. Real loopback cases distinguish delayed
headers, delayed body, transport failure and manual redirect behavior. A gated
body proves headers are observed before completion. Persistence and content
minimization are checked. Short test-only deadlines are injected into these
fault cases; normal probes have no environment deadline override.

A new `always()` upload retains both mode reports for 30 days under
`http-startup-<head>-<run>-<attempt>`. Existing artifacts, test timeouts,
assertions and retention policies are unchanged. No application runtime,
dependency, DB or deployment configuration is changed.
