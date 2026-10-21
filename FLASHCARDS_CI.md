# PR #10 flashcard CI coverage

The existing `web` job and its 15-minute budget are unchanged. Independent
`flashcards` matrix jobs run `npm run test:flashcards-browser` in production
and development. Each has a 20-minute budget and `fail-fast: false` so either
mode can finish and retain evidence when the other fails.

Production builds with Webpack and runs `next start`. Development runs
`next dev --webpack` without a production build. Both reuse
`scripts/run-browser-ci.mjs` and `scripts/verify-p1-browser.mjs` without
changing existing assertions or timeouts. Each mode must report all 19
existing P1 checkpoints and a real browser version for successful evidence.

Coverage includes locale negotiation/preferences, responsive routes,
ontology navigation/relations, mobile and keyboard navigation, seven-programme
catalogue filters, flashcard flip/boundaries, URL/filter/history consistency,
invalid IDs, learning-state invariance, JavaScript-disabled forms/answers,
and Axe WCAG 2.1 AA checks.

## Evidence

Checkout follows the existing PR merge-commit policy. `ci-context.json`
records the actual checkout commit/tree/parents separately from the requested
PR head, run ID/attempt, Node version and SHA-256 hashes of all tracked files,
including the workflow, lockfile and verifier. `results.json` records runner
phase, checks, browser version and assertion failure. `ci-outcomes.json`
records step outcomes, including dependency/build/browser failures.
Install, build, command, browser and server logs accompany the JSON files.
If an early failure or timeout prevents runner results, `missing-results.txt`
identifies the gap; failed step logs retain the available cause. GitHub job
logs remain authoritative for cancellation or runner loss that prevents cleanup.

Uploads run with `always()`, use a distinct name for mode/head/run/attempt,
and retain evidence for 30 days. Missing artifacts fail the upload step.

## Historical baseline (unchanged)

- CI #60: https://github.com/namola78-svg/securitylearning/actions/runs/39541882308
- Head: `3a6fe75542157f4c41c56ebcf0bbac2fec3dd550`
- Conclusion: success; updated at 2026-10-21 04:10:08 UTC.
- Fourteen artifacts, with no dedicated flashcard-browser artifact.
- Local production/development 19-checkpoint claims are local evidence only.

CI #60 is not rerun, relabeled or retroactively credited with flashcard checks.
New runs provide separate evidence. Existing UI, search, assessment, locale
and HTTP checks still run in `web`. The PR remains Draft; this change grants
no merge or production-deployment approval.
