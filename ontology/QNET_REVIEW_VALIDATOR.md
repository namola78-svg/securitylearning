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
python scripts/qnet_c11_validation.py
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

`python scripts/qnet_revision_validation.py` checks the separate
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
- In the initial revision, ten mappings attached to changed definitions retain
  RECOMPARISON_REQUIRED_AFTER_DRAFT_CHANGE. Scope comparison completion and mapping
  creation remain false in that historical version. Prior OVERLAPPING_SCOPE/UNRESOLVED recommendations are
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

## Recorded reinspection rounds

The revision CLI now defaults to `--mode current`, for the source snapshot
`b13e8239ea933684a4283c6b9e6605b37b139fb7`. It requires both the limited comparison
and subsequent official-viewer round, plus the current summary. Use `--mode initial`
only for an initial revision JSON without those extensions. Neither mode silently
accepts the other format. `validate_revision` remains the strict initial-format
API; `validate_recomparison` validates the current format.

- The complete limited round has a fixed, type-sensitive digest. Its failed
  access attempts, technical rechecks, original recommendations, body-read false
  flags and validation snapshot cannot be rewritten by the later successful read.
- Exactly ten current records resolve to the same changed mappings and inspected
  definition snapshots. Locator, edition, period, historical PDF hash, target,
  technical-basis role and both round pointers are checked. A definition edit
  cannot inherit the old inspection completion without a new reviewed contract.
- Current recommendations remain four partial overlaps and six unresolved items.
  M10/M20 retain their old recommendation in the earlier round and its change
  history. Actual mappings still have PROPOSED / UNRESOLVED, no canonical IDs or
  expert approval, and no newly created mappings.
- Two viewer identities cover exactly nine recorded pages: old 1/3/5/12/20 and
  revised 1/5/11/19. Each record's viewer page must belong to its source and exact
  baseline locator. The two bounded wording comparisons cannot become a claim
  about all 47 pages or identical concept scope.
- A viewer-body comparison is distinct from file capture. Both PDF download
  attempts remain failed, no new bytes or SHA-256 exist, byte equality stays
  NOT_CHECKED, and historical file hashes cannot be bound to this live read.
- All new metadata and record objects are checked before the known extensions
  are projected onto a copy for reuse of the initial validator. Current mapping
  annotations must match the corresponding live record and keep AI authorship,
  no personal attestation, no canonical approval and zero write/approval counters.
  Unknown fields cannot be hidden by projection.
- Recorded scope gaps, inference limits and separate sibling context stay
  explicit. Current commentary can be edited coherently; source definitions,
  historical observations and structural boundaries cannot drift silently.

The contract records reviewed metadata and historical fingerprints; the CLI never
regenerates it from its input. These checks verify the supplied records' internal
integrity. They do not independently reopen the viewer, authenticate the named
reviewer, endorse semantic judgments or establish copyright permission. All source
rights and derived editorial rights stay UNKNOWN/HOLD. No network or data writes
are added to the checker.

## C11 evidence and selected paper inspection

`qnet_c11_validation.py` checks `REVIEW_ONLY_C11_EVIDENCE_SUPPLEMENT` at source
snapshot `f5f3bbeae6ddb36facbe59ff233e4c4a1bbf6b1d`. It takes an optional input path,
`--bundle` for the original JSON and `--revision` for the revised JSON. Paths inside
the input are metadata and are never followed. Exit codes remain 0/1/2.

- Actual original and revised JSON bytes must match their pinned Git blobs; the
  revised bundle must also pass the existing complete reinspection validator.
  C11, BR02, R04 and M11/M21 snapshots are compared to those validated baselines,
  including definitions, raw locators, source editions, periods and historical hashes.
- The initial supplement was compared to its actual historical version at
  `8a55730295f5958eeb6bee51dd6a7c7cd79ce7ff`; its complete type-sensitive fingerprint
  preserves all four C11-REF sources, four claims, four rights records, original
  abstract-only inspection, vendor terminology and conflict decisions. A later
  paper read cannot rewrite that historical evidence. Changing the initial
  supplement requires explicit contract review rather than automatic regeneration.
- The four supplement-local references do not enter B01–B18, the existing 20-row
  rights worksheet, or canonical DTOs. Technical references, conflicting claims,
  paper follow-up and file-rights subjects must resolve within the correct namespace.
  Product examples do not establish official exam depth or automatic label equivalence.
- The author-linked paper acquisition record remains distinct from the unsuccessful
  publisher retrieval. Recorded identity is 1,288,349 bytes / 17 PDF pages and the
  pinned captured-file SHA-256. This is not a publisher checksum, signature or proof
  of byte equality with another copy. The checker does not fetch or hash the PDF.
- Physical pages 1–17 correspond to printed pages 262–278. Selected text pinpoints
  and visual-check pages remain fixed. NF01–NF03 retain their identities, location
  and observation kind; Theorem 2 remains a statement observed, without independent
  proof, executed algorithms, whole-paper verification or official exam assertion.
  Finding summaries can be edited and reordered while their bindings stay fixed.
- The original abstract rights, new file-use review and derived editorial rights
  remain separate UNKNOWN/HOLD records. Copyright-notice observation is not an
  applicable permission grant. All allowed-action fields stay null; approvals,
  adoption, canonical writes, official mappings and promotions remain zero/false.
  PDF/image additions to Git remain false. AI authorship is not personal attestation.

Unknown fields and malformed nested data fail before historical objects are used.
Metadata arrays are compared with type-sensitive fingerprints as well as their
closed object shapes; booleans cannot replace integer counts or page numbers.
Recorded validation claims do not replace these checks. Shared schema, byte-ID,
identifier/reference and prior-bundle validators are reused. No network access,
source-file publication, runtime import, semantic approval or data write is added.

## Additional snapshot preservation gates

The follow-up checkers preserve the current PR #5 implementations, including
`qnet_c11_validation.py`, from commit
`2d785d6cd198711025f6aa92f5f3b00800430d19`.

`python scripts/qnet_recorded_snapshot_validation.py` independently verifies the
original revision-2 bytes retained at
`ontology/fixtures/qnet-revision2-baseline.json`, Git blob
`931d44d2679d738a52ab5201fcbef599a0246068`. Every current extension is checked with
closed schemas before projection. The projected original content must match the
frozen snapshot as well as pass the original revision validator. This prevents
annotation handling from hiding changes to definitions, rights or evidence.
The historical snapshot check is deliberately stricter than the existing draft
editing contract. The separate existing revision validator retains that contract.

The shared schema engine now enforces `maxItems`. Extra supported-shape rounds,
records or wording comparisons cannot be ignored after the first supported
entries. Exact record identities, same-row pointers, definition/source/period/hash
snapshots, reference roles and source/page pairs are also checked. Fresh body-read
completion remains limited to ten rows; approval and rights boundaries stay
independent. The 27 snapshot tests include exact bytes/nonmutation, extra rounds,
forged approvals, wrong references, PDF/hash claims and projection bypasses.

`python scripts/qnet_c11_recorded_evidence_validation.py` adds 26 independent
regressions for the same recorded C11 supplement, using the shared Git-blob helper,
original core validator and frozen revision gate. The initial C11 history was
separately fetched at `8a55730295f5958eeb6bee51dd6a7c7cd79ce7ff`, blob
`cbe6e7cf883a1629969562048af0bde9953a95bb`; its typed JSON fingerprint is fixed in
the checker and never regenerated from the candidate. The current source JSON is
the unchanged PR #3 `f5f3bbeae6ddb36facbe59ff233e4c4a1bbf6b1d` snapshot.

This additional gate seals all initial reference/right/claim/conflict history,
binds C11/BR02/R04/M11/M21 snapshots to actual validated baseline files, and checks
new partial-reading records before use. Recorded author-linked PDF identity is
not a publisher signature or independently recomputed PDF checksum in this task.
Selected definitions and a theorem statement cannot become whole-paper review,
independent proof, official exam-scope evidence or rights authorization. Printed
and physical pages, observed/rendered scope, finding roles, AI authorship and
separate file-use rights remain bounded. A boolean cannot replace integer page 1.

The gates verify supplied records and preservation, not the truth of the observed
download or reading, theoretical correctness, human identity or permission. They
do not retrieve the retained PDF, download sources, add PDF/images to Git, or write
runtime/canonical data. Deliberate historical corrections require separate
contract review. All UNKNOWN/HOLD and zero approval/promotion boundaries remain.

## Pinned C12 current-context transition — 2026-10-21

`python scripts/qnet_c12_current_context_validation.py /path/to/source-root`
checks recorded POSIX supplementation, C12 draft-2 and M12/M22's later Q-net
body comparison. CI reads five JSON files from PR #3 commit
`c56250b7d45c949d9a0194cbc68cb834a7f13c5f`, running only this PR's checker code.
The existing C11 context step uses the same checkout; its four input blobs are
unchanged from the previous pin. No source branch is followed dynamically.

The new gate reuses the historical C12 supplement validator and the existing C11
current-context guards. The original core, worksheet, C11 and all historical
validators/fixtures remain intact. The current C12 supplement must have blob
`b8c25f379a0b6613ab6421d3752db201ac7b206c`; current revised drafts must have blob
`39991e71476f53247f6335194806c80c72c50789`. Both are actual JSON byte checks,
not hashes claimed inside those JSONs.

`ontology/qnet-c12-current-context-v1.json` pins typed fingerprints of the
supplement and changed C12 records/history, including prose and unknown fields.
These versioned record pins are not regenerated from the input at validation
time. Intentional record corrections require a separately reviewed pin update.
The selected source fixture is reconstructed with preserved revision-2 data for
offline regressions; its full JSON values were compared to the actual pinned
source inputs. The fixture is a record sample, not source standards or Q-net text.

Beyond record integrity, the checker binds the following actual relationships:

- The supplement's earlier Bash/B18 record remains unchanged and passes its
  original validator. POSIX's three local references/rights stay separate from
  B01–B18 and the 20 baseline rights rows. GNU B10's failed-body/version history
  is retained; selected POSIX sections cannot verify GNU or the whole standard.
- The C12 draft-2 definition matches the separate earlier proposal. Its evidence
  pointer, three local reference identity snapshots, URL/byte/hash/edition/section
  data match the supplement. Those recorded response hashes are not recomputed
  standards-body bytes in this task and are not publisher signatures.
- The definition revision round preserves C12 draft-1, the two old mapping rows
  and B10 history. Old draft-1 OVERLAPPING_SCOPE recommendations are not carried
  forward as the new definition's approval. The newer M12/M22 rows retain raw
  leaf labels, source identities, locators, periods and historical PDF hashes.
- The current two records reference the same C12 draft-2 and supplement, with
  same-row annotation pointers. Body-comparison completion is true while current
  recommendations remain UNRESOLVED and actual mapping creation/approval false.
- Viewer targets are old page 8/new page 7. Identity-page rereads do not inflate
  target counts. The checker independently derives 12 distinct mapping IDs,
  11 source/page pairs, four partial-scope and eight unresolved recommendations
  across both recorded body rounds; latest counts are two mappings/two pages.
- AI identity/attribution, empty expert/canonical IDs, zero approval/promotion
  counters, unknown rights and HOLD remain independent of body-reading status.
  New PDF capture/hash binding, cross-edition semantic equality, reuse permission
  and whole-standard verification claims are rejected, including prose changes.

This remains a pinned C12 record/context check. Output explicitly retains
`wholeRevisionValidated=false` and `sourcesReacquired=false`. The earlier 273 tests
are unchanged; 18 C12 regressions are added. Their combined count is not a count
of fresh source observations. The separate CI step checks actual pinned inputs.
No standards/Q-net body is reopened, no original source JSON is changed, and no
runtime, publication, approval or rights grant is created.

```sh
python scripts/qnet_review_validation.py
python scripts/qnet_supplement_validation.py
python scripts/qnet_worksheet_validation.py
python scripts/qnet_revision_validation.py
python scripts/qnet_c11_validation.py
python scripts/qnet_recorded_snapshot_validation.py
python scripts/qnet_c11_recorded_evidence_validation.py
python -m unittest discover -s tests -v
```
