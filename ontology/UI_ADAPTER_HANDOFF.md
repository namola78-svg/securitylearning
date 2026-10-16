# UI Adapter Handoff — Canonical Contract v1 Candidate

## State of work

- Contract v1 is a **candidate**, not approved for operations.
- Slot 03 files/code remain read-only and unmodified.
- The seven Slot 02 programme IDs are catalogue candidates from `SEVEN_CREDENTIAL_ONTOLOGY.md`; their inclusion does not upgrade source verification. The synthetic fixture is explicitly non-operational.
- No database, API, auth, migration, deployment, push or merge was used.
- Existing SQL enforcement-gap analysis and hardening proposal remain separate and unchanged.

## Suggested Slot 03 adapter sequence

1. Approve/lock the DTO version, stable IDs, credential/program kinds, endpoint relation whitelist and error behavior.
2. Create an explicit mapping table from seven UI route slugs to candidate IDs and reviewed version IDs. Keep unresolved rows disabled/HOLD; do not derive IDs from labels.
3. Keep UI behind a server-only repository interface returning validated v1 DTOs. Use Server Components for data reads and pass only serializable, authorized values to client widgets.
4. Add trusted identity/learner ownership before exposing progress, evidence or projections. Do not migrate Slot 03 localStorage as evidence.
5. Apply response policy in the server adapter and test tampered client fields against server-reloaded state.
6. Use `DEMO_SYNTHETIC` only for the fixture adapter, with visible DEMO/SYNTHETIC marking. Fail closed on operational lookup errors.
7. Keep `Question` answer keys server-side; return grading feedback only after submission.
8. Recompute projections after evidence invalidation and scope each progress/projection key to learner, programme and version.
9. Only after explicit authorization, validate SQL enforcement on a disposable PostgreSQL instance. Do not use these local tests as evidence of DB controls.

## Local validation run

Command: `python -m unittest discover -s tests -v`

Result after contract hardening: **39 tests passed, exit 0** (20 contract tests plus all 19 existing ontology validation tests). Tests cover all 13 DTO definitions, seven candidate IDs and type classification, cross-record credential/concept/standard references, separate half-open standard periods, concept/item namespace distinction and mapping refs, question/explanation linkage, invalid relation type/direction/orientation, unreviewed relations, rights HOLD response filtering, synthetic-to-operations isolation, client approval tampering, append-only Evidence versus projections, dirty or generation-stale projection blocking, `competenceClaim=false`, per-version progress isolation, unknown schema versions and missing required fields.

JSON syntax commands: `python -m json.tool ontology/integration-contract-v1.schema.json` and `python -m json.tool ontology/fixtures/integration-contract-v1.json`; both exit 0. The Python validator implements the schema keywords used by this file without third-party packages; Python `jsonschema` and `pytest` were not installed. These tests do **not** establish PostgreSQL behavior or independently validate the schema against an external JSON Schema meta-validator.

## Preservation record

At task start: HEAD `57e4c5d11dc6e35e33f2f8d83fd6c56af73d3610`; branch `architecture/seven-credentials-ontology`. Four existing files were `AM` (staged-added and then working-tree-modified); their index content and working-tree content are both preserved. No existing staged path was staged again or unstaged.

The Slot 03 preservation report at `D:\SecurityLearning\worktrees\03-learning-ui\MVP_PRESERVATION_REPORT.md` listed 34 SHA-256/size pairs. All 34 paths existed and every digest and size matched before this task's edits. Slot 03 was not written.

Final read-only recheck note: after an earlier recheck matched all 34 entries, the last recheck found two Slot 03 files no longer matching that report: `web/package.json` reports SHA-256 `2C277F1691B47077FD81ED40A6595A6AD20ADFE999346742049373AFB0EDAF92` / 1096 bytes, actual `E789229D8B801162E45248B0C6C6D4FBF93C8DAEDB4F5B312F8C12F582C1053D` / 1145 bytes; `web/package-lock.json` reports `4CCBF4451881BDA9CA2E5751370FAAE7FD6C30805149303E286DBA51FBE74BF8` / 265148 bytes, actual `BACCCB607897A54151E371A83A3DA2C9F80D4A779401875D2030FDD8A9F8884A` / 268227 bytes. The other 32 entries still match. The `web/` tree is untracked in Slot 03, so Git provides no per-file diff. This task did not write Slot 03; the cause and timing of this observed drift are unknown. Preserve the actual files and reconcile against their owner before relying on the older manifest.

SHA-256 at task start for the pre-existing Slot 02 staged-added/working-tree files (index hash first, then working-tree SHA-256 from the baseline manifest):

| Path | Index SHA-256 | Working-tree SHA-256 |
|---|---|---|
| `ontology/official-source-registry.md` | `CA0206BA903DC7F6C822FF9EC003A4AC5159437B5D1E04BF2C7BC3BE9198519B` | `D6B766ECF0C66CC50CC28A77B56D4BEF6807A5A29CC7CE415A4A6D01A74FC3E3` |
| `ontology/validation-review.md` | `F13683ED89913CDA645DD29D7CCC87A1D2AEF2DB6993B9473FD92FC285CB00CA` | `3E9166CF1CBAC732DA2FC3636EF1572DE843EC1101ED608F58FDF9E8ABEDB6B8` |
| `scripts/ontology_validation.py` | `835B6576D46CAEE0DD1E65E6151D1EB5FC1944F1251341A1463FE53897CDC706` | `5829B8762EA5B3602474D20C2D6921AAB8563FF10B161B19DC21BF030A0B6B0C` |
| `tests/test_ontology_validation.py` | `6AA225E7072CA8EF5149AC261CA4EB8C6FBF018048111248B2D1A08DFB0FA9B9` | `F0ED12D5C10C709C983031C8AE86D4F6BED05DD6F7732C66B926A0511968AF5A` |

All other pre-existing non-`.git` file SHA-256 and byte sizes were captured before edits:

```text
93AD4A3F0554EA396A6DF314349F35E32E0022EA312C34B6C545027E624F516D 90 .gitignore
EDBF6544FB6A5D7B41F98A9E1612E6C14B65555E4893DA6670C5E15E93DF579F 1459 AGENTS.md
A95BE98F5A64A927CCC346E5784D92B06F5433C33F30A803425B9AECFB0DDE51 4481 CANONICAL_DATA_MODEL.md
69F3FC598CAE829CCA4AB12882FF8035A708C7D1C4C19A4EBBC82163DB083937 2568 CONCEPT_MAPPING_SPEC.md
22728E892B57D4C72E25D10A49B5C878057FB3DBB45008F057BAC3C58B772134 1921 CONTENT_RIGHTS_GATE.md
B3698EA3DF068A30E35BEE6B3D6B81A26999ED669898FF598D46611FABBFE55C 3261 docs/prompts/01-jlabs-audit.md
19F2B166F227A07401BE0FFE7015C20D25F6ABC72ED0320264F9D4AA50A84C5D 3674 docs/prompts/02-ontology.md
A838C5783762270BCBD9CA922DF383776835DED76D58306F9FAFD8E9FB17F2A7 4579 docs/prompts/03-learning-ui.md
347BF0B11844521790BAE2966E86B8194FC84BE44E86F1ADDAC46BED878AD659 3798 ontology/EVIDENCE_RECOMPUTATION_CONTRACT.md
3092A56D4CE658DC10B5EF702DA6F4AF573C9FDE7D478144DF1559937A7B1637 1989 ontology/fixtures/synthetic-concepts.json
0686690498DC33ED28481F1AD42B2DA6A34F9CDEBF7386182AA6FB384A4873AB 27645 ontology/POSTGRES_HARDENING_PROPOSAL.sql
A6B8A05F88606E5B6A90C719926CEF438AF04BA833028FBBC79B6CD73EDF1DAE 4037 ontology/PUBLISHABILITY_STATE_MACHINE.md
FD3D2511C056C0242E0DBDD18455A43EC5EDB423A5E2C445728A756CE73A33D3 6219 ontology/SQL_ENFORCEMENT_GAP_MATRIX.md
630B68F1C3506929C18E17A64273906D76F85CB8CD0E9A58413E2FCBECB0CB2F 10985 POSTGRES_SCHEMA_DRAFT.sql
9599650114CEC3306C60BF878A87EF39E4DF9E991059760D67BAE0FFDAFA7174 933 README.md
26455A7D3A5CE3EDFD7D3D0519CE7650B5D88D514EAC5ABDEA16692AD6887630 2897 RELATION_TYPE_CONTRACT.md
08D9C0F10410E4FA799549785BEBE43812FB35D84729A70AD143783B7915E624 7745 SEVEN_CREDENTIAL_ONTOLOGY.md
FE040DDDA1EE4EF1E1368F79D4A486A04C46E45D3A6FB2D24EAAEEAE638B56B5 3364 SHACL_VALIDATION_PLAN.md
EDA2DB1BCD49F2E174255AD285C25E0D5B1C99D3D2D357E7F2B0707BB4F6B62B 1843 SKOS_PROJECTION_SPEC.md
E08E78BAC2BD3BFB870CDEAABEB77B804CA4DDC633D485BE7D14C279C0CBED81 2147 UI_INTEGRATION_CONTRACT.md
```

The existing SQL enforcement-gap matrix and hardening proposal hashes were unchanged at handoff. New files in this task are untracked and no commit was made.
