# C14·C15 기존 개념 분류·목표 연결 검토 대장

2026-10-25 KST. 교재 version18의 기존 제안을 편집 ID로 연결했다. 의미·문항 타당도·학습 성취·공식 매핑 승인이 아니다.

기존 모듈의 v13 선택 엔티티89개 값은 현재 v18과 모두 같다. 원고·문항·카드·실습·목표를 새로 집필하거나 module snapshot을 v18로 바꾸지 않았다.

[선택 원천](security-annotations.source.v18.json) · [기계 판독 대장](security-annotations.json)

20개 평가 문항 + 2개 범위 경계 문항, 카드14개·실습4개, 목표8개와 본문 색인32개를 연결했다. 개념8개·오개념 초안19개는 편집 제안이다.

단원 소속 C14/C15와 문항의 세부 평가 개념을 구분한다. 입력 검증·인가·SQL 매개변수화·출력 인코딩을 동일 통제로 승격하지 않는다. 편집 개념 정의는 PR31 draft-1 정의를 개정하지 않는다.

| 기존 위치 | 연결 종류 | 편집 주 개념/맥락 | 검토할 구분 |
| --- | --- | --- | --- |
| [C14/Q7](../../drafts/info-process-engineer/c14/practice.ko.json#/questions/6) | questionConceptAnnotations | 대상별 인가 | 인가 원천 실패와 허용 결정 |
| [C14/Q8](../../drafts/info-process-engineer/c14/practice.ko.json#/questions/7) | questionConceptAnnotations | 대상별 인가 | 주체가 같아도 새로운 대상은 별도 판단 |
| [C14/Q9](../../drafts/info-process-engineer/c14/practice.ko.json#/questions/8) | questionConceptAnnotations | 소프트웨어 보안 설계 | 외부 실패 응답 계약과 내부 진단 원문 |
| [C14/Q10](../../drafts/info-process-engineer/c14/practice.ko.json#/questions/9) | questionConceptAnnotations | 검증 근거의 범위 | 요청 사이 철회와 인가·조회 사이 동시 철회 |
| [C14/Q11](../../drafts/info-process-engineer/c14/practice.ko.json#/questions/10) | questionConceptAnnotations | 검증 근거의 범위 | 다음 요청의 재확인과 원자적 철회 보장 |
| [C15/Q7](../../drafts/info-process-engineer/c15/practice.ko.json#/questions/6) | questionConceptAnnotations | 입력 구문 검증 | ASCII 전체 일치와 비슷한 Unicode 표시 |
| [C15/Q8](../../drafts/info-process-engineer/c15/practice.ko.json#/questions/7) | questionConceptAnnotations | 입력 구문 검증 | 추가 필드 거절과 실제 인증 경계 |
| [C15/Q9](../../drafts/info-process-engineer/c15/practice.ko.json#/questions/8) | questionConceptAnnotations | 대상별 인가 | 가상 인가 콜백의 정확한 bool True 계약과 truthy |
| [C15/Q10](../../drafts/info-process-engineer/c15/practice.ko.json#/questions/9) | questionConceptAnnotations | 입력 구문 검증 | 실패 응답과 의존성 호출 중단의 별도 관찰 |
| [C15/Q11](../../drafts/info-process-engineer/c15/practice.ko.json#/questions/10) | questionConceptAnnotations | 입력 구문 검증 | 추가 필드 거절과 신뢰된 주체의 별도 전달 |
| [C14/Q1](../../drafts/info-process-engineer/c14/practice.ko.json#/questions/0) | questionConceptAnnotations | 대상별 인가 | 로그인 확인과 문서별 소유·현재 배정 |
| [C14/Q2](../../drafts/info-process-engineer/c14/practice.ko.json#/questions/1) | questionConceptAnnotations | 대상별 인가 | 영구 링크 보유와 현재 자료별 배정 |
| [C14/Q3](../../drafts/info-process-engineer/c14/practice.ko.json#/questions/2) | questionConceptAnnotations | 소프트웨어 보안 설계 | 서버 읽기 대안과 사본·오래된 배정의 위험 |
| [C14/Q4](../../drafts/info-process-engineer/c14/practice.ko.json#/questions/3) | questionConceptAnnotations | 대상별 인가 | 철회 기능 명칭과 읽기·캐시·복제본 반영 시점 |
| [C14/Q6](../../drafts/info-process-engineer/c14/practice.ko.json#/questions/5) | questionConceptAnnotations | 소프트웨어 보안 설계 | 기존 설계 가정과 새 공유 경로의 위험·재검토 |
| [C15/Q1](../../drafts/info-process-engineer/c15/practice.ko.json#/questions/0) | questionConceptAnnotations | 입력 업무 규칙 검증 | 날짜 형식과 시작·종료의 업무 의미 관계 |
| [C15/Q2](../../drafts/info-process-engineer/c15/practice.ko.json#/questions/1) | questionConceptAnnotations | 입력 구문 검증 | 문자열 숫자와 정수만 허용하는 자료형 계약 |
| [C15/Q3](../../drafts/info-process-engineer/c15/practice.ko.json#/questions/2) | questionConceptAnnotations | 입력 업무 규칙 검증 | 종료가 늦어야 함과 같은 날짜의 경계 |
| [C15/Q4](../../drafts/info-process-engineer/c15/practice.ko.json#/questions/3) | questionConceptAnnotations | 입력 구문 검증 | 알 수 없는 필드의 거절과 조용한 무시 |
| [C15/Q5](../../drafts/info-process-engineer/c15/practice.ko.json#/questions/4) | questionConceptAnnotations | 입력값 검증 | 입력 검증 결과와 저장·인가의 수행 여부 |
| [C14/Q5](../../drafts/info-process-engineer/c14/practice.ko.json#/questions/4) | 범위 경계: 평가 개념·목표 강제 없음 | 소프트웨어 보안 설계 | 후속 확인 계획과 실제 제품 시험 결과 |
| [C15/Q6](../../drafts/info-process-engineer/c15/practice.ko.json#/questions/5) | 범위 경계: 평가 개념·목표 강제 없음 | 입력값 검증 | 파싱된 함수 입력 검사와 웹 요청 전체의 경계 |
| [C14/FC1](../../drafts/info-process-engineer/c14/lesson.ko.md#review-cards) | activityConceptAnnotations | 소프트웨어 보안 설계 | 자산·보안 요구·위험과 설계 결정 |
| [C14/FC2](../../drafts/info-process-engineer/c14/lesson.ko.md#review-cards) | activityConceptAnnotations | 소프트웨어 보안 설계 | 대안 선택의 이유·포기 조건·재검토 근거 |
| [C14/FC3](../../drafts/info-process-engineer/c14/lesson.ko.md#review-cards) | activityConceptAnnotations | 소프트웨어 보안 설계 | 선택한 설계 뒤 미처리·미확인 위험 |
| [C14/FC4](../../drafts/info-process-engineer/c14/lesson.ko.md#review-cards) | activityConceptAnnotations | 검증 근거의 범위 | 설계 가정·계획과 실제 집행 기록 |
| [C14/FC5](../../drafts/info-process-engineer/c14/lesson.ko.md#review-cards) | activityConceptAnnotations | 대상별 인가 | 인가 실패의 중단과 본문 호출 0회 |
| [C14/FC6](../../drafts/info-process-engineer/c14/lesson.ko.md#review-cards) | activityConceptAnnotations | 검증 근거의 범위 | 요청 사이 철회와 인가·조회의 원자성 |
| [C14/FC7](../../drafts/info-process-engineer/c14/lesson.ko.md#source-card-7) | activityConceptAnnotations | 검증 근거의 범위 | T17의 다음 요청 재확인과 동시 철회 |
| [C14/EX1](../../drafts/info-process-engineer/c14/practice.ko.json#/exercises/0) | activityConceptAnnotations | 소프트웨어 보안 설계 | 공유 링크 경로·기존 배정 요구·미정 정책·남은 위험 |
| [C14/EX2](../../drafts/info-process-engineer/c14/practice.ko.json#/exercises/1) | activityConceptAnnotations | 대상별 인가 | 입력·주체·인가·본문 접근의 실패 중단과 전제 |
| [C15/FC1](../../drafts/info-process-engineer/c15/lesson.ko.md#review-cards) | activityConceptAnnotations | 입력 구문 검증 | 자료형·형식과 업무 값·관계 조건 |
| [C15/FC2](../../drafts/info-process-engineer/c15/lesson.ko.md#review-cards) | activityConceptAnnotations | 입력값 검증 | 정해진 오류 반환·종료와 보정·부분 저장의 차이 |
| [C15/FC3](../../drafts/info-process-engineer/c15/lesson.ko.md#review-cards) | activityConceptAnnotations | 입력값 검증 | 검증 통과와 인가·질의·출력 방어의 범위 |
| [C15/FC4](../../drafts/info-process-engineer/c15/lesson.ko.md#review-cards) | activityConceptAnnotations | 입력값 검증 | 최소·최대·바깥 값·자료형·누락·관계의 경계 |
| [C15/FC5](../../drafts/info-process-engineer/c15/lesson.ko.md#review-cards) | activityConceptAnnotations | 대상별 인가 | 문서 ID 문법·존재와 대상별 권한 |
| [C15/FC6](../../drafts/info-process-engineer/c15/lesson.ko.md#review-cards) | activityConceptAnnotations | 검증 근거의 범위 | 순수 함수 코드와 미구현 HTTP 상태 매핑 |
| [C15/FC7](../../drafts/info-process-engineer/c15/lesson.ko.md#source-card-7) | activityConceptAnnotations | 입력 구문 검증 | 추가 learner_id 거절과 신뢰된 주체의 별도 전달 |
| [C15/EX1](../../drafts/info-process-engineer/c15/practice.ko.json#/exercises/0) | activityConceptAnnotations | 입력값 검증 | 날짜·좌석·필드 경계의 판정과 함수 밖 요청 제한 |
| [C15/EX2](../../drafts/info-process-engineer/c15/practice.ko.json#/exercises/1) | activityConceptAnnotations | 입력 구문 검증 | 문서 ID·의존성 타입·실패 호출·입력 보존과 실행 범위 |
| [C14/LO1](../../drafts/info-process-engineer/c14/module.json#/learningObjectives/0) | objectiveContentLinks | 소프트웨어 보안 설계 | 보호 자산·요구·위험과 읽기 경로의 설계 대응 |
| [C14/LO2](../../drafts/info-process-engineer/c14/module.json#/learningObjectives/1) | objectiveContentLinks | 소프트웨어 보안 설계 | 대안의 이유·가정·사본·정책 지연 등 남은 위험 |
| [C14/LO3](../../drafts/info-process-engineer/c14/module.json#/learningObjectives/2) | objectiveContentLinks | 소프트웨어 보안 설계 | 새 공유 경로와 기존 요구·우회 가능성의 재검토 |
| [C14/LO4](../../drafts/info-process-engineer/c14/module.json#/learningObjectives/3) | objectiveContentLinks | 대상별 인가 | 입력·주체·인가·본문 조회의 실패 중단과 검사 범위 |
| [C15/LO1](../../drafts/info-process-engineer/c15/module.json#/learningObjectives/0) | objectiveContentLinks | 입력값 검증 | 허용 자료형·형식과 날짜·좌석의 업무 관계 |
| [C15/LO2](../../drafts/info-process-engineer/c15/module.json#/learningObjectives/1) | objectiveContentLinks | 입력값 검증 | 누락·NULL·자료형·좌석·날짜 경계를 예상과 대조 |
| [C15/LO3](../../drafts/info-process-engineer/c15/module.json#/learningObjectives/2) | objectiveContentLinks | 입력값 검증 | 입력 검증과 인가·질의·출력·요청 전체 방어의 구분 |
| [C15/LO4](../../drafts/info-process-engineer/c15/module.json#/learningObjectives/3) | objectiveContentLinks | 입력 구문 검증 | 문서 ID·추가 필드·실패 호출과 신뢰된 주체의 별도 경계 |

## 실행 상태 표기 검토 — 2건 HOLD

아래 원문 상태 문자열을 보존하며 이번 실행 증거로 사용하지 않는다. 실제 원고의 잘못된 표제를 자동으로 정정하거나 성공으로 승격하지 않았다.

- C14/EX2: `NEW_SYNTHETIC_TRACE_EXECUTED_SEE_STRUCTURE_RECEIPT`. 원문의 공통 상태 문자열이 자료구조 기록을 가리킨다. 이 실습의 연결 근거와 범위로 구분하며 실행 완료로 사용하지 않는다.
- C15/EX2: `NEW_SYNTHETIC_TRACE_EXECUTED_SEE_STRUCTURE_RECEIPT`. 원문의 공통 상태 문자열이 자료구조 기록을 가리킨다. 이 실습의 연결 근거와 범위로 구분하며 실행 완료로 사용하지 않는다.

## 네 실습의 과거 근거와 현재 실행 구분

| 실습 | 참조의 의미 | 과거 근거 | 이번 실행 |
| --- | --- | --- | --- |
| C14/EX1 | 설계 판단·확인 계획. 공통 영수증 경로는 맥락 참고이며 이 실습의 실행 증거가 아님 | 설계 검증 계획 미실행 | NOT_RUN |
| C14/EX2 | 과거 함수 기록 참고·학습자 완료 관찰 없음 | [영수증 /documentFlow](../../drafts/info-process-engineer/c15/execution.receipt.json#/documentFlow) · 20사례/22호출 | NOT_RUN |
| C15/EX1 | 과거 함수 기록 참고·학습자 완료 관찰 없음 | [영수증 /booking](../../drafts/info-process-engineer/c15/execution.receipt.json#/booking) · 16사례/16호출 | NOT_RUN |
| C15/EX2 | 과거 함수 기록 참고·학습자 완료 관찰 없음 | [영수증 /documentFlow](../../drafts/info-process-engineer/c15/execution.receipt.json#/documentFlow) · 20사례/22호출 | NOT_RUN |

C14/EX2와 C15/EX2는 같은 documentFlow 기록을 참조한다. 고유 과거 호출은 예약16 + 공유 흐름22 = 38회이며 두 실습에 합산하지 않는다. 공유 CAP의18요청/6제약 거절은 이 영수증과 별개다.

기존 PASSED·실행 시각·기록·fixture·코드5개 해시를 읽고 대조한 것이며 함수를 재실행하지 않았다. 원래 harness 복구·실제 인증/HTTP/DB·동시 철회·학습자 수행·전문가 승인을 주장하지 않는다. 원천 실행 표기2건 HOLD는 그대로다.

## 외부 참조와 검증 범위

C14/C15 밖의 참조8개 중 문항5개는 이 대상 모듈에서 정의하지 않은 원천 참조로 남긴다. 나머지 문항1개·과거 기록 블록1개·CAP-EX1은 기존 공유 snapshot으로 연결한다. 새 모듈 문항이나 실습으로 중복 합산하지 않는다.

오개념은 가능한 오해의 편집 초안이며 실제 학습자 진단이 아니다. 지원 본문·과거 기록·UNIT_CONTEXT_ONLY를 구분한다. 전역 collection counts와 baselineBundleSha256은 원천 이력이며 이번 선택 범위의 검증 수나 전체 HTML 바이트 해시가 아니다.

기존 C02/C03 목표 차이9건과 여기의 실행 표기2건은 별도 HOLD다. 다른 후속 교재 컬렉션·문항의 전체 반영을 주장하지 않는다.

재현: 저장소 루트에서 `python3 scripts/security_annotation_review.py --check`. 기존 Checker·엄격한 JSON/경로/온톨로지/권리 검사를 재사용하고 선택 원천·89개 값·내용 해시·기존 위치와 결정적 JSON/Markdown을 대조한다. 원천 pin은 변경 감지 기준이며 독립 서명이나 사람 승인 증거가 아니다.

정식 콘텐츠 엔진은 module/practice/snapshot·공유 및 선언된 학습 안내 문서를 검사한다. 이 별도 검토 대장은 정식 runtime DTO나 새 JSON Schema 승인 대상이 아니라 읽기 전용 결속·재생성 검사 대상이다.

**전문가·저작권/허가·정식 온톨로지/공식 매핑·운영 공개 HOLD, rights UNKNOWN, publishable=false.** 새 runtime·learner evidence·canonical 관계·운영 DB/배포 쓰기는 없다.
