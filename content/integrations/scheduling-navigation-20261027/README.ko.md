# 정보처리산업기사 온톨로지 탐색 후보 — CPU 스케줄링 연결

2026-10-27 Asia/Seoul · 편집 탐색 제안 · 전문가/의미 동일성/공식 범위/canonical/권리/운영 공개 HOLD

[통합 색인](index.json) · [의존성·범위](lineage.json) · [검증 기록](validation.json) · [의미 경계 검토](semantic-review.ko.md)

[기존 7패키지 안내](../seven-package-companions-20261026/README.ko.md)의 후속 읽기 진입점이다. 기존 안내와 원고는 그대로 보존한다. 새 단원은 여덟 번째 독립 패키지가 아니다.

| 범위 | 편집 집계 | 목표 경로 |
| --- | --- | --- |
| 기존 독립 패키지 7개 | 250엔티티 / 816관계 | 26개 보존 |
| SELECT 보충 | 37엔티티 / 111관계 | 별도 4개 |
| 프로세스 기초 보충 | 38엔티티 / 120관계 | 별도 4개 |
| CPU 스케줄링 보충 | 38엔티티 / 125관계 | 별도 4개 |
| JOIN / 워크북 | 기존 22ID / 새 그래프 ID 0 | 기존 참조 재사용 |

7과정(credential 6/program 1), 패키지 보유 과정 6, 전체 완성 0을 유지한다. 범위 내 고유 편집 ID는 346+38=384개다. 문맥 후보 4건은 125내부 관계와 별도이며 재집계·새 관계 생성이 없다.

권장 읽기: [프로세스 기초](../../drafts/info-process-industrial-engineer/process-basics/lesson.ko.md) → [CPU 스케줄링](../../drafts/info-process-industrial-engineer/scheduling-basics/lesson.ko.md) → [정답·해설](../../drafts/info-process-industrial-engineer/scheduling-basics/answers.ko.md). 편집 순서이며 prerequisiteOf·broader·sameAs 선언이 아니다. SQL 경로와 병렬이다.

| 스케줄링 개념 | 문항에서 참조하는 학습목표 | 본문 진입 |
| --- | --- | --- |
| C-INPUT 가상 작업과 시간 가정 | LO1, LO2, LO3 | [본문](../../drafts/info-process-industrial-engineer/scheduling-basics/lesson.ko.md#b1) |
| C-POLICY 선택 정책과 시간 할당량 | LO1, LO2, LO3, LO4 | [본문](../../drafts/info-process-industrial-engineer/scheduling-basics/lesson.ko.md#b2) |
| C-METRIC 반환·대기·첫 실행 시간 | LO1, LO2, LO3, LO4 | [본문](../../drafts/info-process-industrial-engineer/scheduling-basics/lesson.ko.md#b3) |
| C-SCOPE 정책 비교의 검증 범위 | LO2, LO3, LO4 | [본문](../../drafts/info-process-industrial-engineer/scheduling-basics/lesson.ko.md#b4) |

색인에는 각 개념의 원래 ID와 문항·본문·카드·실습 locator, 목표 ID, 문항의 해설 ID가 있다. 탐색의 역방향 조회는 저장된 관계의 방향을 바꾸지 않는다. 경로 존재를 목표 달성·학습자 성취로 판정하지 않는다.

프로세스의 실제 자식 PID·종료 관찰과 시간값 없는 상태 모형은 가상 작업·CPU 요구량·시간표와 다르다. 스케줄링 모형은 단일 CPU·입출력 없음·전환 비용0·가상 정수 시간이며 실제 커널/CPU/지연 측정이 아니다. RR의 구간 끝 도착/재삽입 규칙은 자체 교육 계약이다.

기존 문맥 후보의 방향은 스케줄링 개념 → 원래 목표/개념이다. C06 FIFO 목표와 CPU 정책, C01 가상 자료의 평균·p95·오류율 목표와 가상 첫 CPU 응답시간을 동일시하지 않는다. relatedEditorialContext는 보존한 편집 참조이며 canonical related로 변환하지 않는다.

기존 schema·검증기·원형·실행 receipt·과거 결과를 수정하지 않는다. 원형 1230파일의 Git blob SHA·SHA-256을 고정한다. 새 탐색 검증은 읽기 전용이며 교육 모형을 실행하지 않는다. 실제 재실행 범위와 미실행은 validation.json에 기록한다.

canonical/학습 evidence 쓰기 0, officialMappings=[], 검토자/판정 null, publishable=false. RDF/SHACL의 운영 shapes는 고정 입력에 없으며 JSON 검사를 SHACL PASS로 부르지 않는다.
