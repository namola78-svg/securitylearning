# Seven credential and program ontology

Status: design draft, initial source snapshot checked 2026-10-14 (Asia/Seoul). Information Processing Engineer document-verification follow-up: 2026-10-20; other programme rows retain the initial snapshot scope. Publication default: HOLD.

## Scope and authority

The graph has one shared, stable concept vocabulary and seven independent programme records. Exam subjects, item identifiers, versions, pass criteria, and evidence are never merged across programmes. A concept mapping expresses a reviewed relationship, not equal difficulty, equivalent competence, or official equivalence. `credential` describes an award or qualification; `program` describes a course/assessment track without asserting a nationally recognized credential.

| ID | Display name | Type / authority as currently established | Version and period status |
|---|---|---|---|
| `cred:isms_p_auditor` | ISMS-P 인증심사원 | KISA-administered qualification examination and auditor qualification | KISA lists 2026 examination stages from 2026-04 through practical training/evaluation in October. Capture each notice and exam-year blueprint separately; do not infer from ISMS-P certification criteria. |
| `cred:cppg` | CPPG 개인정보관리사 | Registered, non-accredited private qualification; issuing body 한국CPO포럼 | Current exam notice and day-effective law version must be snapshotted per sitting. |
| `cred:info_sec_engineer` | 정보보안기사 | National technical qualification; KCA administration is reported, but current primary authority/criterion record was not verified in this source pass | Current original criterion, responsible authority evidence and validity interval not verified in this draft. |
| `cred:info_sec_industrial_engineer` | 정보보안산업기사 | National technical qualification; reported KCA administration; independent level and criterion | Current original criterion, responsible authority evidence and validity interval not verified in this draft. |
| `prog:sw_weakness_diagnostician` | SW보안약점진단원 | KISA education, eligibility and completion-test program; retain as `program` until current official qualification/award rules are captured | KISA page describes basic (40h) training and passing a completion test; version/period should be taken from each intake notice. |
| `cred:info_process_engineer` | 정보처리기사 | National technical qualification; 한국산업인력공단 / Q-net | Official reports `jmCd=1320,mcrtrNo=991` (2026-01-01–2026-12-31) and `mcrtrNo=1453` (2027-01-01–2029-12-31) acquired and inspected on 2026-10-20: document-level `SOURCE_DOCUMENT_VERIFIED`. See the [source registry](ontology/official-source-registry.md), [document review](ontology/QNET_INFO_PROCESS_ENGINEER_REVIEW_20261020.md) and [proposed crosswalk](ontology/QNET_INFO_PROCESS_ENGINEER_CROSSWALK_REVIEW_20261020.md). Mapping approval and reuse permission remain separate and ungranted; publication HOLD. |
| `cred:info_process_industrial_engineer` | 정보처리산업기사 | National technical qualification; 한국산업인력공단 / Q-net | Current original criterion and validity interval not verified; older search listing is not sufficient authority. |

Programme type is immutable within a version. If an authority changes an award's name, administering body, or qualification type, create a new version and an audited succession relation; do not silently relabel history.

## Shared graph vocabulary

The canonical graph contains Credential/Program, CredentialVersion, Authority, Domain, Subject, Topic, ExamItem, Concept, ConceptAlias, Fact, TypedRelation, SourceDocument/SourceLocator, LearningContent, Question, Explanation, PracticalExercise, LearningEvidence, Skill, Role, RightsAttestation and append-only AuditEvent. ExamItem identifies an official criterion entry; Concept identifies a reusable idea. IDs are separate namespaces.

Concepts have stable opaque IDs such as `concept:security.access_control.authorization` and language-tagged labels. Labels are not identifiers. Facts are atomic claims with provenance, valid time, capture time, epistemic kind (`official_fact`, `interpretation`, `hypothesis`, `synthetic`) and review state. A source locator identifies page, table, section, paragraph, or attachment range. Store source metadata and links; do not copy protected source text by default.

## Mapping workflow and examples

Candidate mappings move `PROPOSED → SOURCE_VERIFIED → EXPERT_APPROVED → PUBLISHABLE`. Every edge stores evidence sources, source version, reviewer, confidence, valid time and status. A name match, shared keyword, or generated inference remains `PROPOSED`. Rejections and superseded mappings remain auditable.

Initial candidate topics (not official exam mappings): information security management systems; privacy; authentication/authorization/access control; operating systems; networks; databases; SDLC; secure coding; cryptography; vulnerability diagnosis; testing/quality; laws and regulation. Create separate concepts when meanings or scope differ. Use `sameAs` only with compelling identity evidence; prefer `related` or directional `broader`/`narrower` when only overlap is known. The database-to-database-security-to-access-control path in the project prompt is a synthetic navigation example, not a confirmed mapping.

## Learning scenario

After a learner studies a concept, UI may traverse only active, publishable relations and source-verified programme mappings. It can show neighbouring concepts and eligible practice content across programmes, always displaying the programme and criterion version. It must not add scores across qualifications or state that progress in one qualifies a learner for another. Content visibility also passes rights and review gates. Learner evidence is a separate principal-scoped stream and is not ontology evidence.

## Initial official-source register

- ISMS-P qualification/eligibility and current examination fields: KISA ISMS-P official site, https://isms.kisa.or.kr/qlfc/base/selectQlfcDgnssRegistForm.do and https://isms.kisa.or.kr/qlfc/wrng/selectWrngAplyDetail.do . KISA's 2026 homepage notice lists the 2026 cycle dates; see https://isms.kisa.or.kr/ . Certification criteria overview: https://isms.kisa.or.kr/sysm/intro/selectSysmCertDetail.do . The auditor exam blueprint is a separate source/version from certification criteria; KISA states exam questions/answers are non-public.
- CPPG official exam profile: https://www.cpptest.or.kr/new/privacy/cpp2.php . 2026 round notice: https://cpptest.or.kr/new/board/noticeView.php?b_idx=191 . The operator labels it registered, non-accredited private qualification; questions use laws effective on exam day.
- SW weakness diagnosis training: KISA https://www.kisa.kr/1051202 . The page distinguishes basic education, refresher education and the 40-hour diagnostician course with completion exam. Award scope and exact intake version need confirmation.
- Information Processing Engineer: the 2026-10-20 follow-up acquired the two official Q-net reports linked from the qualification page and criterion catalogue. Exact captured PDF digests, document applicability, original-versus-normalized locators and review limits are recorded in the [source registry](ontology/official-source-registry.md) and its linked reports. The catalogue's 2026-10-01 value for the future standard is a last-modified date, not an asserted first publication date. Document verification does not promote synthetic Concepts, programme fixture versions or any mapping.
- Information Processing Industrial Engineer: Q-net search result points to an older 2025-2027 entry; retrieve and verify the current source from Q-net before importing: https://www.q-net.or.kr/totalSearch.do?gSite=Q&pageNum=1&resFlag=N&searchMenu=total&searchQuery=%EC%A0%95%EB%B3%B4%EC%B2%98%EB%A6%AC%EA%B8%B0%EC%82%AC&searchSort=weight&totalQuery=%EC%A0%95%EB%B3%B4%EC%B2%98%EB%A6%AC%EA%B8%B0%EC%82%AC .
- Information security engineer/industrial engineer: KCA is commonly named as operator, but primary current authority and criterion documents were not located in this pass. Verify directly with the current responsible authority before importing. A secondary summary is not an acceptable criterion source.

Source rights, attachment digest, exact criterion attachment, and publication permissions remain individually unverified unless captured in the source register. This draft does not authorize reproduction of exam items or source materials.
