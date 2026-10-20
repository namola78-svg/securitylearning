# Q-net review-only validator

PR #3 baseline: `5d647589c5089d4bff01baac141f67fec9ee45a1`.
Input: `QNET_INFO_PROCESS_ENGINEER_CONCEPT_DRAFTS_20261020.json`.
Format: `REVIEW_ONLY_CONCEPT_PROPOSALS`, revision 1. This is a closed,
review-only format, separate from canonical integration DTO V1 and synthetic fixtures.

## Reproduce

From the repository root, with Python 3.11 or later (standard library only):

```sh
python scripts/qnet_review_validation.py
python scripts/qnet_supplement_validation.py
python scripts/qnet_worksheet_validation.py
python scripts/qnet_revision_validation.py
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

## C12 / B18 evidence supplement

The companion checker validates the separate
`QNET_INFO_PROCESS_ENGINEER_C12_EVIDENCE_20261020.json` added in PR #3 at
`018766228564f7b2eb1d989a8c8f08ad8e37f1ff`. The original bundle and its 17
technical references are unchanged; B18 remains a supplement-local reference.

Run `python scripts/qnet_supplement_validation.py` from any directory. It accepts
an optional supplement path and `--bundle <path>` for isolated candidate checks;
it never follows the path claimed inside the supplement. Exit codes are the same
0/1/2 convention as the core checker. CI runs both checkers and all regressions.

- The supplied bundle is read once. Its actual bytes must have the pinned Git
  blob ID (`sha1` over the Git blob header and bytes), and must also pass the core
  validator. `originalBundleUnchanged=true` is checked, not trusted as evidence.
- Baseline repository, commit, path, blob, C12 ID, draft revision and preserved
  definition must agree. M12/M22 must retain their exact edition and raw locator;
  no other mapping can substitute for them. SC01–SC03 are unique and remain bound
  to the recorded DESCRIPTION / ARGUMENTS / COMMAND EXECUTION sections.
- B18's Ubuntu source role, URLs, displayed package version and inspected sections
  are separate from GNU B10 and Q-net. The unverified GNU/POSIX retry history stays
  preserved. No independent file hash is invented for a retrieved web excerpt.
- The finding stays an explanatory value, not a lifecycle state. No definition
  adoption, expert approval, rights permission, official mapping, new Q-net source
  or canonical write is allowed. Source copyright observations do not establish
  a verified rights holder or license assessment. UNKNOWN/HOLD remains in force.

The supplemental validator reuses the core raw-locator schema, closed-object
builders, strict JSON parser and identifier/reference helpers. It does not fetch
Ubuntu/GNU/POSIX bodies or independently repeat the source author's observations.
Editorial explanations remain editable; fixed source identities and boundaries
require a separately reviewed contract change.

## Unfilled human-review worksheet

`python scripts/qnet_worksheet_validation.py <unfilled.json> --mode empty` validates the unfilled worksheet introduced
at PR #3 source snapshot `652decdb5d7f37dbd7fffba15565fd50af20279d`. It accepts an
optional worksheet path, `--bundle <path>` and `--supplement <path>`; paths asserted
inside the worksheet are metadata and are never followed. The core and supplement
must pass their own checks and match the exact recorded Git blob identities.

This mode checks an **unfilled preparation template**, not a completed human
review. It does not authenticate reviewers, accept human decisions, create approval
events or promote lifecycle states. A future workflow for completed reviews needs
its own evidence/authorization contract; filling a decision does not bypass this
template gate by setting a completion counter.

- Exact sets cover 16 concept, 38 mapping, 5 relation and 3 boundary review rows
  (62 meaning items), plus 20 separate rights subjects. Item IDs cannot duplicate,
  disappear, transfer to another valid reference or acquire canonical meaning.
- Definition revisions/text/scopes/aliases, editorial references, all 38 raw
  locators, source periods/hashes, relation directions and boundary options/affected
  references must match the original core records. C12 refers to B18 separately.
- Rights subjects cover two Q-net sources, B01–B17 and supplement-local B18 exactly
  once with their own origin, URL, pinpoint and version metadata. The checker
  compares structured values with type-sensitive JSON fingerprints.
- Six priority groups retain their memberships and partition all 16 C and 38 M
  IDs once. C16/M38 duplication or omission is detected.
- Human identity/time/decision/rationale, evidence arrays, final IDs, scope judgments
  and requested permissions remain unfilled. Rights stay UNKNOWN, rows OPEN,
  completion/approval/write/adoption counts zero, publication HOLD and release/
  merge/production request flags false. Vocabulary options are not lifecycle states.

The pending template gate reuses strict JSON parsing, schemas, locator grammar and identifier
checks. Editorial instructions and priority explanations remain editable; baseline
copies and pending decision boundaries are fixed. Exit codes remain 0/1/2.

## AI-delegated recommendations

The default worksheet CLI now checks the AI-delegated records in PR #3 snapshot
`17d7a52efa6f9be28141d24c6d9fd102466868e2`. The existing pending-template API remains
strict. `--mode empty` rejects records containing delegated annotations; default
delegated mode rejects an unfilled template or missing assignment. No mode silently
drops annotations to manufacture a passing result.

The user-designated name is 이기영. This is a self-declared reviewer assignment;
the recorded author is Codex AI and method is AI_DELEGATED_BY_NAMED_REVIEWER.
Every one of 62 meaning and 20 rights recommendations requires this identity,
recording date, reason and correctly scoped evidence. Those records do not assert
personal human inspection, canonical approval or reuse permission.

The complete annotation schema is validated **before** a copy is projected onto
the unchanged pending-template validator. Only the declared editorial extensions
are removed in that copy. Unknown root/row/annotation fields fail; direct human
fields, final IDs, write counters, core mapping states and permission fields remain
subject to the original strict checks. The input is never modified.

Evidence references distinguish technical B IDs (including supplement-local B18),
the current mapping's source/locator, the current relation, exact preparation refs,
and each rights subject's URL. Recommended match kind must agree with the proposed
recommendation/deferral; relation direction/type must match the core contract.
Boundary option refs must belong to that boundary and cannot be both recommended
and deferred. Recommendation completion counts stay 62/20 while personal human
attestations, canonical approvals, promotions and reuse authorizations stay zero.

The recorded BR01-split-draft-2 preparation and its three row bindings are pinned
by type-sensitive fingerprints, preserving narrowed scope, evidence and unadopted
status. Editing that preparation requires a separate contract review; it is not
regenerated from the candidate being validated. Rationale prose can evolve while
identity, source links and approval boundaries remain intact.

Tests cover forged author/attestation/approval flags across all 82 annotations,
cross-row or missing evidence, removed assignments, option inconsistencies,
preparation changes and attempted projection bypasses. A passing check verifies
internal consistency and preserved boundaries; it does not endorse the semantic
judgments, authenticate the named reviewer or grant rights.

## Separate revision-2 draft

`python scripts/qnet_revision_validation.py` checks the preserved separate
`REVIEW_ONLY_REVISED_CONCEPT_DRAFTS` format added at source snapshot
`9930897b7061f6836cff9ca97c8070bd15f0d265`. It accepts an optional revision JSON
path and explicit `--bundle`, `--worksheet`, `--supplement` paths for isolated
checks. Claimed paths inside data are never followed. The three actual baseline
files must match their recorded Git blob IDs, and existing baseline/delegation
checks must pass before revised records can be accepted.

The original core still has exactly 16 C candidates and unchanged C/M/R IDs and
states. Revision-2 has its own exact set of 17 local candidates: it replaces C09
with C09-A/B only in this separate draft. The original validator is not relaxed
to treat revised IDs as canonical or to overwrite the original C09 definition.

- M01–M38 and R01–R05 remain unique and preserve the exact source, locator,
  periods, hashes and relation direction. Only M09's local comparison target
  becomes C09-B. C09-A cannot acquire an official-source mapping in this draft.
- Revised concept identity/provenance is checked against the original concept,
  worksheet assessment and preparation. Split definitions/scopes must match the
  narrowed BR01-split-draft-2 options. Unchanged carried definitions cannot drift;
  revisions declared for further review can retain editable draft prose.
- Ten mappings attached to changed definitions must retain
  RECOMPARISON_REQUIRED_AFTER_DRAFT_CHANGE. Scope comparison completion and mapping
  creation remain false. Prior OVERLAPPING_SCOPE/UNRESOLVED recommendations are
  compared to the old worksheet and remain explicitly about the baseline definition.
- Both official-source objects and B01–B17 objects are preserved. B18 normalization
  is derived from the validated supplement, including its original technical,
  rights and failed-retrieval records. B10 is not promoted to a verified body.
- R04 remains deferred pending C11 scope revision. Five change records, ten
  unresolved items, three boundary dispositions and copied preparation records
  retain their identities/references and unadopted state. The 20 source-rights rows
  remain identical to the worksheet; derived editorial content has separate
  UNKNOWN/HOLD fields and no permission evidence or reviewer decision.
- New revision assessments still identify Codex AI and the self-declared named
  reviewer separately. Personal/canonical approval flags remain false, expert IDs
  null, current C/M/R states proposed/unresolved, and all write/approval counters
  zero. Unknown fields or tampered copied objects fail closed.

The recorded 27-check validation snapshot is itself checked for consistency;
the checker independently enforces these invariants and does not accept that
snapshot as authority. No source body is downloaded, semantic judgment endorsed,
human approval created, or data written back. Exit codes remain 0/1/2.

## Recorded limited and official-viewer comparison rounds

The original revision-2 bytes are retained at
`ontology/fixtures/qnet-revision2-baseline.json` (Git blob
`931d44d2679d738a52ab5201fcbef599a0246068`). This is now the default input
for `qnet_revision_validation.py`; its strict contract has not been relaxed to
silently discard later annotations.

`python scripts/qnet_recomparison_validation.py` checks the current revision JSON
at its original path. The JSON and accompanying Markdown are copied unchanged
from PR #3 commit `ada734b07d22013e46e1fa976743b4397309b333`. This gate checks
recorded evidence and internal consistency; it does not reopen Q-net, reproduce
the author's viewer observations, verify semantic correctness, authenticate a
human reviewer, or establish PDF byte identity.

- Closed schemas cover both rounds, records, source identities, download results,
  wording comparisons, summaries and current pointers before any projection.
  Exact array bounds use the shared schema engine's `maxItems` check; second
  rounds and extra records cannot be ignored after checking the first one.
- The exact ten targets are M03/M08/M09/M10/M18/M20/M29/M30/M35/M36. Their definition
  snapshots, source locators, periods, historical hashes and technical reference
  roles must agree with the preserved, independently validated revision baseline.
- The older limited round remains a frozen historical record, including failed
  access and zero fresh source-body reads. Its fingerprint is pinned in the
  checker rather than regenerated at validation time. The current round points
  back to that round and preserves the prior unfinished revision assessments.
- Source report 991/1453 identity, period, URL and total pages must match the
  baseline. Inspected pages are exactly old 1/3/5/12/20 and new 1/5/11/19. Every
  record's viewer page must belong to both its source's inspected pages and the
  mapping's original locator. This is nine source/page pairs, not 47 pages.
- Live viewer reading cannot imply a new PDF capture, file hash or byte equality.
  Failed downloads, null new hashes and the absence of a new byte/hash binding are
  required. Old PDF hashes remain historical values only.
- Four partial-scope recommendations and six unresolved recommendations remain
  editorial assessments. M10/M20's change from the older worksheet and the absence
  of further changes in the latest round are checked independently. Current
  completion is true for exactly ten annotations and false for the other 28;
  pointers, dispositions and rationales must agree with the same comparison row.
- Two wording comparisons remain restricted to named sections, pages and specific
  performance ordinals. The separate typo observation cannot create a mapping.
- All AI author/method fields, false personal/canonical approval flags, zero
  counters, actual PROPOSED/UNRESOLVED mappings, unchanged rights and UNKNOWN/HOLD
  remain enforced. The existing core, supplement, delegated worksheet and original
  revision validators are reused. The projected original revision must also match
  the pinned baseline, so stripping validated annotations cannot conceal edits to
  prior definitions, rights or evidence.

The recorded 18/24-check histories are preserved as histories, not treated as proof
that this checker ran those checks or independently read the sources. Both current
and historical source JSONs are tested without mutation. CLI exit codes are 0 for
valid, 1 for contract rejection, and 2 for unreadable/malformed input. No runtime,
DTO V1 schema, DB, publication or deployment changes are included.

Run all five data checks and the regressions:

```sh
python scripts/qnet_review_validation.py
python scripts/qnet_supplement_validation.py
python scripts/qnet_worksheet_validation.py
python scripts/qnet_revision_validation.py
python scripts/qnet_recomparison_validation.py
python -m unittest discover -s tests -v
```
