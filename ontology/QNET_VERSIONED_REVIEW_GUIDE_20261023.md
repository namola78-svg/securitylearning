# revision-3 버전 인식 전문가 검토 입력표

이 입력표는 PR #20의 `7147d3f3e271ced2da7cb3ce891fbbf6933b8b8d`에 고정한 별도 검토용 자료다. 지정 검토자는 **이기영**이지만, 새 사람 판단·서명·검토 시점은 전부 미작성이다. 작성 도구는 Codex AI다. 이 문서는 실제 이기영의 검토나 승인을 주장하지 않는다.

**SEC-10 정책 적용(2026-10-28):** 이 83개 입력은 실제 사람 검토를 선택적으로 수행할 때 사용하는 버전 결속 인수인계 자료다. `humanReview` 미작성·`completedHumanReviews=0`와 지정 검토자 표시는 실제 사람 검토/승인이 없다는 기록이며, 이를 완료해야 비공개 콘텐츠 집필·온톨로지 후보 개발·독립 교차검토·RDF/SHACL·자동 회귀검사를 시작할 수 있다는 뜻이 아니다. AI/위임 검토는 수행 방식을 밝혀 기록하고 실제 사람 승인으로 전용하지 않는다. 기본 CLI/CI의 미작성 입력 보존 검사는 고정 인수인계 자료의 무단 변경 방지 계약이지 개발 진행 차단 조건이 아니다. 공식 출처·권리/라이선스·의미/공식 매핑 검증, Canonical Authority 승격/쓰기, 운영/공개 제한은 독립적으로 유지하며 미확인 항목은 `PROPOSED/UNRESOLVED`, 권리 `UNKNOWN`, 공개 `HOLD`로 보존한다. 이 설명은 `SOURCE_VERIFIED`·`EXPERT_APPROVED`·`PUBLISHABLE` 상태 전이 또는 실제 사람 승인/재이용 허가를 생성하지 않는다.

## 원본과 현재 입력

기존 `QNET_INFO_PROCESS_ENGINEER_REVIEW_WORKSHEET_20261020.json`을 편집하지 않는다. `55bcbeb9c6c790c9059344828e9d11d50d6020a6`의 해당 파일과 PR #20의 파일은 Git blob `3b11ac1c6e9b99b4a8349caf85059ae950ac3968`로 일치한다. 기존 82개 항목, 과거 정의·범위, 위임 판단, 작성자와 날짜, 편집 초안 및 검토자 지정 이력을 원본에서 그대로 보존한다. 새 입력표의 `historicalArchive.items`는 82개 항목 모두를 JSON pointer·항목 SHA-256·현재 검토 ID로 연결한다. 해시는 파일 신원과 구조 보존을 검사하며 내용의 진실성을 증명하지 않는다.

새 `QNET_INFO_PROCESS_ENGINEER_VERSIONED_REVIEW_WORKSHEET_20261023.json`은 개념 17 + 연결 38 + 관계 5 + 경계 3 + 권리 20 = **83개 현재 입력**을 제공한다. 의미 검토는 63개다. 기존 62개 의미 + 20개 권리 항목과 개수를 혼동하지 않는다. `CR-C09`는 두 현재 개념 입력으로 연결된다. 나머지 과거 항목은 각 현재 입력으로 연결한다. 같은 정의를 유지한 항목도 새 직접 판단을 자동 생성하지 않는다.

현재 개정안 blob은 `39991e71476f53247f6335194806c80c72c50789`, `bundleRevision=revision-3`이다. 정의 판은 개념별 `definitionRevision`으로 별도 고정한다. revision-3이라는 묶음 이름을 모든 개념의 정의 판으로 사용하지 않는다.

## 우선 검토

| 대상 | 현재 고정 대상 | 남은 검토 범위 |
| --- | --- | --- |
| C09-A | 쿼리 실행계획 분석, draft-2 | 추정 계획·비용·예상 행 수 해석의 경계. 과거 CR-C09의 분할 권고는 새 정의 직접 심사가 아님. 현재 이 후보를 대상으로 하는 공식 연결 후보는 없음. |
| C09-B / M09 | 쿼리 실행 성능 측정, draft-2 / Q-net 2026 PDF 3쪽 | 실행 시간·노드별 실제 행 수라는 좁힌 정의와 원문 측정 범위·방법·깊이 대조. M09의 현재 대상은 C09-B이며 C09-A로 확대하지 않음. |
| C01 및 해당 연결 | 현행 시스템 분석, draft-1 | B15의 일부 제약 근거를 전체 플랫폼·성능·DBMS·비즈니스 융합 분석의 지지로 확대하지 않음. C01 근거 파일의 coverageMatrix·definitionAssessment·mappingEffect를 읽고 검토 범위를 기록. |
| C12 | 셸 스크립트, draft-2 | POSIX 기술 경계와 Bash 구현 사례 구분. GNU B10 본문·버전 미검증, 전체 규격·적합성·확장 전체 미검증의 한계를 보존. |
| M12 | C12 draft-2 / 2026년판 PDF 8쪽 `5. shell script` | 원문 명칭 확인과 의미 해결을 구분. 구현·평가 깊이·최종 대상·별칭 및 판 사이 의미 관계는 미승인. |
| M22 | C12 draft-2 / 2027–2029년판 PDF 7쪽 `5. 쉘 스크립트` | M12와 다른 원천 판·해시·기간·위치를 유지. 과거 draft-1의 OVERLAPPING_SCOPE 권고를 승계하지 않음. |

M12·M22의 현재 개정안은 `UNRESOLVED_FOR_DRAFT_2_AFTER_BODY_COMPARISON`, 실제 연결 상태는 `PROPOSED/UNRESOLVED`다. 새 입력표는 이를 해결하거나 원문을 새로 열람했다고 기록하지 않는다. C01/C12 별도 근거 파일도 blob을 고정해 현재 맥락을 보존한다. 추가 기술 원문 검증은 이 변경의 범위가 아니다.

## 입력 방법

각 `reviewItems[]`의 `subject`는 대상 ID, 개념별 정의 판·정의·포함/제외 범위·별칭, 원천 판·기간·해시·위치, 현재 자료 commit/blob/JSON pointer와 항목 SHA-256을 포함한다. `recordedState`와 `recordedRecommendationStatus`는 현재 자료의 미해결 상태·부분 근거 한계·전문가 미승인을 그대로 표시하는 읽기 전용 맥락이다. 연결은 실제 현재 대상 정의를 포함하고 관계는 양쪽 정의를 포함한다. 경계 제안은 적용 대상 정의와, 고정된 원본 제안·현재 disposition을 참조한다. 권리 입력은 기존 20개 주체의 원천 URL·판·위치를 유지한다. 이는 모든 추가 문헌·파생 콘텐츠의 권리 검토가 완결됐다는 뜻이 아니다. 원천·파생 콘텐츠 권리는 각각 UNKNOWN/HOLD다.

`humanReview`는 다음과 같이 실제 검토자가 직접 작성할 공간이다. 지금은 `null` 또는 빈 배열이다. `assignedReviewerName`, AI의 `recordedOn`, 과거 `delegatedAssessment`에서 값을 복사하지 않는다.

| 필드 | 기록할 내용 |
| --- | --- |
| reviewerName / reviewerOrganization / reviewerExpertise | 실제 직접 검토자·소속 또는 개인 자격·관련 전문 범위. 모르는 값을 추정하지 않음. |
| judgmentAuthor / method | 실제 판단 작성자 및 HUMAN_DIRECT. 위임 AI 판단은 직접 사람 기록으로 변환 불가. |
| reviewedAt | 실제 판단 시점, 시간대가 있는 ISO 8601. 자료 작성일이나 자동 실행 시간을 대신 넣지 않음. |
| decision / rationale | 종류별 허용 판단과 직접 판단 근거. canonical 승인·권리 허가를 생성하는 어휘는 없음. |
| evidenceReferences | reference, pinpoint, reviewedScope를 갖는 실제 확인 근거 배열. |
| reviewScope | included, excluded, unresolved를 각각 명시. 원문 열람·구조 검증·의미 판단의 범위를 구분. |
| reviewedSubjectBinding | 실제 검토한 행의 subjectBindingSha256. 대상·정의·판을 실제 확인한 후 기록. |
| personalDirectReviewAttestation | 실제 직접 검토자가 확인하는 표시. AI 또는 준비 스크립트가 채우지 않음. |

현재 문서의 `canonicalApproval`은 항상 null, `worksheetStatus`는 OPEN이며 권리 UNKNOWN·공개 HOLD다. 직접 판단을 나중에 기록해도 이 문서가 canonical·정식 매핑·재이용·공개 권한을 부여하지 않는다. 권리 허가 판정은 이 입력표의 지원 범위 밖이며 별도 근거·절차가 필요하다.

## 검증과 실행

```sh
python scripts/qnet_versioned_review.py
python -m unittest discover -s tests_versioned_review -v
```

기본 CLI와 새 CI는 **신규 판단 전체 미작성**을 검사한다. `--allow-recorded --worksheet /path/to/separate-submission.json`은 미래의 별도 제출본에 한해 직접 기록의 필수 필드·시점·버전 결속·완료 개수를 검사하는 명시적 옵션이다. 이 옵션도 사람 신원·근거의 진위·실제 열람·전문성·의미의 옳음을 인증하지 않는다. 문자열과 attestation을 모두 꾸민 기록의 진실성을 이 검증기로 입증할 수 없다. 완료 집계는 완전한 기록만 센다. 현재 원본 입력표나 이력 파일을 덮어쓰는 출력/생성 옵션은 없다.

불변 맥락·원천 해시·대상·정의·원천 판·우선순위·과거 참조를 변경하거나 미작성 판단 대신 과거 AI 객체를 넣으면 거부한다. 검토 없이 승인·완료를 채우거나 UNKNOWN/HOLD를 해제하거나 알 수 없는 승인 필드를 삽입해도 거부한다. 판이 바뀌면 신규 검토 묶음과 검증 계약을 별도 검토해야 한다.

기존 `.github/workflows/ontology-review.yml`, 과거/현재 분리 실행기, 기존 355개 검사·fixture·자료·이력은 수정하지 않는다. 새 workflow는 Python 3.11/3.13에서 새 회귀와 미작성 입력 검증을 실행한다. 합성 테스트의 가상 사람 기록은 메모리·임시 디렉터리에서만 사용하고 실제 입력표에 저장하지 않는다.

검증 PASS는 구조·버전·보존·기록 완결성만 의미한다. 신규 사람 승인 0, canonical 승인 0, 공식 매핑 생성 0, 재이용 허가 0을 유지한다. 앱·DTO·DB·배포·운영 데이터 변경, PR 병합 및 학습 콘텐츠 공개는 수행하지 않는다.
