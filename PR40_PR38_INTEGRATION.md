# PR40 + PR38: independent failure-evidence integration

## Pinned history
First parent PR40: 11dd03b4252f38ed27679186c1e085c0ccefc015.
Second parent PR38: edeae13e9c9ffeae2df535579898ac8e4e65421f.
Common ancestor PR35: 9204fe1880d5a36046829c372a5c5cb6691b15e6.
PR38 relative to PR40: diverged, ahead2, behind5.

PR40 is the search-recovery/security/body-evidence baseline, including PR37 and
PR39. Its historical PR37_PR39_INTEGRATION.md remains unchanged and describes
PR40's original exclusion of PR38. This new candidate reviews and adds PR38
separately; parent CI98 and CI95 are historical, not results for this tree.

## Resolution and scope
Apply exactly PR38's seven changed paths, byte-identical to PR38: pr-ci.yml,
SEARCH_RECOVERY_INTEGRATION.md, search-recovery-route-guard.mjs,
verify-search-quiz-failure-browser.mjs, verify-search-quiz-failure-report.mjs,
verify-search-quiz-recovery.mjs and verify-search-quiz-startup.mjs.
Add only this integration note. PR40's other187 files stay byte-identical,
including all product code, Next16.4.2 package/lockfile, agentUpgrade security,
server-owned result/creation token behavior, HTTP probes and body gates.
There are195 tracked files,152 in web; the dynamic three-report body gate is456.

Removing PR38's one additional Node test operand and its three browser steps
returns the entire PR40 workflow exactly. Preserve all previous steps, commands,
conditions, read-only permissions, budgets, always-upload and retention. The
new fault artifact uses a separate path and7-day retention. The normal six
search groups retain their assertions, with route callbacks wrapped by the
guard. The180-second controller observes the real runner's CLI PID/port and
source identity, injects one route.fetch exception after the real capacity
group, expects child exit1/passed=false, two browsers closed, CLI stopped, FAIL
JSON/server.log retained, and normal reports unchanged. That intentional child
failure is not product failure and must not be reclassified as a normal PASS.

## New-source validation requirement
Run ESLint, TypeScript, Vitest, Python, Node regression (expected92), Production
Webpack, three body probes and the dynamic gate, Production/Development HTTP,
normal search recovery and actual fault injection. New remote CI must run all
inherited browser, creation retry, result/assessment, no-JS locale, search and
both flashcard jobs. Record submitted HEAD, actual checkout, tree, run/attempt,
source hashes and artifact digest/CRC separately from both parents. Record any
initial failure and retries without overwriting the original failure evidence.
A separate local snapshot commit may share the tree but is not the CI checkout.

## Boundaries
Draft / SYNTHETIC / UNKNOWN / PROPOSED / HOLD. P5 Supabase learning-evidence
INSERT remains HOLD. Original PRs are not edited or merged; no main rewrite,
remote DB operation, deployment, publication or audio feature is included.
The route guard does not solve connection-reset causes or guarantee persistence
under SIGKILL, disk failure or unwrapped event exceptions. JSON-write failure
must remain nonzero and visible. Linux validation is distinct from Windows.
