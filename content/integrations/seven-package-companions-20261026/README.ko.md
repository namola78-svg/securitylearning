# 7패키지와 보충 자료 통합 읽기

2026-10-26 Asia/Seoul · #129 보존 + #126/#127/#128 연결 · 공개 HOLD

[기존 통합 안내](../six-package-sql-20261026/README.ko.md) · [현재 색인](index.json) · [누적 비교](lineage.json) · [이번 검증](validation.json)

7개 과정 중6개 과정에7개 독립 패키지가 있다. SW는 TA07/TD07 두 패키지이며 program이다. 정보처리기사의17개 후보 모듈과 전체 완성 과정0을 유지한다.

| 자료 | 편집 집계 | 목표 처리 |
| --- | --- | --- |
| 7패키지 | 250엔티티 / 816내부 관계 | 기존24 + TD07 2 = 26경로 |
| SELECT 보충 | 37엔티티 / 111관계 | 별도4경로 |
| 프로세스 기초 보충 | 38엔티티 / 120관계 | 별도4경로 |
| JOIN 재사용 | 22기존 ID / 33선언 참조 | 원래2목표 참조 |
| TA07 보고서 워크북 | 새 그래프 ID 0 | 기존3목표/실습 재사용 |

SQL 읽기 순서는 [테이블·키](../../drafts/info-process-industrial-engineer/tables-keys/lesson.ko.md) → [SELECT](../../drafts/info-process-industrial-engineer/tables-keys/select-reading/lesson.ko.md) → [JOIN](../../reused/handbook-v47/sql-join/reader.ko.md)이다. [프로세스 기초](../../drafts/info-process-industrial-engineer/process-basics/lesson.ko.md)는 병렬 보충 자료이며 SQL의 공식 선수/후속 관계가 아니다.

SW는 [TA07](../../drafts/sw-weakness/object-authorization/lesson.ko.md)의 인증/객체 인가를 읽고 [빈 보고서/편집 예시](../../drafts/sw-weakness/object-authorization/report-workbook/workbook.ko.md)를 사용할 수 있다. [TD07](../../drafts/sw-weakness/upload-metadata/lesson.ko.md)은 메타데이터 계약을 다룬다. 메타데이터 허용을 파일 내용 안전이나 업로드 인가로 바꾸지 않는다. TA07 read 인가를 업로드 인가에 전용하지 않는다.

워크북의 답안/관찰/점수는 미기록·NOT_OBSERVED다. 완성 예시는 학습자 실행이나 성취가 아니다. 프로세스 실습의 실제 자식 PID/종료 관찰과 자체 상태 모형을 구분하며, 실제 커널 상태나 스케줄러 관찰을 주장하지 않는다.

SQL 경계10건과 OS 문맥4건은 별도 PROPOSED 참조 집합이다. 목표/개념 종류·단원/과정 문맥을 보존한다. S-EVIDENCE-SCOPE 재사용1건을 한 번만 세어 해당 범위의 고유 편집 ID는346개다. 저장소 전체 자산 수나 승인 개념 수가 아니다. 새 통합의 신규 원고·문항·의미 후보·학습자 성취 기록은0이다.

기존 V6/V7/PR129 색인·schema·lock·검증기·원형·과거 결과1179파일을 보존한다. 이번 결합 검사와 과거775회귀 결과는 구분한다. 미실행 원격/제품 검사는 PASS로 표시하지 않는다.

canonical/학습 evidence 쓰기0·officialMappings=[]·검토자/판정 null·의미/공식 범위/전문가/권리 확인/공개 HOLD·publishable=false.
