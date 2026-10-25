# C14·C15 저장소 모듈 검토 인계

현재 통합 검증은 [필수 네 검사 안내](validation/COMBINED_EDITORIAL_GATES_20261025.md)를 따른다. C02/C03 안내·목표 차이 대장과 이 C14/C15 분류/과거 실습 근거 대장을 한 입력에서 검사한다. 아래 #78/후속 개별 PR의 수치·실행 기록은 각 고정 입력의 이력이며 최신 전체 통과나 현재 실행으로 전용하지 않는다. 원고/영수증·미승인 상태를 보존한다.

2026-10-25 KST. 기준은 Draft PR [#78](https://github.com/namola78-svg/securitylearning/pull/78)의 고정 HEAD `bee3cc45f494bf6a1060dd52cd865bc2c119f517`이다. 이 문서는 기존 원고의 위치·검증·미승인 범위를 정리한 AI 편집 인계이며 실제 전문가 검토나 운영 공개 승인이 아니다.

## 기존 집필과 저장소 등록

두 개념의 원고는 GitHub 외부에 이미 존재했고, 저장소 모듈은 [#61](https://github.com/namola78-svg/securitylearning/pull/61)에 구성되어 있었다. 따라서 최초 콘텐츠를 새로 집필했다고 표시하지 않는다. [#72](https://github.com/namola78-svg/securitylearning/pull/72)의 기존 추가 원고를 #73 → #75 → #76 → #78이 승계했다. #77의 정식 엔진 연결과 별도로 #78에는 같은 기존 엔진 및 공유 사례 계약까지 들어 있으므로 이번 인계는 #78을 재사용한다. 선행 PR을 병합하거나 닫지 않는다.

- 기존 원고 파일 ID: `libfile_bad40fed1b80819185b3951175ead27e`.
- 통합 교재 파일 ID: `libfile_338e64b2139c8191918a1ccc58525ba9`.
- 두 모듈의 현재 고정 snapshot은 교재 version **13**, `modifiedAt=2026-10-24T22:30:57.904711Z`다. 저장소 밖 최신 교재 전체와의 동기화 완료를 뜻하지 않는다. 후속 version15의 별도 분류·목표·맥락 컬렉션 검토는 남아 있다.
- 최초 snapshot과 v13 snapshot, 기존 편집 ID·본문·정답·배점·코드·실행 영수증을 보존한다. 각 `sourceReference`/`currentSourceReference`에 선택 엔티티 ID·의미 SHA-256·snapshot 포인터·원래 교재 포인터·버전이 있다. 선택 JSON의 의미 해시를 원본 HTML/ZIP/PDF 바이트 해시로 표시하지 않는다.

| 구성 | C14 소프트웨어 보안 설계 | C15 입력값 검증 |
| --- | --- | --- |
| 본문·학습목표·사례 | [lesson.ko.md](drafts/info-process-engineer/c14/lesson.ko.md) | [lesson.ko.md](drafts/info-process-engineer/c15/lesson.ko.md) |
| 11문항·2실습·배점 | [practice.ko.json](drafts/info-process-engineer/c14/practice.ko.json) | [practice.ko.json](drafts/info-process-engineer/c15/practice.ko.json) |
| 정답·해설·실습 루브릭 | [answers.ko.md](drafts/info-process-engineer/c14/answers.ko.md) | [answers.ko.md](drafts/info-process-engineer/c15/answers.ko.md) |
| 목표4개·복습카드7개·연결·권리 | [module.json](drafts/info-process-engineer/c14/module.json) | [module.json](drafts/info-process-engineer/c15/module.json) |
| 고정 원고・정정/보존 대장 | [v13 snapshot](drafts/info-process-engineer/c14/source.snapshot.v13.json) · [reconciliation](drafts/info-process-engineer/c14/source.reconciliation.json) | [v13 snapshot](drafts/info-process-engineer/c15/source.snapshot.v13.json) · [reconciliation](drafts/info-process-engineer/c15/source.reconciliation.json) |
| 평가 기준 | 문항 22점 + 실습 16점 = 38점 | 문항 22점 + 실습 18점 = 40점 |
| 모듈 자산 검토 레코드 | 52건 UNKNOWN/HOLD | 61건 UNKNOWN/HOLD |
| 기존 편집 lesson ID | `editorial:lesson:00bffd1d-378e-5013-925a-1ef8136c3543` | `editorial:lesson:656c4855-d999-5e8c-8946-ae668c53e518` |

배점은 기존 개별 문항·실습 루브릭을 따른다. 자동 채점·합격선·역량 인정은 설정하지 않았고 학습 evidence 쓰기는 없다. 모듈 실습4개와 [공유 CAP-EX1](drafts/info-process-engineer/document-read-case/practice.ko.json)은 소유 정의를 구분하며 같은 공유 실습을 다시 합산하지 않는다.

## 검토할 개념 경계

C14는 요구와 위험을 구조·구성요소·데이터 흐름의 보호 결정 및 근거로 연결하는 설계 활동이다. 공유 링크 제안의 대안·잔여 위험 기록과 문서 읽기의 검사/인가/본문 접근 경계가 가상 사례다. C15는 입력 사용 전에 형식·자료형·업무 의미 제약을 검사하고 부적합 입력을 처리하는 통제다. 예약 날짜·좌석 계약과 엄격한 문서 ID·누락/null/추가 필드 사례가 있다.

| 통제 | 검토 질문 | 기존 원고에서 확인할 위치 |
| --- | --- | --- |
| 입력 검증 | 이 값이 입력 계약을 만족하는가? | C15 LO1/LO2/LO4, EX1/EX2 |
| 인가 | 신뢰된 주체가 이 대상에 이 동작을 해도 되는가? | C14 LO4/EX2, C15 LO3 |
| SQL 매개변수화 | 데이터 값을 SQL 구문과 분리해 전달하는가? | C15 LO3, 공유 사례의 매개변수 조회 경계 |
| 출력 인코딩 | 출력 맥락에 맞춰 데이터를 표현하는가? | C15 LO3 및 제외 범위 |

정상 입력만으로 읽기 권한이 생기지 않는다. 입력 검증의 통과를 SQL 매개변수화나 출력 인코딩의 실행·완료로 표시하지 않는다. 위 문항/목표 연결은 편집상의 위치 안내이며 새 canonical 관계가 아니다.

## 정의 개정과 공식 출제기준 연결 후보

두 정의는 [PR31 고정 bundle](https://github.com/namola78-svg/securitylearning/blob/014315756832f43234e0d24351c703edc502cb4a/ontology/QNET_INFO_PROCESS_ENGINEER_REVISED_DRAFTS_20261020.json)의 `draft-1`을 승계한다. C14 정의는 `/conceptCandidates/14`, C15는 `/conceptCandidates/15`다. module의 `conceptBinding`과 `mappingReferences`에 bundle commit/blob/포인터 및 검토표 `reviewId`·`subjectBindingSha256`가 있다. 정의 개정이나 공식 매핑을 이번에 승인하지 않았다.

| 개념 | 연결 후보 | 공식 기준 판 | 모드·PDF 물리 쪽 | 고정 bundle 근거 포인터 |
| --- | --- | --- | --- | --- |
| C14 | M14 | 2026 | 필기 9쪽 | `/mappingCandidates/13` |
| C14 | M24 | 2027–2029 | 필기 8·9쪽 | `/mappingCandidates/23` |
| C14 | M31 | 2026 | 실기 21쪽 | `/mappingCandidates/30` |
| C14 | M37 | 2027–2029 | 실기 20쪽 | `/mappingCandidates/36` |
| C15 | M15 | 2026 | 필기 9쪽, 추출 표 10행 | `/mappingCandidates/14` |
| C15 | M25 | 2027–2029 | 필기 8쪽, 추출 표 18행 | `/mappingCandidates/24` |

모두 **PROPOSED / UNRESOLVED / HOLD**다. 공식 판의 원천 URL·효력 기간·기존 PDF 해시는 module의 `officialSourceRecords`에 있다. 이번에는 그 GitHub 기록만 대조했으며 공식 PDF 재취득·재해시·본문 재판독은 하지 않았다. C15 후보의 원문 범위 ‘검증 및 표현’을 입력 검증과 완전히 같다고 확정하거나 출력 인코딩까지 흡수하지 않는다. C14 실기 후보의 구현 환경·일정 범위와 설계 활동의 관계도 검토 대상이다.

## 현재 검증과 이전 기록

고정 #78의 기존 검증기·계약·테스트를 다시 실행했다. 새 검증 로직·원고·문항·학습 예제 runtime은 추가하지 않았다.

| 검사 | 이번 실제 로컬 결과 |
| --- | --- |
| 정식 Draft 2020-12 엔진 | JSON **67문서 PASS** |
| 모듈 편집 정합성 | **17모듈·837자산 PASS**, 오류0 |
| 공유 사례 별도 정합성 | **1사례·11자산·1실습 PASS** |
| 전체 Python 회귀 | **171/171 PASS, skip0** |
| C02/C03 기존 목표 표현 차이 | **9건 REVIEW HOLD** |
| 새 학습 예제 실행·제품/브라우저·실제 인증/HTTP/운영 DB | **NOT_RUN** |

JSON67개는 module17/practice17/snapshot29 및 공유 metadata/case/practice/snapshot4다. 보조 JSON·영수증·fixture 전부의 개별 schema 검증을 뜻하지 않는다. [이번 결과](evidence/security-handoff/current-result.json), [회귀 로그](evidence/security-handoff/python-tests.txt), [파일·입력 보존 영수증](evidence/security-handoff/verification-receipt.json)을 구분한다. CPython3.12/Linux x86_64와 기존 hash lock 환경에서 재현하며 [공유 계약 설명](validation/SHARED_CASE_INTEGRATION_20261025.md)을 따른다.

#69/#71/#73의 포인터12개 FAIL, #75의 정식 엔진 NOT_RUN과 #77의 공유 metadata 제외는 각 고정 입력의 과거 기록이다. 현재 #78 입력에는 포인터 정정 및 공유 계약이 포함돼 있으므로 그 과거 상태를 현재 결과로 읽지 않는다. 과거 원시 기록은 삭제하거나 현재 PASS로 덮어쓰지 않는다.

#78의 원격 [편집 run](https://github.com/namola78-svg/securitylearning/actions/runs/40141788746)과 [제품 run](https://github.com/namola78-svg/securitylearning/actions/runs/40141788759)은 서비스상 FAILURE이며 모든 job의 runner_id=0·steps=[]로 실제 검사 **NOT_RUN**이다. 이번 로컬 PASS를 원격 PASS로 전용하지 않는다. 구체적 차단 원인은 확인되지 않았으며 전체 상태는 **VALIDATION_HOLD**다.

## 남은 판단과 HOLD

정확성·교육 효과·목표 표현 차이·후속 교재 컬렉션·공식 판 사이 범위/평가 깊이는 사람 검토가 필요하다. 실제 전문가 검토, 저작권/재이용 허가, 정식 온톨로지/공식 매핑 승인 및 운영 공개는 **HOLD**, rights **UNKNOWN**, `publishable=false`를 유지한다. 이 인계는 사람 판단·허가·canonical 관계·학습 evidence를 생성하지 않는다.

## 후속: 기존 문항·활동·목표 분류의 저장소 연결

PR79 고정 HEAD `7d58340596863c64f3a6cc88536b2816351f4c52`를 부모로 교재 version18(`modifiedAt=2026-10-24T23:25:25.382012Z`)의 embedded bundle JSON을 읽었다. [기존 연결 검토 대장](validation/review/security-annotations.md)과 [선택 원천](validation/review/security-annotations.source.v18.json)에 평가 문항20·범위 경계 문항2·카드14·모듈 실습4·목표8 및 본문 색인32개를 연결했다. 개념8개·오개념 초안19개와 합쳐 선택 원천 레코드는107개다. 새 원고·문항·카드·실습을 집필한 수가 아니다.

등록된 고유 선택 엔티티89개의 값은 v18과 동일하다. 기존 module/source.snapshot.v13.json과 공식 후보 정의·매핑을 수정하지 않는다. 판이 다른 전체 HTML 바이트나 모든 후속 컬렉션의 동일성을 주장하지 않는다. 범위 경계 문항2개에 평가 개념·목표를 억지로 부여하지 않았고, 인가·입력 구문·업무 규칙·근거 범위 등 세부 편집 개념을 단원 소속 및 공식 후보와 구분했다.

기존 실습2개에 남은 `NEW_SYNTHETIC_TRACE_EXECUTED_SEE_STRUCTURE_RECEIPT`는 원천의 검토 메모와 함께 보존했다. 이를 현재 실행 통과로 사용하지 않는다. 외부 참조8개 중 문항5개는 대상 모듈 밖의 원천 참조이며, 문항1개·과거 기록 블록1개·CAP-EX1은 기존 공유 snapshot으로 연결한다. 기존 실습·실행 수를 새로 합산하지 않는다. 사람 검토·권리·공식 매핑·공개 HOLD는 그대로다.

## 네 실습의 실행 근거 해석 보완

PR84 고정 HEAD `142ed38967df87ea7b99d629c002dcb261facf34`의 원고·영수증을 보존하고 [기존 대장의 실습 근거 표](validation/review/security-annotations.md)에 연결 의미를 보완했다. C14/EX1은 설계 판단·후속 확인 계획이다. 이 실습에도 있는 공통 영수증 경로는 맥락 참고이며 그 실습을 실행했다는 근거가 아니다. C15/EX1은 과거 예약16사례, C14/EX2와 C15/EX2는 같은 과거 문서 흐름20사례·22호출을 참조한다. 두 실습에 다시 더하지 않으므로 고유 과거 호출은38회다. 별도 공유 CAP의18요청/6제약 거절은 이 수에 포함하지 않는다.

이번에는 함수를 재실행하지 않았다. 영수증에 결속된 입력/코드5개 해시, 기록과 fixture의 기대 결과·호출 수·원래 harness 미복구·설계 계획과 실제 인증/HTTP/DB/원자적 철회 미실행을 읽고 대조했다. 과거 PASSED를 현재 제품 통과나 학습자 완료로 바꾸지 않는다. 원천 실행 표기2건은 HOLD이며, 분류 원천107레코드·89개 엔티티·모든 원고194파일·문항/배점/권리를 유지한다.

[현재 대장 검사](validation/evidence/practice-evidence-boundaries/review-result.json) · [정식 콘텐츠 검사](validation/evidence/practice-evidence-boundaries/full-schema-result.json) · [회귀 로그](validation/evidence/practice-evidence-boundaries/python-tests.txt) · [보존/검증 영수증](validation/evidence/practice-evidence-boundaries/verification-receipt.json). 별도 검토 대장 변경은 정식 콘텐츠 엔진67문서 수를 늘리지 않는다. 전문가·저작권/허가·정식 매핑·공개 HOLD 및 publishable=false는 그대로다.
