# C11 current-context verification — 2026-10-20

Result: **C11_CURRENT_CONTEXT_VALID**, limited to supplied C11 records and their
preserved bindings. Whole-revision semantic validation, PDF reacquisition and
rehashing, independent proof verification and rights approval are not claimed.

## Verified inputs

The live PR metadata was rechecked during this work. PR #3 had advanced from the
requested `f5f3bbeae6ddb36facbe59ff233e4c4a1bbf6b1d` to
`02a408a5bb8824eaa390dd3b85a720c544efbe5c`. Its six later commits changed C12
evidence and the revised draft. The C11 JSON remained byte-identical. PR #7 was
already at `81d9901ad5357b68b4ba9421c54c5aef079edede`, with two C11 validators,
46 C11 regressions and explicit CI steps. Those implementations are reused.

These actual files were fetched at the full PR #3 commit, saved without newline
normalization, and matched against the GitHub-provided Git blob identities:

| Input | Git blob SHA-1 | Bytes |
| --- | --- | ---: |
| C11 evidence JSON | `29fc2b0b867f5bf16f2a835497bb75c82de2d9b0` | 37,425 |
| Original concept drafts JSON | `7dec2d2a4ea4c0e03d505befe46249994815b4e0` | 104,147 |
| Current revised drafts JSON | `1bfdaf08cc2d24c337eb1cb86bcd488919790851` | 420,414 |

These are JSON blob identities. The PDF SHA-256 in the C11 record is compared
with the preserved contract; the PDF itself was not reacquired or rehashed.

## What changed

`scripts/qnet_c11_current_context_validation.py` calls both existing C11
validators against their original independently preserved baseline files. It
then compares the newer source checkout's actual original-bundle bytes and
selected full revised records to that validated history: C11, R04 and M11/M21,
including definitions, AI judgments, approval fields, locators, periods and
historical hashes. BR02 remains bound through the exact original bundle.
Official-source records, the 18 global references, the 20 baseline rights rows,
assignment, governance counters and publication boundaries must also be preserved.
Missing/malformed selected arrays and duplicate IDs fail closed.

The four C11-local references and four independent rights records remain separate
from the global references and rights rows. The existing validators retain initial
history fingerprints, source/claim/rights links, author-linked PDF identity,
17-page metadata, physical/printed locations, selected reading, the NF01/NF02
definition observations and NF03 theorem-statement observation, AI attribution,
zero approvals and UNKNOWN/HOLD. Existing failures cover false whole-paper,
independent-proof, publisher-identity, human-attestation and copyright-permission
promotions. Eleven additional tests cover the current-context integration,
including a whole-paper promotion through an alternate source directory.

C12-only definition and comparison changes are outside this new comparison.
The result explicitly prints `wholeRevisionValidated=false` and
`pdfRehashed=false`. The historical revision hash is not replaced with the latest
revision hash. Pointing an old frozen-baseline validator directly at revision-3
would reject the changed baseline; that remains the intended preservation rule.

CI now reads only the three data files at the fixed PR #3 commit above with a
second pinned checkout, and executes the new C11 context check. It does not run
code from PR #3. Future source changes require an explicit pin update and review;
this check must not be described as following a moving latest branch.

## Actual local verification

Python **3.12.14**, no dependency installation:

| Cohort / execution | Result |
| --- | --- |
| Existing PR #7 baseline before this change | 258/258 PASS |
| Original tests from requested `a13d5ae…` | 212/212 PASS; all nine original test modules byte-identical |
| Previously added C11 tests | 46/46 PASS |
| New current-context tests | 11/11 PASS |
| Existing actual-data CLI checks | 7/7 PASS |
| Actual PR #3 `02a408a…` C11 context | PASS; three blob identities shown above |
| Workflow YAML parse | PASS |

The three final test cohorts total **269** tests. They were executed separately
to distinguish the original 212 from the existing 46 C11 tests and the new 11.
No combined 269-test local run is claimed.

The prior PR #7 CI #19 succeeded at `81d9901…` on Python 3.11/3.13. Those prior
results do not validate this change. Its new remote CI must be assessed at the
new commit independently.

```sh
# From the validator checkout; source checkout contains the three actual inputs.
python scripts/qnet_c11_current_context_validation.py /path/to/pr3-source-checkout
python -m unittest discover -s tests -v
```

The retained PDF identity and observed reading are supplied historical records,
not newly independently witnessed observations. No source PDF/images, source
JSON, identifiers, existing validator/test modules, runtime DTOs, application
code, database or deployment settings were changed. No merge, public deployment,
operational write, canonical mapping, expert approval or permission grant occurs.
Public policy remains **HOLD**.
