# Q-net review-only validator

PR #3 baseline: `5d647589c5089d4bff01baac141f67fec9ee45a1`.
Input: `QNET_INFO_PROCESS_ENGINEER_CONCEPT_DRAFTS_20261020.json`.
Format: `REVIEW_ONLY_CONCEPT_PROPOSALS`, revision 1. This is a closed,
review-only format, separate from canonical integration DTO V1 and synthetic fixtures.

## Reproduce

From the repository root, with Python 3.11 or later (standard library only):

```sh
python scripts/qnet_review_validation.py
python -m unittest discover -s tests -v
```

An optional positional JSON path supports isolated candidate checks. Input is read
only; the contract path is always resolved from the validator's repository, never
from the supplied input. Exit codes: **0** invariant checks passed; **1** invariant
violation; **2** unreadable/malformed JSON (including duplicate keys and non-finite
numbers). Errors identify the record/path and rule. No install, network request,
DB connection, DTO conversion, writeback, approval or publication occurs.

## Rules

- C01–C16, M01–M38, R01–R05, B01–B17 and the two source IDs are exact sets with
  unique IDs. Concept IDs remain bound to their original labels; mapping IDs to
  their concept, edition and raw locator; relation IDs to their endpoints, type
  and direction. Reordering records is allowed.
- Mapping concept/source references and definition technical-basis references
  use different namespaces. A technical reference cannot substitute for a Q-net
  document, and reading it never approves a mapping. Existing demo/synthetic
  duplicate-review pointers remain unresolved and confined to the baseline IDs.
- Source identity includes report, captured-file SHA-256, page count and exact
  effective period. Inclusive periods 2026-01-01–2026-12-31 and
  2027-01-01–2029-12-31 correspond to proposed half-open ends 2027-01-01 and
  2030-01-01. Intervals cannot overlap. A future edition may be reviewed without
  claiming it is currently effective. Periods are not copied onto concepts.
- Mapping pages must be positive unique integers within the referenced edition;
  extracted rows must be on the declared pages. Written/practical counts stay
  26/12. Locator fingerprints preserve evidence and raw numbering, including the
  duplicated old ordinal and the missing new ordinal. Fingerprints are SHA-256
  over sorted-key, compact, UTF-8 JSON with `ensure_ascii=False`.
- Official documents alone remain `SOURCE_DOCUMENT_VERIFIED`. Concept definitions,
  mappings and relations remain `PROPOSED`; mapping match kind stays `UNRESOLVED`.
  Technical inspection statuses (including B10's unverified body and B17's partial
  excerpt), URL, inspected pinpoints/date and available publication extent cannot
  silently change or disappear.
- Canonical IDs, official item IDs and all human expert decisions/reviewers stay
  null. `canonicalWrites`, `officialMappingsCreated` and editorial
  `mappingPromotions` remain integer zero. `rightsStatus=UNKNOWN` and
  `publicationDecision=HOLD` are independent of document verification.
- Editorial records cover all 16 concepts and their corresponding mapping IDs.
  The three boundary proposals and six options retain their identities; their
  references and context-source page ranges are checked. Decisions stay
  undecided and alternatives/replacement definitions unadopted. Failed retrieval
  observations remain failures. Bundle/round baseline commits and observation dates
  are pinned. Context locators retain their exact source edition and evidence;
  boundary kind, mapping/relation links, option ID-to-label associations and the
  presence of C10's unadopted replacement record are preserved. AI analysis cannot
  become human approval.
- Required keys/types are checked before semantic validation. Unknown fields at
  every object level are rejected, including injected approval, official mapping,
  operational-lane, rights or DTO fields. Booleans cannot substitute for integers.

## Reuse and maintenance

The synthetic validator's generic `identifier_errors` and `reference_errors` are
shared by both formats without rewriting IDs. The Q-net validator also reuses
`relation_direction_errors`, `has_cycle`, `is_active` and
`find_credential_version_overlaps`. The existing integration validator exposes its
local schema engine through `schema_errors`; the canonical DTO schema is unchanged.

`qnet-review-invariants-v1.json` is a committed identity/provenance contract captured
from the baseline above. It contains no candidate definitions, and is not an import
file or human approval record. The CLI does not regenerate it. Definition, scope,
review-question and mapping comparison prose can evolve while identities and
boundaries remain fixed. Changes to labels, locators, source evidence, reference
inspection or identifier sets intentionally require a separately reviewed contract
change; never update the contract just to make a failing candidate pass.

This checker does not re-download PDFs, verify source bodies, validate legal rights,
judge semantic equivalence, check all Markdown prose/links or grant expert approval.
A green check means internal review-data invariants passed, not publishability.
The baseline review JSON, C/M/R states, DTO V1, synthetic fixtures and operational
boundaries are preserved. No merge or deployment is part of this work.

## Regression evidence

The test suite mutates copies of the actual baseline, including duplicate/renamed/
missing IDs, cross-namespace/dangling references, valid-ID rebindings, date/page/
raw-number errors, promoted states, fabricated approvals, write counters, rights
changes, adopted alternatives, malformed shapes/JSON and CLI exit codes. Positive
cases permit editorial definition changes and record reordering. Tests assert the
validator leaves input objects and files unchanged.
