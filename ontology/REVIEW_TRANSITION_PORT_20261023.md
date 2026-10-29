# PR30 transition evidence port onto PR31

This independent Draft candidate uses PR31 commit
`014315756832f43234e0d24351c703edc502cb4a` as its only parent. The transition
helpers and `publishability_errors()` are ported from PR30 commit
`f5d954be57636397560839c4c6143b4b85cf3352`. PR31's ID/reference extensions and
all other functions are preserved. This is a selective code port, not a merge
of the two source registries or approval of either ontology draft.

**SEC-10 development-policy clarification (2026-10-28 KST):** The human-review and `EXPERT_APPROVED` evidence contract below governs assertions of those approval/authority states; it is **not** a prerequisite for private content drafting, ontology candidate development, independent cross-checks, RDF/SHACL validation, or automated regressions. Those activities may proceed without an external expert approval, with actual reviewers/tools, source versions, scope, limitations and unresolved findings recorded accurately. Official-source verification, rights/licensing, semantic equivalence and official mappings, Canonical Authority promotion/writes, and operational publication remain separate gates. Unapproved/undetermined facts remain `PROPOSED/UNRESOLVED`, expert approval `NOT_GRANTED`, actor authentication `UNVERIFIED`, rights `UNKNOWN/NOT_ESTABLISHED`, and publication `HOLD`. No `HUMAN_DIRECT_APPROVAL` is inferred or fabricated; the existing `SOURCE_VERIFIED` / `EXPERT_APPROVED` / `PUBLISHABLE` transition checks and synthetic-lane restrictions are unchanged.

## Evidence requirements and authority limits

SOURCE_VERIFIED requires a current OFFICIAL/LICENSED source identity, publisher,
HTTPS URL and SHA-256, a pinpoint locator bound to its ID/digest, and a document
inspection event bound to the exact assertion ID/version/digest and locator.
The inspection needs an evidence ID, scope and non-future date. The existing
SOURCE_DOCUMENT_VERIFIED registry tag does not provide assertion evidence.

EXPERT_APPROVED rechecks source evidence and requires a distinct direct-event
claim: HUMAN_DIRECT_APPROVAL / HUMAN / HUMAN_DIRECT / APPROVE /
SEMANTIC_ASSERTION, approval/evidence/reviewer IDs, rationale and date, exact
assertion/source-evidence binding and matching legacy approval fields. Names,
AI delegation, document verification and a completed review worksheet do not
create that event. Digests bind supplied evidence; this module does not retrieve
source documents, recompute assertion payload digests or verify issuer signatures.

Actual approver authentication is still **UNVERIFIED**. There is no trusted
actor-authentication adapter: even complete REAL_WORLD_CLAIM events return
HUMAN_APPROVAL_AUTHENTICATION_UNVERIFIED. Supplied VERIFIED flags do not grant
authority. Operational EXPERT_APPROVED and PUBLISHABLE transitions remain blocked
until a separately reviewed authority integration exists.

The explicit keyword-only `allow_synthetic_approval=True` permits only a
SYNTHETIC lane / SYNTHETIC_TEST_ONLY event in a local EXPERT_APPROVED simulation.
The PUBLISHABLE path disables that exception and retains every prior source,
rights, automated-mapping, domain/range, reviewer/rationale and lane denial.
Checks do not mutate state or facts; callers must preserve the prior state and
HOLD on any error. This candidate adds no database/server enforcement.

## Preservation and test layout

The official-source registry, 83-row versioned worksheet, historical AI
assessments, current/historical inputs, schema, fixtures, app, SQL and inherited
workflows are unchanged. Source-registry reconciliation is outside this port.

The existing split runner deliberately requires exactly 291 historical and 48
new-record test methods. Do not put the new tests in those discovery roots or
relax those counts. `tests_transition_evidence/` holds the unchanged 32 PR30
regressions plus four new composition regressions. The latter exercise all 83
pending rows and fabricated memory-only complete semantic/rights records,
including an ACCEPT_DEFINITION claim, and reject their promotion to authority.
The assigned-name string and attestation in fixtures are not real statements by
the named person. No fixture review or approval is saved to the actual worksheet.

Python validation totals: 291 + 48 + 16 split + 58 handoff + 36 transition =
**449 test methods**. These are structural and rejection checks, not semantic
approvals. Run from the repository root:

```sh
python -m unittest discover -s tests_transition_evidence -v
python -m unittest discover -s tests_versioned_review -v
python scripts/qnet_versioned_review.py
python -m unittest discover -s tests_input_split -v
python scripts/run_qnet_input_split.py --prior-root /path/to/c56250b-checkout --report-dir /new/path
```

The prior checkout supplies only the pinned Markdown input, blob
`a957097bdd5a34662a5dfd828ac77f2bcf29a5ab`; it supplies no executed code.
The dedicated integration workflow runs all five commands on Python 3.11/3.13
with exact PR-head checkout, fixed action SHAs, read-only permissions, no stored
credentials, bounded jobs and 30-day source-manifest/log artifacts. Inherited
workflows retain their own merge-checkout semantics. Results must be identified
per actual run and checkout; earlier PR30/31 success is not reused for this port.

Expert approval **NOT_GRANTED**; actual actor authentication **UNVERIFIED**;
rights **UNKNOWN / NOT_ESTABLISHED**; publication **HOLD**. No actual expert
review, canonical write, main merge, production deployment or database change.
