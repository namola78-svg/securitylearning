# 2026-10-29 GitHub connector scoped recheck (PR #145)

## Immutable input

- Repository: `namola78-svg/securitylearning`
- PR #145 HEAD inspected: `446c4f9810b9f1ea79d77c14c9471d5818d54b79`
- PR #137 source HEAD: `7d5f522302b7dd0f3a9e172cd0cc76d70c11f373`
- PR #143 source HEAD: `abb455f4e9b95110908097c18de51c941eb8d1df`
- PR #144 overlay is present in PR #145; no duplicate overlay was generated.
- Input: 8 package learning-package.json documents, existing seven-package integration index, C02 overlay index, eight-package integration index. All were read through the GitHub connector at the inspected PR HEAD.

## Actually executed in this review

Execution mechanism: synchronous JavaScript assertions against decoded JSON returned by GitHub connector calls (not CPython, not GitHub Actions). Status: **PASS_SCOPED**; assertion failures: **0**. Do not represent this as a shell exit code, Python test run, or CI success.

- Original 7 package entries equal the first 7 integrated entries, in order.
- Historical index reports 26 package objective paths; overlay exposes 4 C02 objective paths and 2 C02 concept paths.
- Counts from actual package arrays: entity counts `[38,38,38,38,30,24,44,53]`; relation counts `[120,106,117,122,119,90,142,95]`. Totals: **303 unique editorial entity IDs / 911 package relations** across eight packages.
- Cross-package entity ID collisions: **0**. In-package dangling source/target relationships: **0**. Duplicate (source,predicate,target) relationship signatures within each package: **0**.
- Each package's identity/programme fields match the integration index. All checked relations have PROPOSED state, null canonicalRelationId and officialMapping=false.
- Every referenced objective in the four C02 objective routes exists; referenced block/question/practice IDs belong to C02.
- Exact Git blob IDs returned by connector: seven-package index `ce2e21eb69739c48d264bd73c58c62c0f9bf335d`; C02 package `ca01e838b809ff83aa7374fde0630e2a0e5e4ef2`. Both equal overlay pins.
- Eight-package integration manifest: rightsStatus=UNKNOWN, publicationDecision=HOLD, publishable=false.
- Verification scope: 11 GitHub JSON files, at the above HEAD; no filesystem checkout.

## Not executed / unresolved

- Full executable `python scripts/check_eight_package_c02.py` and `python scripts/validate_c02_navigation_overlay.py`: **NOT_RUN**.
- Python unit regressions and prior scheduling regressions: **NOT_RUN**.
- Source lesson/answer/practice asset byte SHA-256 and provenance/locator end-to-end verification: **NOT_RUN**.
- Full repository-wide editorial ID collision scan: **NOT_RUN** (eight-package scope checked only).
- Full relation domain/range typing and direction for every predicate: **NOT_RUN**.
- Draft 2020-12 JSON Schema: **NOT_RUN** on the integrated checkout.
- Combined named-graph RDF projection and pySHACL: **NOT_RUN**.
- GitHub Actions runner jobs: **NOT_VERIFIED**; no conclusion about this PR's CI result from this recheck.
- Shell exit codes and local Python/environment versions: **NOT_AVAILABLE**; not invented.
- PR #143 historical standalone PASS is retained as historical evidence only, not an integrated PASS.

## Gate

**PASS_SCOPED_SOURCE_INSPECTION / INTEGRATED_EXECUTION_HOLD / PUBLICATION_HOLD**.

This note records actual read-only work and is not an approval, authority write, deployment, publication, or merge. Original source files, #137, #143, #144, and main must remain unchanged. Human expert approval is not a required development dependency; official-source, rights, semantic, Canonical Authority and publication gates remain separate.
