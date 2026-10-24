# PR37 + PR39 independent integration candidate

## Pinned input and actual history
- PR37: 4a2cedd7da20274fc05c708d96ce343c44eadd0e (first parent).
- PR39: f4166606382419685684583df949f5adce62c40f (second parent).
- Merge base: 220a26072391df86872556224ad6bcaccd12f9da (PR10).
- PR39 relative to PR37: diverged, ahead 2, behind 19.
- PR38: edeae13e9c9ffeae2df535579898ac8e4e65421f; separate sibling from PR35. NOT included.

## Resolution of every PR39 changed path
All seven search navigation product files from PR39 are already represented by
PR37. exams/page.tsx differs only by line endings. Results page, capacity notice
and history are byte-identical. Exam, quiz and result components retain PR37:
their search URLs match PR39 while keeping creation-token replay, explicit
retry, unavailable-attempt recovery guidance and confirmation/review behavior.
No result ownership check or server protocol is replaced by the older PR39 code.

PR37's search-quiz-recovery verifier contains all four PR39 browser groups plus
two integrated exam/flashcard groups and the owned Development CLI readiness
and complete tracked-web source identity. Its first four assertion bodies match
PR39 exactly. PR37's capacity browser URL predicates retain path, decoded search
and fixed history fragment checks; PR39's full-URL string expectations are not
replayed. Existing HTTP, body/response lifecycle, capacity, creation recovery,
locale, search, assessment, accessibility and flashcard suites remain intact.

PR37's search-capacity-navigation tests contain every PR39 case plus two exam
cases. Its search-quiz-recovery tests retain the same search/conflict/result
cases and the newer recoverable-creation expectation: an explicit retry reuses
the token and original attempt instead of allocating an orphan. The shared
capacity-feedback test is byte-identical. No assertion is removed.

package.json is byte-identical: Next 16.4.2, React/ReactDOM 19.3.0.
package-lock.json takes PR39 bytes; relative to PR37 only four existing optional
SWC entries gain libc glibc/musl constraints. Versions, integrity and resolved
URLs do not change. next.config.ts takes PR39 bytes and enables
experimental.agentUpgrade = "security". PR39's ESLint-only glob for absent
personal verify-assessment-resume-r*.mjs files is omitted; no tracked file is
affected and PR37's lint rules remain unchanged.

## CI and evidence contract
.github/workflows/pr-ci.yml and pr10-evidence-archive.yml are byte-identical to
PR37. All four job instances, commands, assertions, budgets, conditions,
read-only permissions, always-upload steps and retention periods are preserved.
The source tree changes only this document, web/next.config.ts and
web/package-lock.json relative to PR37. All other 188 PR37 files are unchanged.
Run fresh ESLint, TypeScript, Vitest, Python and Node regression tests,
Production Webpack build, Production/Development HTTP and browser suites,
including body evidence verification. Parent CI success is historical only.
Record submitted HEAD, actual CI checkout, tree, run/attempt, source hashes,
artifact digests and browser/runtime versions independently for this candidate.
A local snapshot commit is a distinct identity even when its tree matches.

PR38's route guard, asynchronous failure preservation and cleanup changes are
excluded. This candidate therefore does not claim those extra failure-report
guarantees. A future PR38 combination must review the shared workflow and search
runner files and run fresh fault-injection tests.

## Approval and runtime boundaries
Draft / SYNTHETIC / UNKNOWN / PROPOSED / HOLD.
P5 Supabase learning-evidence INSERT permission remains HOLD. No remote DB,
cloud resource, production deployment, source PR edit, merge, main rewrite,
content publication or audio feature is authorized by this candidate.
Tests exercise synthetic owned loopback state; passing CI is not rights,
expert-review, publication or deployment approval.

The earlier SEARCH_RECOVERY_INTEGRATION.md describes its historical PR8/PR10
baseline. Its unrecoverable-creation note predates PR13 token replay; the current
implementation and creation-recovery regression suites are authoritative.
