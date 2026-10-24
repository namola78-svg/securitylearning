# Search recovery on the PR10 UI stack

Baseline: Draft PR10 `3a6fe75542157f4c41c56ebcf0bbac2fec3dd550`, tree `8e51dddb84d38c4e45576b02be74986f7a8fb52f` (includes PR9). Recovery source: Draft PR8 `1109bc403b31d40f973248de233f59b31d032497`. Common ancestor: `7b0e4c373879bb94b2cd2ade4d730781dc4e5f9d`; the two heads diverged.

During validation, PR10 advanced to `2227832ff41fd5a50070761ff53794a10508279e`. Its separate flashcard CI matrix, evidence documentation and browser-version output are incorporated unchanged into this independent branch. Product code is identical between those PR10 heads. The independent follow-up has both the recovery commit and the new PR10 head as parents; original PR refs remain under their existing owners.

The seven product files carry the existing server-validated URL-only search context through quiz success/error links, capacity notices, exams, recent history and owned results. The fixed history fragment remains after the query. Result loading/error/retry and exam restoration keep an explicit search return. Related concepts and new practice retain the same filters. Direct or invalid origins retain their existing behavior.

The PR8 diff also contains upstream confirmation/review and response-lifecycle changes that are already present on PR10. Those hunks are not replayed. PR10 flashcards, programmes, localized study UI, learning state, question focus/review actions, server API, capacity/ownership/DTO policy, package manifest and lockfile remain intact. Only three URL expectations in the existing capacity browser suite change to account for the added query; every original assertion is retained.

## Regression checks

The two focused test files include PR8 recovery cases plus new exam submission/error cases. On the unmodified PR10 product, the original 21 focused cases reproduce seven failures and fourteen passes. The integration should pass all cases.

`scripts/verify-search-quiz-recovery.mjs` owns its loopback Next process and Chromium. Six groups cover:

1. Real per-group exhaustion: 16 stored attempts, actual HTTP 503, unchanged existing attempt and search return.
2. A competing immutable submission: actual HTTP 409 and explicit owned result recovery.
3. Injected response loss after a real commit: one GET recovery, no repeated mutation; failed/pending result GET, reload and retry.
4. Capacity notice to recent history, owned result and original search; keyboard focus and unchanged server result.
5. PR10 confirmation-to-unanswered/marked review, exact manual answer vector, one submission, result reload and browser Back/Forward through the related concept and search.
6. PR10 flashcard flip/next/Back/Forward/reload with URL selection and no assessment or learning-state mutation.

```sh
cd web
npm ci
npm run lint
npm run typecheck
npm test
npm run build -- --webpack
node scripts/verify-search-quiz-recovery.mjs
BROWSER_MODE=development node scripts/verify-search-quiz-recovery.mjs
npm run test:browser:ci
npm run test:flashcards-browser
npm run test:search-browser
node scripts/run-browser-ci.mjs assessment
node scripts/run-browser-ci.mjs assessment-recovery
node scripts/run-browser-ci.mjs assessment-capacity-feedback
node scripts/verify-demo-capacity.mjs
```

Use a compatible installed Playwright Chromium; `CHROME_PATH` can select a local executable. CI runs the six new groups in both modes and retains source-bound JSON/server logs. All prior workflow steps and read-only permissions are preserved. A passing original PR8 or PR10 run is not evidence for this combined tree; validation must identify this independent change's actual source.

## Boundaries

The context supplies navigation only. Result access still requires an owned server lookup. Synthetic content and publication remain UNKNOWN / PROPOSED / HOLD. No database, deployment, merge or main rewrite is part of this change. A creation that commits but loses its response remains unrecoverable without its ID; an explicit retry can allocate another slot until expiry. No creation idempotency protocol is added.
## Standalone runner startup evidence

The standalone search/quiz recovery verifier waits for the owned Next
Development worker's initialized IPC signal through the shared readiness helper.
Production retains its existing Ready-banner contract. The original 90-second
startup budget, navigation/request limits, six recovery groups and output paths
remain unchanged. Before startup, the report records every tracked web source
hash, requested/checkout/tree/run/attempt identity and tracked changes; startup
or browser failure retains that evidence. `checkedOutCommit` remains available.

`node --test scripts/verify-search-quiz-startup.mjs` exercises the real standalone
entry point with a delayed synthetic worker and an explicit stop at the browser
boundary, plus early-banner/CLI-exit failure. These are startup/report tests,
not passing browser recovery groups. Real two-mode recovery remains in PR CI.

## Asynchronous route failure evidence

All three Playwright route callbacks use `search-recovery-route-guard.mjs`.
Callback rejection is consumed and races the owning browser-check task, so an
unhandled callback cannot skip this runner's normal finalization. A sanitized
`SearchRecoveryRouteError` and allowlisted error name/code are recorded without
copying request URLs, cookies, headers or arbitrary exception messages. Late
rejections of interrupted browser work remain observed. The six normal groups,
90-second startup budget and existing request/navigation assertions are intact.

Browser close, owned-CLI stop, server-log write and JSON write are attempted
independently. Cleanup or persistence errors force nonzero exit and passed=false;
a log-write failure still permits JSON persistence. A JSON-write failure is
reported on stderr/stdout and is not claimed as a saved JSON report. This does
not promise persistence after SIGKILL, disk failure, or unrelated unwrapped
event-handler exceptions.

`verify-search-quiz-failure-report.mjs` covers callback rejection/late failure,
sanitization and primary-error preservation. The startup fixture also injects
browser-close and each output-write failure, retaining source identity and
checking that its owned CLI receives termination.

`verify-search-quiz-failure-browser.mjs` runs actual Chromium and the actual
owned Next runner in both modes. A disposable external preload observes the
owned CLI/browsers and makes one route.fetch reject with ECONNRESET after the
first real capacity group. No passing product response is substituted. It
requires child exit 1, a source-bound FAIL JSON/server log, the preceding group
only, closed browsers and stopped CLI. A controller fallback cleanup makes the
test fail rather than counting as runner cleanup success.

The controller sets SEARCH_RECOVERY_FAULT_EVIDENCE=1 only to select the fixed
`test-results/search-quiz-route-failure-browser/<mode>/runner/` output directory;
it does not bypass assertions or inject the fault by itself. Normal output paths
remain unchanged, and their raw digests must be unchanged by the fault audit.
CI retains the fault reports and child logs in a separate always-upload artifact
for seven days. Earlier missing reports are historical gaps, not backfilled.
