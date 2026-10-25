# 네 과정 학습 패키지와 온톨로지 대조 — 독립 검토 초안

2026-10-25 Asia/Seoul · 기준 PR #114 HEAD `19a140b211de943bdfab4ef1480d1c32d433a50b` · 패키지 원형 PR #110–#113

152개 편집 엔티티와 465개 관계를 전수 대조했다. 참조·방향·과정 소유권은 로컬 검사 PASS다. **의미 동일성, 공식 출제기준 매핑, canonical ID 및 운영 공개는 승인하지 않았다.** 네 패키지 바이트와 기존 편집 ID·관계는 모두 보존한다.


## 최신 후속 검증 — 원문 근거 연결 복구

고정 교재 version47의 전체 HTML SHA-256을 다시 확인하고, 기존 선택 스냅샷에서 빠진 근거 엔티티11개를 원래 ID/값으로 별도 캡처했다. 교재20개 개념의 원고/정의 근거 참조52개가 고유39개 원형에 연결된다. 기존224개 선택 값과 추가11개, 총235개 선택 값을 같은 원본의 JSON pointer에서 직접 대조했다. 원본을 동적으로 실행하지 않았다.

[정의 원문 근거 연결 대장](source-chain.ko.md) · [별도 추가 캡처/검토표 연결](source-chain.json) · [원본 바이트를 제공한 검증 결과](followup-source-chain/raw-source-result.json) · [이번 회귀 결과](followup-source-chain/validation.json).

catalogue의 과거 sourceFiles 두 Git blob도 원래 SHA로 읽었다. 17개 정의의 판·정의·포함/제외 범위가 현재 catalogue와 같고, 과거 검토표17개 subjectBindingSha256 및 정의 recordSha256이 모두 일치한다. 개인의 직접 심사가 아닌 과거 AI 위임 편집 기록과 OPEN/null 판정을 그대로 보존한다. 과거 전체 파일을 현재 ontology 경로로 복원하거나 새 승인으로 사용하지 않는다.

추가 캡처는 source-chain.json에만 저장했다. source-values.json·ontology-catalog.json·semantic-review.json·29개 후보 분류/이유/질문과 원래152개ID·465개관계는 변경0이다. 원문 근거 연결의 존재/동일성 확인과 의미 동일성·출제범위·권리 승인은 별도다. 전체 교재36개 정의 중 기존20개 대조 범위도 그대로이며 추가11개는 새 정의가 아니라 그20개의 근거 엔티티다.

기본 CI는 저장된 선택 값/참조와 과거 subject binding을 검사한다. 전체 원본 바이트를 새로 제공하지 않은 실행은 rawSourceChecks=NOT_PROVIDED로 표시한다. 이번 로컬 실행은 고정 HTML과 두 원래 Git blob을 제공해 원본 대조까지 통과했다. 이전 NOT_RUN/76개 결과를 덮어쓰지 않고 이번 결과를 별도 기록했다. 이번에는 기존76개와 새 원문 근거 회귀22개, 총98개 테스트가 통과했다.

재현:

```bash
python3 scripts/four_package_source_chain.py
python3 -m unittest discover -s tests -p 'test_four_package_source_chain.py' -v
# 원본 전체 바이트의 새 대조가 필요한 경우에만 고정 원형 파일을 제공
python3 scripts/four_package_source_chain.py --handbook /path/to/version47.html --catalog-drafts /path/to/original-drafts.json --catalog-worksheet /path/to/original-worksheet.json
```

## 이전 후속 검증 — 정식 스키마 엔진 및 사람 검토표

2026-10-25 후속 실행에서 기존 hash lock의6개 wheel SHA-256을 검증해 격리 환경에 설치했다. **정식 Draft202012 엔진8문서 PASS, 승인/권리/canonical/공식 매핑 변형24건 모두 거부**했다. 새 검사49개·스키마 회귀8개·보존 온톨로지 회귀19개, 총76개 테스트가 통과했다. 아래의47개/19개 및 스키마 NOT_RUN은 최초 제출 시점의 기록이며 덮어쓰지 않는다.

[양쪽 정의·범위·근거 위치를 담은29건 검토표](handoff.ko.md)를 추가했다. 원래29개 분류·이유·질문은 변경하지 않았다. 검토표는 semantic-review.json의 두 endpoint 정의/판/과정 소속과 지원 본문·문항·문맥 출처를 기계적으로 재현하며, 원형과 렌더링이 달라지면 검사에 실패한다. 실제 사람의 검토·판정은 여전히 null이다.

[정식 엔진 결과](followup-schema/schema-result.json) · [후속 회귀 및 보존 검증](followup-schema/validation.json). 기존 dependency lock과4개 schema, 패키지/문항/본문/해설, 152개ID·465관계 및 의미 후보29건은 변경0이다. 기존 workflow는 보존하고 이번 PR에서 만든 독립 workflow에만 schema job을 추가했다. 별도 전체 콘텐츠/브라우저/SHACL/RDF·운영 검증으로 확대 해석하지 않는다.

재현(기존 lock에 맞는 CPython3.12 환경):

```bash
python -m pip install --only-binary=:all: --require-hashes -r content/validation/schema-engine-linux-cp312.lock
python scripts/four_package_schema_review.py
python -m unittest discover -s tests -p 'test_four_package_schema_review.py' -v
```

## 최초 제출의 검토 결과와 읽는 순서

- [graph-audit.json](graph-audit.json): 152개 엔티티의 원래 ID/locator/소유 과정, 465개 관계의 원래 배열 위치·방향·타입, 24문항/4실습의 목표·개념·가상 근거·해설 연결을 보존한 대조표.
- [semantic-review.json](semantic-review.json): 새 패키지 개념 12개, 기존 정의 레코드 37개, 과정 간 54쌍 및 기존 정의와의 444개 비교 기록, 근거·차이·질문을 갖춘 검토 후보 29건.
- [inputs.json](inputs.json): 읽은 기존 파일45개의 Git blob SHA/바이트 SHA-256 고정. 입력 변경 시 자동 재고정하지 않고 `REVIEW_INPUT_CHANGED`로 실패한다.
- [local-validation.json](local-validation.json): 새 회귀47개 및 보존 온톨로지 회귀19개 실제 로컬 실행 결과. 새 구조 검사는 표준 라이브러리만 사용한다.

37은 교재에서 캡처된 편집 정의20개와 고정된 정보처리기사 후보 정의17개의 **레코드 수**다. 중복 의미를 제거한 정식 개념 수가 아니다. 예를 들어 교재 C12와 catalogue C12는 서로 다른 정의 레코드이며, 같은 짧은 코드로 동일성을 승인하지 않는다. 교재 전체36개 정의 중 이번 bridge가 보존한20개를 읽었고, 나머지16개를 읽은 것으로 보고하지 않는다.

## 과정별 구조와 연결

| 과정 | 엔티티 | 관계 | 학습목표/본문 절 | 문제/해설 | 실습/카드 | 개념/참고 |
| --- | ---: | ---: | --- | --- | --- | --- |
| ISMS-P 인증심사원 | 38 | 120 | 4/4 | 6/6 | 1/4 | 3/2 |
| CPPG 개인정보관리사 | 38 | 106 | 4/4 | 6/6 | 1/4 | 3/2 |
| 정보보안기사 | 38 | 117 | 4/4 | 6/6 | 1/4 | 3/2 |
| 정보보안산업기사 | 38 | 122 | 4/4 | 6/6 | 1/4 | 3/2 |

각 패키지의 lesson은 나머지37개 엔티티를 `contains`로 소유한다. 각 목표는 본문 절에서 다뤄지고, 하나 이상의 질문과 실습이 참조한다. 문항의 objectiveIds/conceptIds/scenarioEvidenceIds는 각각 targetsObjective/usesConcept/usesEvidence 관계 집합과 일치한다. 여섯 질문은 같은 코드의 해설에 일대일로 연결되며 답안·해설·비교 기준이 해설 문서에도 존재한다. 점수·자동 채점이 없는 독자 연습이다.

해설에는 개념으로 향하는 독립 관계가 없다. **해설 ←hasExplanation— 질문 —usesConcept→ 개념** 경로로 문맥을 추적했다. 이를 해설의 직접 개념 매핑이나 승인된 `assesses` 관계로 바꾸지 않았다. 4실습과 24문항을 실제 학습자 evidence로 사용하지 않았다.

| 과정 | 목표 | 가르치는 본문 | 연결 질문 | 실습 |
| --- | --- | --- | --- | --- |
| ISMS-P 인증심사원 | LO1 | B1 | Q1, Q2, Q4, Q6 | EX1 |
| ISMS-P 인증심사원 | LO2 | B2 | Q1, Q2, Q4, Q6 | EX1 |
| ISMS-P 인증심사원 | LO3 | B3 | Q3, Q4, Q5 | EX1 |
| ISMS-P 인증심사원 | LO4 | B4 | Q2, Q3, Q6 | EX1 |
| CPPG 개인정보관리사 | LO1 | B1 | Q1, Q2, Q3 | EX1 |
| CPPG 개인정보관리사 | LO2 | B2 | Q2, Q3 | EX1 |
| CPPG 개인정보관리사 | LO3 | B3 | Q4, Q5 | EX1 |
| CPPG 개인정보관리사 | LO4 | B4 | Q5, Q6 | EX1 |
| 정보보안기사 | LO1 | B1 | Q1, Q6 | EX1 |
| 정보보안기사 | LO2 | B2 | Q2, Q6 | EX1 |
| 정보보안기사 | LO3 | B3 | Q1, Q3, Q4, Q6 | EX1 |
| 정보보안기사 | LO4 | B4 | Q5, Q6 | EX1 |
| 정보보안산업기사 | LO1 | B1 | Q1, Q3, Q4, Q6 | EX1 |
| 정보보안산업기사 | LO2 | B2 | Q2, Q5, Q6 | EX1 |
| 정보보안산업기사 | LO3 | B3 | Q2, Q3, Q4, Q5, Q6 | EX1 |
| 정보보안산업기사 | LO4 | B4 | Q6 | EX1 |

## ID·정의 버전·과정 소속·출처

패키지 소속은 아래 고정 ID의 `EDITORIAL_AUDIENCE_ONLY`이며 officialCriterionVersion은 null이다. 공식 과정 내용·평가 난도·학점/점수 동등성으로 해석하지 않는다. 7개 registry는 6 credential/1 program을 유지하고 SW보안약점진단원 `prog:sw_weakness_diagnostician`은 program이다.

| 과정 ID | 패키지 내 코드 | 개념의 편집 ID | 정의 |
| --- | --- | --- | --- |
| `cred:isms_p_auditor` | C-EVIDENCE | `editorial:concept:fa365448-ecfa-5093-b00f-e435e6ef0d6b` | 자료가 가리키는 대상·환경·기간과 검토하려는 주장을 맞추어 확인 범위를 한정하는 편집 개념. |
| `cred:isms_p_auditor` | C-METHOD | `editorial:concept:be068ea6-6e4a-5a8c-bece-26cd167a58c5` | 자료 검토·설명 확인·조건을 정한 동작 비교 계획을 구분하고 계획의 존재를 실행 결과로 바꾸지 않는 편집 개념. |
| `cred:isms_p_auditor` | C-FOLLOWUP | `editorial:concept:6b9d31ad-a6f7-5bf9-9510-856e1ffbbe1f` | 조치 요청·처리 기록·변경 대상·후속 확인을 연결하여 완료 주장의 근거와 미확인을 구분하는 편집 개념. |
| `cred:cppg` | C-PURPOSE | `editorial:concept:11e461b2-099b-5027-bee3-d76d7b6fa906` | 구체적인 처리 업무와 항목의 사용·대체 가능성을 연결해 필요성을 설명하는 편집 개념. |
| `cred:cppg` | C-BASIS | `editorial:concept:f14facd5-d73c-53df-bbba-48bae3a669f8` | 업무상 필요·화면의 필수/선택 표시와 적용할 수집/이용 근거를 별도로 확인하는 편집 개념. |
| `cred:cppg` | C-LIFECYCLE | `editorial:concept:cadfb533-118f-5e7c-9df9-e300d8d89457` | 목적 종료·기간의 조건·법령 보존 사유와 저장 위치별 조치 범위를 구분하는 편집 개념. |
| `cred:info_sec_engineer` | C-SEMANTICS | `editorial:concept:3179f225-5239-54fe-90d7-42c3ea1a0a64` | 로그 생성 주체의 필드 계약으로 결과 코드가 뒷받침하는 처리 단계를 한정하는 편집 개념. |
| `cred:info_sec_engineer` | C-TIME | `editorial:concept:442dee9e-c745-52fe-95f7-7b4c07d72887` | 시간대 변환과 시계 오차·전송 지연·사건 순서의 불확실성을 구분하는 편집 개념. |
| `cred:info_sec_engineer` | C-CORRELATION | `editorial:concept:42bf4f7f-0de9-5c9f-8806-966acae289a4` | 요청·계정·사람의 연결, 수집 공백과 영향·사고 기준의 미확인을 나누는 편집 개념. |
| `cred:info_sec_industrial_engineer` | C-MODE | `editorial:concept:31a6769e-9eb0-5ba4-87fd-a602709a440e` | 대상별 소유자·그룹·기타 중 적용 범주를 선택하고 해당 비트를 읽는 편집 개념. |
| `cred:info_sec_industrial_engineer` | C-PATH | `editorial:concept:d8909e1d-1c9e-58ba-8e8a-19aab4837dcb` | 상위 디렉터리 탐색과 기존 일반 파일의 읽기/내용 쓰기 조건을 나누어 확인하는 편집 개념. |
| `cred:info_sec_industrial_engineer` | C-EVIDENCE | `editorial:concept:7f3a55fe-ad28-5527-8382-4cdcd54a3e65` | 명시한 단순 모델의 계산, 실제 프로세스/파일 상태와 요청 결과의 확인을 구분하는 편집 개념. |

위 12개 정의는 package revision `draft-1`로 고정했다. 별도 승인된 definitionRevision 필드는 없다. 각 ID·정의 pointer·지원 본문/질문/카드/실습·참고 문헌은 semantic-review에 기록했다. `C-EVIDENCE`, `S01`, `Q1` 등 짧은 코드는 패키지 로컬 코드다. 152개 전역 편집 ID는 중복0이다.

기존 교재20개 개념은 `source-values.json`의 `/contentOntologyDraft/concepts/*` 원형으로 대조했다. canonicalId=null, reviewState=NOT_REVIEWED이다. 개별 정의 버전은 없으므로 교재 version47·contentRevision·고정 파일 해시를 출처 버전으로 보존하고, 개별 정의가 승인된 것처럼 버전을 만들어 넣지 않았다. programmeIds는 bridge의 읽기 대상 과정 배열이며 소유/공식 출제 매핑이 아니다.

catalogue17개는 C01–C16(분리된 C09-A/B 포함)이며 각 definitionRevision(draft-1/draft-2), includedScope/excludedScope, PROPOSED, canonicalConceptId=null을 확인했다. catalogue의 원본 commit·과거 sourceFiles/blob SHA와 Q-net2026/2027–2029 기간별 문서 기록도 보존했다. 이는 고정 catalogue를 읽은 결과이고 원천 PDF를 새로 취득·재해시하거나 공식 매핑을 승인한 결과가 아니다. 현재 repository tree에 없는 과거 sourceFiles를 이번에 복구했다고 주장하지 않는다.

패키지 참고는 다음처럼 **기록된 범위**로만 사용했다. 이번 대조에서 외부 원문을 다시 조회하거나 권리·법령 최신성을 검증하지 않았다. 본문/문제의 의미 비교와 기존 메타데이터 대조가 범위다.

| 패키지 | 기록된 참고 판·위치 | 기록의 한계 |
| --- | --- | --- |
| ISMS-P 인증심사원 | NIST SP800-53A Rev.5(2022) · January2022 Rev.5 PDF; not a complete comparison with Release5.2.0 · §2.4.1–2.4.2, printed11/PDFphysical22 | Assessment objects and examine/interview/test distinctions only; no ISMS-P equivalence · rawFileByteHashVerified=false |
| ISMS-P 인증심사원 | KISA ISMS-P 인증심사원 자격검정 안내 · Page read2026-10-25; no exam-year attachment snapshot · ISMS-P 인증심사원 자격검정 안내 heading | Programme naming/context only, not an official curriculum mapping · rawFileByteHashVerified=false |
| CPPG 개인정보관리사 | 개인정보 보호법 관련 조문 · 법률제21445호(2026-03-10), 시행2026-09-11; observed2026-10-25 · 제15조·제16조·제21조 관련 부분 | Limited reading on purpose/necessity and destruction/preservation exception; not an application opinion or full legal review · rawFileByteHashVerified=false |
| CPPG 개인정보관리사 | CPPG 제48회 시행 공고 · Notice2026-06-22, exam2026-08-23; not the next sitting blueprint · 자격명·시험 당일 효력 법령 안내 | Programme context and date-scope caution only; no official item mapping · rawFileByteHashVerified=false |
| 정보보안기사 | NIST SP 800-61r3 · April2025 final · 인쇄25–26쪽, DE.AE-02·03·04·08 | Limited reading: analysis, correlation, impact and defined incident criteria; not exam mapping or case adjudication · rawFileByteHashVerified=false |
| 정보보안기사 | RFC 3339 · July2002 · §4.2·5.6 | Numeric offsets and timestamp representation only; not a complete RFC parser or clock accuracy certification · rawFileByteHashVerified=false |
| 정보보안산업기사 | Linux path_resolution(7) · Linux man-pages6.19 displayed; page date2026-02-08 · DESCRIPTION Step2/Step3/Permissions | Path search and permission-class selection only; fsuid/fsgid and capability details inform explicit exclusions, not runtime verification · rawFileByteHashVerified=false |
| 정보보안산업기사 | Linux inode(7) · Linux man-pages6.19 displayed; page date2026-02-08 · The file type and mode; ordinary permission masks | File type and ordinary permission bit masks only; not all special-bit behavior or official exam mapping · rawFileByteHashVerified=false |

패키지별 참고는 block/lesson에 연결된 문맥 근거다. 각 개념 정의의 모든 부분을 해당 외부 문헌이 직접 뒷받침한다고 주장하지 않는다. 법령 적용, ISO/NIST/국내 인증의 동등성, OS 전체 동작은 별도 검토가 필요하다.

## 공유할 수 있는 내용과 구별해야 하는 내용

공유 가능한 핵심은 **자료가 지지하는 주장 범위**, **계획/모델 기대값과 실제 관찰의 구분**, **일부 기록과 전체 범위의 구분**이다. ISMS-P의 ‘검토 완료’, 정보보안기사의 AUTH_OK/EXPORT_QUEUED, 산업기사의 비트 모델 ‘허용’은 이 공통 읽기 원칙을 재사용할 수 있다. 그러나 각각의 판단 대상·전제·확인 자료는 다르다.

- 개인정보 수집 항목의 최소화와 최소 접근 권한은 다른 개념이다.
- 법적 수집/이용 근거와 대상별 기술적 인가·파일 비트 허용은 대체할 수 없다.
- UID/GID·소유자/그룹/기타 판독을 RBAC의 역할 배정과 동일시하지 않는다.
- 요청/계정/세션/사람 연결과 인증 수단 통제 확인은 서로 다른 판단이다.
- 통제 검토 모집단의 완전성, 로그 수집 공백, 파일 모델의 생략 전제는 각각 다른 결손이다.
- 개인정보 보유/보존/파기는 법령 판·목적·저장 위치별 검토를 유지한다. 권한 회수 티켓과 같은 조치로 취급하지 않는다.

54개 과정 간 개념쌍 중8쌍에 구체 후보를 남겼다. 나머지46쌍은 `NO_LINK_PROPOSED`로 기록했으며 무관함의 증명이나 전문가의 기각이 아니다. 기존 정의444개 비교 중18개에 후보를 남겼다. 전수 비교 기록은 후보 탐색의 누락을 점검하는 대장이고, 자동 의미 판정 또는 444개 전문가 검토 완료를 의미하지 않는다.

## 사람이 검토할 후보 29건

범위 중첩8·관련성13·구별 유지6·선수관계 가설2. `IDENTICAL_SCOPE`/sameAs 후보는0이다. 전체 정의·범위에서 동일성 근거가 부족하므로 단어 유사성이나 공유 원칙만으로 동등성을 제안하지 않았다. 모든 검토자/판정은 null, 상태 PROPOSED/HOLD다.

| 검토 ID | 비교 대상 (주어 → 목적어) | 분류 | 근거와 남겨야 할 차이 | 사람에게 필요한 판단 |
| --- | --- | --- | --- | --- |
| 001 | 통제 근거의 주장 범위 → 검증 근거의 범위 | OVERLAPPING_SCOPE | 자료와 주장·대상·환경의 대응을 제한한다는 핵심이 겹친다. **차이:** ISMS-P는 대상/기간/목록 완전성과 통제 효과 주장에 집중하고 기존 개념은 실행·관찰·계획 상태를 포함한다. | 통제 검토의 하위 범위로 둘지, 공통 근거 범위 개념을 별도 상위로 둘지 검토한다. |
| 002 | 평가 방법과 실행 여부 구분 → 검증 근거의 범위 | OVERLAPPING_SCOPE | 계획의 존재와 실행 결과를 구분한다. **차이:** 검토·면담·시험 방법의 구분은 범용 실행 근거 범위와 완전히 같지 않다. | 평가 방법 자체와 실행 상태를 두 개념으로 나눌 필요가 있는가? |
| 003 | 개선 조치의 재확인 연결 → 접근 권한 검토 | RELATED | 권한 조정·회수와 확인 근거를 잇는 사례를 공유한다. **차이:** 개선 조치는 권한 검토보다 넓고 접근 권한 검토는 현재 업무상 필요성의 판단도 포함한다. | 권한 회수 사례의 관련성만 연결하고 일반 개선 조치와 구별할 수 있는가? |
| 004 | 개선 조치의 재확인 연결 → 보안 통제의 목적 | RELATED | 통제 활동·효과 확인 근거의 연결에 후속 확인이 기여한다. **차이:** 위험/통제 목적의 구분과 개선 티켓의 재확인은 다른 행위다. | 통제 목적 정의에 개선 조치 추적까지 포함시키지 않고 관련성만 표현할 수 있는가? |
| 005 | 목적별 항목 필요성 → 최소 권한 원칙 | KEEP_DISTINCT | 둘 다 필요한 범위를 줄이는 판단을 다루지만 판단 대상이 다르다. **차이:** 개인정보 항목의 수집 필요성과 기술적 접근 권한 제한은 동일하지 않다. | 최소 수집과 최소 권한의 용어 유사성만으로 합쳐지지 않는가? |
| 006 | 필요성과 처리 근거 구분 → 대상별 인가 | KEEP_DISTINCT | 처리 가능성 판단이라는 표현이 비슷하다. **차이:** 법적 수집/이용 근거와 주체·대상·행위별 기술적 인가는 서로 대체할 수 없다. | 법령 판·적용 조건과 기술적 인가 조건을 별도 기록하는가? |
| 007 | 기간·보존·처리 범위 → 검증 근거의 범위 | RELATED | DB 삭제 기록을 전체 내보내기·백업본 상태로 확대하지 않는 범위 판단이 연결된다. **차이:** 보유기간·보존 의무·저장 위치별 조치는 범용 근거 범위보다 독자적인 조건이 많다. | 기간/보존의 독자 정의를 유지하면서 근거 범위 읽기를 공유할 수 있는가? |
| 008 | 로그 결과의 관찰 단계 → 검증 근거의 범위 | OVERLAPPING_SCOPE | 처리 단계의 관찰을 더 큰 완료 주장으로 확대하지 않는다. **차이:** 로그 생성 주체와 필드 계약이 핵심이며 실행 상태/환경 범위 전반과 동일하지 않다. | 로그 결과 의미를 별도 하위 개념으로 두는 것이 적절한가? |
| 009 | 시간 표기와 시계 품질 → 검증 근거의 범위 | RELATED | 시각 정보의 품질이 확인 가능한 주장 범위를 제한한다. **차이:** 오프셋 표기·시계 오차·전송 지연은 별도 기술 내용이다. | 시간 품질을 근거 범위와 관련시키되 별도 정의로 유지하는가? |
| 010 | 연결 근거와 수집 범위 → 식별과 인증의 구분 | KEEP_DISTINCT | 계정·사람 연결을 검토할 때 식별/인증의 구분을 참고할 수 있다. **차이:** 요청/세션/사람의 상관과 수집 공백은 인증 수단 통제 확인 자체와 다르다. | 인증 성공 로그를 사람 동일성의 승인으로 바꾸지 않는가? |
| 011 | 연결 근거와 수집 범위 → 검증 근거의 범위 | OVERLAPPING_SCOPE | 수집 범위·공백과 영향/사고 미확인을 남기는 부분이 겹친다. **차이:** 상관 키 계약과 사람 연결은 이 패키지의 별도 내용이다. | 수집 범위와 상관 자체를 나눠 공통 개념과 특수 개념의 경계를 정할 필요가 있는가? |
| 012 | 기본 모드와 적용 범주 → 대상별 인가 | RELATED | 주체·대상·행위에 대한 제한된 권한 판독이 접근 판단과 관련된다. **차이:** 기본9비트 모델은 ACL/특권/추가 정책 등을 제외하고 범용 인가 전체를 뜻하지 않는다. | 특정 메커니즘 모델로 기록하고 범용 인가와 구별하는가? |
| 013 | 경로 탐색과 대상 행위 → 대상별 인가 | RELATED | 경로 탐색과 대상 행위별 조건을 읽는다. **차이:** 운영 환경의 모든 정책·시점·대상별 인가를 검증한 개념은 아니다. | 기존 일반 파일 읽기/내용 쓰기 범위를 유지하는가? |
| 014 | 기대값과 운영 근거 → 검증 근거의 범위 | OVERLAPPING_SCOPE | 단순 모델 계산과 실제 요청 결과의 확인을 구분한다. **차이:** 파일/프로세스 상태와 계산 전제에 초점이 있고 기존 개념은 더 일반적인 실행·관찰·계획 상태를 다룬다. | 상위/하위 범위와 단순 관련성 중 무엇이 적합한가? |
| 015 | 기본 모드와 적용 범주 → 역할 기반 접근통제 | KEEP_DISTINCT | 권한이라는 용어와 그룹 표기가 유사해 보일 수 있다. **차이:** UID/GID·소유자/그룹/기타 비트 선택은 역할 배정과 권한/제약의 RBAC 모델과 다르다. | POSIX 그룹을 RBAC 역할과 자동 동일시하지 않는가? |
| 016 | 경로 탐색과 대상 행위 → C12 | RELATED | 셸 파일을 읽거나 직접 실행할 때 경로/권한 조건을 참고할 수 있다. **차이:** 현재 파일 패키지는 일반 파일 읽기/내용 쓰기만 계산하며 프로그램 실행은 제외한다. C12도 스크립트의 모든 실행 방식에 x를 요구하지 않는다. | 프로그램 실행/스크립트 실행의 선수로 승격하기 전에 별도 범위와 근거를 확인하는가? |
| 017 | 로그 결과의 관찰 단계 → C09-A | RELATED | 관측 도구의 필드/값 의미를 읽고 실제 결과와 구분하는 학습 방식이 관련된다. **차이:** 로그 단계와 실행계획 추정 비용·예상 행 수는 서로 다른 도메인의 의미다. | 학습 전략의 유사성을 개념 동일성으로 바꾸지 않는가? |
| 018 | 평가 방법과 실행 여부 구분 → C09-B | KEEP_DISTINCT | 실행 여부를 구분하는 설명을 공유한다. **차이:** 문서/면담/시험 방법 구분은 정한 조건의 쿼리 실행 성능 관찰과 같지 않다. | 실행 상태의 공통 읽기와 실제 측정 기술을 별도로 유지하는가? |
| 019 | 통제 근거의 주장 범위 → 로그 결과의 관찰 단계 | OVERLAPPING_SCOPE | 완료/성공 표식을 근거가 다루는 주장 범위 안에서 읽는다. **차이:** 통제 검토의 모집단·환경과 로그의 생성 주체·처리 단계는 각각 다르다. | 공통 학습 내용만 공유하고 각 도메인의 판단 기준을 유지할 수 있는가? |
| 020 | 통제 근거의 주장 범위 → 기대값과 운영 근거 | OVERLAPPING_SCOPE | 확인한 범위와 실제로 관찰하지 않은 결과를 구분한다. **차이:** 통제 근거 범위와 파일 모드 계산/운영 상태 비교의 전제가 다르다. 같은 C-EVIDENCE 코드도 전역 ID가 아니다. | 공통 상위 후보로 묶을지 관련성만 둘지 정의를 대조한다. |
| 021 | 통제 근거의 주장 범위 → 연결 근거와 수집 범위 | RELATED | 자료 완전성과 수집 공백 때문에 전체 완료/미실행을 확정하지 못한다. **차이:** 대상 모집단의 누락과 로그 수집/상관의 공백은 다른 원인과 확인 자료를 갖는다. | 누락/공백을 같은 사실로 환산하지 않고 공통 원칙을 공유하는가? |
| 022 | 평가 방법과 실행 여부 구분 → 기대값과 운영 근거 | OVERLAPPING_SCOPE | 계획·모델 기대값이 실제 실행 결과를 대신하지 못한다. **차이:** 평가 방법의 분류와 파일 모델/운영 상태 확인은 동일 범위가 아니다. | 실행 상태 구분을 별도 재사용 단위로 분리할 수 있는가? |
| 023 | 개선 조치의 재확인 연결 → 기간·보존·처리 범위 | RELATED | 요청/조치 기록과 실제 대상별 후속 확인을 연결해야 한다. **차이:** 권한 회수 개선 확인과 개인정보 기간/보존/사본 조치는 적용 기준과 대상이 다르다. | 확인 절차의 공통 부분과 보존 의무 검토를 분리하는가? |
| 024 | 필요성과 처리 근거 구분 → 기본 모드와 적용 범주 | KEEP_DISTINCT | 허용이라는 단어만으로 같은 판단처럼 보일 수 있다. **차이:** 개인정보 처리 근거와 OS 기본 비트 계산의 허용은 별도 법적/기술적 층위다. | 비트 허용이 적법한 처리 근거라는 잘못된 경로가 생기지 않는가? |
| 025 | 로그 결과의 관찰 단계 → 기대값과 운영 근거 | RELATED | 성공/허용 표기와 실제 전달·작업 완료를 분리한다. **차이:** 로그 코드의 관찰 단계와 비트 모델의 계산은 관찰 근거의 종류가 다르다. | 로그 관찰과 모델 산술을 같은 evidence 유형으로 합치지 않는가? |
| 026 | 통제 근거의 주장 범위 → 필요성과 처리 근거 구분 | RELATED | 화면/발언 존재가 곧 판단 근거의 승인은 아니라는 학습 원칙을 공유한다. **차이:** 통제 효과의 근거 범위는 법적 처리 근거의 성립 판단과 다르다. | 공통 검토 습관만 재사용하고 법령 적용 판단은 분리하는가? |
| 027 | 기본 모드와 적용 범주 → 경로 탐색과 대상 행위 | PREREQUISITE | 경로 각 디렉터리의 x와 대상 파일 r/w를 읽으려면 적용 범주와 비트를 먼저 해석해야 한다. **차이:** 단원 내부의 제한된 모델 학습 순서 가설이며 공식 과정 선수 관계나 교육 효과를 입증한 것은 아니다. | 비트/범주 해석이 경로 조건 해석의 필수 학습 의존인지 전문가가 확인하는가? |
| 028 | 로그 결과의 관찰 단계 → 연결 근거와 수집 범위 | PREREQUISITE | 상관된 로그로 무엇을 주장할지 판단하기 전에 각 필드/결과 단계의 의미를 읽을 필요가 있다. **차이:** 요청 키 연결 자체와 결과 의미 판독은 나눌 수 있어 엄격한 필수 선수인지 미확인이다. | 권장 읽기 순서와 검증된 필수 선수를 구분할 수 있는가? |
| 029 | 시간 표기와 시계 품질 → 연결 근거와 수집 범위 | RELATED | 시각 품질은 여러 기록의 사건 순서를 판단할 때 연결된다. **차이:** 요청 키 기반의 상관은 시간 변환을 완료하지 않아도 가능하므로 일반적인 필수 선수로 승인하지 않는다. | 시간순 분석과 요청 키 상관을 구별하여 읽기 경로를 정하는가? |

선수 가설은 **기본 모드/범주 → 경로/대상 행위**, **로그 결과 의미 → 연결 근거/수집 범위**의 단원 내부 학습 의존 후보다. 단순 목차 순서에서 필수 선수를 추론하지 않았고 전문가의 필요성 판단·학습 근거는 미확보다. 과정 간 필수 선수 후보는0이며, 법적 처리 근거와 기술적 권한 중 하나를 다른 하나의 선수로 만들지 않았다. 시각 품질은 요청 키 상관의 필수 전제가 아니므로 관련성으로만 둔다.

## 기존 SKOS/RDF·canonical 계약과의 대조

대조한 계약: [canonical model](../../../CANONICAL_DATA_MODEL.md), [mapping spec](../../../CONCEPT_MAPPING_SPEC.md), [relation contract](../../../RELATION_TYPE_CONTRACT.md), [SKOS projection](../../../SKOS_PROJECTION_SPEC.md), [integration v1](../../../ontology/INTEGRATION_CONTRACT_V1.md).

| 편집 자료 | 기존 계약에 맞추려면 필요한 별도 검토 | 이번 처리 |
| --- | --- | --- |
| 12개 편집 개념 | stable canonical `concept:` ID, 정의/범위/출처/언어 및 검토 이력 | 기존 editorial ID만 참조; canonical ID 부여0 |
| contains/targetsObjective/usesConcept/usesEvidence/hasExplanation/인용 관계 | content/assessment 유형별 domain/range·inverse·RDF mapping을 가진 승인된 별도 계약 | 새 자동 검사에는 현재 편집 프로필만 선언; canonical registry 변경0 |
| related 후보 | 의미·출처와 대칭/저장 방향 정책의 승인 | 검토 행만 기록; `skos:related` triple 생성0 |
| prerequisiteOf 가설 | 선수→후속 방향, 의존 근거, 주기 검증, 검토/유효기간 | 고정된 두 방향의 후보만 기록; 정식 선수 승인0 |
| 범위 중첩 | 상위/하위/겹침의 포함 범위를 사람이 판단 | broader/narrower를 자동 선택하지 않음 |
| 동일성 | authoritative identity evidence + expert review | sameAs/`owl:sameAs` 생성0 |
| 공식 출제항목 매핑 | versioned ExamItem→Concept, 판·항목 위치·유효기간·검토자·권리 | officialMappings=[] 유지 |
| RDF export | PUBLISHABLE 기본 필터, 상태·출처·유효기간·검토자를 가진 reified assertions; 편집 graph 분리 | RDF를 새로 내보내거나 운영에 반영하지 않음 |

문제/해설/본문/실습·과정·출처를 모두 `skos:Concept`로 바꾸면 기존 계약의 자원 유형을 위반한다. labels로 IRI를 만들지 않는다. 학습목표·usesConcept는 검토된 rubric/assessment 없이 `assesses`로 변환할 수 없다. 후보 related의 표시 화살표는 비교 순서이며 승인된 유향 의미를 뜻하지 않는다.

고정 repository tree에는 `.ttl`/`.rdf`/`.nt` 직렬화나 operational canonical concept dump가 없다. 확인할 수 있는 것은 계약·고정 편집 catalogue·합성 fixture다. 과거282 triples의 외부 export를 이번에 재검증한 것으로 보고하지 않는다. 실제 운영 DB의 내용은 조회하지 않았으며 이 부재가 DB에 개념이 없다는 뜻은 아니다.

두 합성 fixture의 `concept:synthetic.access.control`과 `concept:synthetic.access_control`도 **서로 다른 literal ID**다. 세부 placeholder 정의와 synthetic lane을 확인했으며 real canonical 개념과 연결하는 대상으로 사용하지 않았다. 밑줄/점을 정규화해 합치지 않는다. 정식 온톨로지 개념과의 승격 판단에는 별도로 제공된 canonical snapshot/definition version/출처가 필요하다.

## 자동 검사·회귀와 보존

실행:

```bash
python3 scripts/four_package_ontology_review.py
python3 -m unittest discover -s tests -p 'test_four_package_review.py' -v
python3 -m unittest discover -s tests -p 'test_ontology_validation.py' -v
```

자동 검사 범위: JSON 중복 키/비정상 숫자,152개 ID의 namespace/전역 중복, 로컬 코드 중복, pointer/anchor ID 대응, 경로/심볼릭 링크 이탈,465관계의 domain/range·방향·중복·package 밖 참조,4과정 소유권과7개 registry 유형,목표→본문/문제/실습 연결,질문→해설 코드 pairing,본문/문제/실습 파일 해시,권리 record 소유권,canonical/공식 매핑/공개 승격 방지,기존 정의·버전·소속과 review snapshot의 일치,54/444개 비교 범위 및29개 후보 참조를 검사한다. 이는 현재 네 패키지의 고정 검토 프로필이며 모든 미래 패키지용 범용 온톨로지 엔진은 아니다.

새 회귀47/47 및 보존 합성 온톨로지 회귀19/19 PASS, skip0. 같은 타입의 개념 대상 교체·해설 pairing 교체, 승인/권리 위조, 선수 방향 역전, 교재 정의/버전/소속 변경, 비교 행 누락,symlink/경로 이탈,변경된 답안의 파일 해시만 새로 맞추는 우회도 거부했다. [새 로그](new-regressions.txt) · [보존 회귀 로그](preserved-ontology-regressions.txt) · [대조 출력](review-check.txt).

정식 JSON Schema 엔진 재실행은 이 환경에 jsonschema/referencing이 없어 **NOT_RUN**이다. 과거의8개/71개 문서 PASS를 이번 실행 결과로 재사용하지 않았다. 전체 기존 콘텐츠 회귀, 제품/브라우저, SHACL/RDF 엔진 및 운영 DB/예제/실제 계정·파일 권한 시험도 NOT_RUN이다. 새 검사와 회귀는 원본에 쓰지 않는다.

기존 workflow·timeout·permissions·검사기·schema·catalogue·원고·ID·관계는 변경0. 새 독립 workflow만 추가한다. PR은 #114를 base로 삼아 기존 package/bridge와 새 검토 변경의 diff를 분리한다. main/선행 Draft 병합·배포·CI 재실행·runner/결제/필수 검사 설정은 변경하지 않는다. 제출 후 실제 원격 CI 상태는 로컬 결과와 분리해서 기록한다.

권리 UNKNOWN·전문가/공식 매핑/운영 공개 HOLD, publishable=false 유지. 사람의 판단과 승인0,canonical/학습자 evidence 쓰기0.
