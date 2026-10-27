# 정보처리산업기사 학습 경로 제안 V2 — SQL과 OS 모형

2026-10-26 Asia/Seoul · 편집 독자/순서 제안 · 공식 목차·선수 관계·성취 판정 아님

| 경로 | 읽을 자료 | 활동과 경계 |
| --- | --- | --- |
| SQL | [테이블·키](drafts/info-process-industrial-engineer/tables-keys/lesson.ko.md) → [SELECT](drafts/info-process-industrial-engineer/tables-keys/select-reading/lesson.ko.md) → [기존 JOIN](reused/handbook-v47/sql-join/reader.ko.md) | 저장 규칙과 결과 행 단위·조건 위치를 구분 |
| OS 입문 | [프로그램·프로세스](drafts/info-process-industrial-engineer/process-basics/lesson.ko.md) | 파일과 실행 인스턴스, 상태 모형과 실제 자식 식별 관찰을 나눔 |
| OS 시간표 | [CPU 스케줄링](drafts/info-process-industrial-engineer/scheduling-basics/lesson.ko.md) · [정답·해설](drafts/info-process-industrial-engineer/scheduling-basics/answers.ko.md) | 가상 작업3묶음×FCFS/RR의6시간표에서 반환·대기·첫 실행을 계산 |

OS 시간표는 단일 CPU·입출력 없음·전환 비용0의 자체 교육 모형이다. RR의 구간 끝 도착/재삽입 규칙과 동률 규칙을 입력 전에 확인한다. 계산한 수치는 실제 OS 시간·커널 정책·응답 지연 측정값이 아니다. 한 지표의 개선을 모든 지표의 개선으로 읽지 않는다.

기존 C06 FIFO 자료구조와 CPU 선택 정책을 같은 개념으로 합치지 않는다. 실제 PID 관찰과 가상 작업 이름, 실제 응답 측정 경계와 가상 첫 CPU 선택도 구분한다. [문맥 후보4건](drafts/info-process-industrial-engineer/scheduling-basics/concept-connections.json)은 편집 제안이며 공식 동일성·계층 승인 관계가 아니다.

기존 [학습 경로](INFO_PROCESS_INDUSTRIAL_STUDY_PATH_20261026.md)와 [SQL 읽기 V3](INFO_PROCESS_INDUSTRIAL_READING_PATH_20261025_V3.md), V1–V5 콘텐츠·고정 기반5패키지·SELECT/JOIN/프로세스 원형·검증 기록을 보존한다. 새 스케줄링 보충38엔티티/125내부 관계와 문맥 후보4건을 별도 집계하며 새 과정 패키지나 과정 완성 증가로 세지 않는다.

공식 기준 판·세부 항목은 미확정이며 정보처리기사 공식 범위·배점·난도를 전용하지 않는다. 공식 매핑·전문가/권리 승인·공개 HOLD·rightsStatus=UNKNOWN·publishable=false. 제공 실행 기록은 작성 환경의 모형 대조이며 학습자 완료 기록이 아니다.
