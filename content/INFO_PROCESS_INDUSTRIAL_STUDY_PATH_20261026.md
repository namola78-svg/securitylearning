# 정보처리산업기사 학습 경로 제안 — SQL 읽기와 OS 기초

2026-10-26 Asia/Seoul · 편집 독자/순서 제안 · 공식 목차·출제 범위·선수 관계 아님

| 경로 | 현재 읽을 자료 | 학습 활동 |
| --- | --- | --- |
| SQL 기초 | [테이블·키](drafts/info-process-industrial-engineer/tables-keys/lesson.ko.md) → [SELECT](drafts/info-process-industrial-engineer/tables-keys/select-reading/lesson.ko.md) → [기존 JOIN](reused/handbook-v47/sql-join/reader.ko.md) | 저장 규칙, 조회 결과, 결합의 행 단위를 구분 |
| OS 기초 | [프로그램과 프로세스](drafts/info-process-industrial-engineer/process-basics/lesson.ko.md) · [정답·해설](drafts/info-process-industrial-engineer/process-basics/answers.ko.md) | 코드 파일/실행 인스턴스, 상태 모형, 두 자식의 PID·종료 관찰을 구분 |
| 개념 비교 | [SQL 개념 경계10건](reviews/industrial-three-reading-concepts-20261025/handoff.ko.md) · [OS 문맥 후보4건](drafts/info-process-industrial-engineer/process-basics/concept-connections.json) | 공통 관점과 같은 개념으로 합칠 수 없는 전제를 나란히 읽기 |

OS 보충은 SQL을 먼저 끝내야 한다는 관계가 아니다. 같은 ‘식별’이라도 장비 키와 현재 PID는 범위가 다르고, 준비 상태 모형으로 실제 OS가 FIFO를 사용한다고 말할 수 없다. 프로그램/프로세스 단원에서 실제로 관찰한 것은 자신이 만든 자식 두 개의 식별·종료 계약이며, 세 상태 사건열은 자체 모형이다.

기존 [SQL 읽기 V3](INFO_PROCESS_INDUSTRIAL_READING_PATH_20261025_V3.md), V1–V5 콘텐츠와 기존5패키지/196엔티티/607관계, SELECT37엔티티/111관계, JOIN22원래 ID/33선언참조는 보존한다. OS 보충38엔티티/120관계와 문맥 후보4건은 별도 집계한다. 신규 과정 패키지나 전체 과정 완성으로 계산하지 않는다.

공식 기준 판·세부 항목은 미확정이다. 정보처리기사의 공식 출제범위·난도·배점·선수 관계를 가져오지 않는다. 관계 PROPOSED·공식 매핑/전문가/권리 승인/공개 HOLD·rightsStatus=UNKNOWN·publishable=false. 제공 실행 기록은 작성 환경의 관찰이며 학습자 완료 기록이 아니다.
