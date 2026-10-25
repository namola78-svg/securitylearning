# 정보처리산업기사 읽기 제안 V3 — 저장 규칙과 조회 결과 연결

2026-10-25 Asia/Seoul · 편집 학습 순서 제안 · 공식 목차·선수 관계·성취 판정 아님

1. [테이블·키](drafts/info-process-industrial-engineer/tables-keys/lesson.ko.md): 장비 한 대와 회차별 점검 한 건을 나누고, 허용할 저장 상태의 식별·참조 규칙을 읽는다.
2. [SELECT 보충](drafts/info-process-industrial-engineer/tables-keys/select-reading/lesson.ko.md): 같은 점검 자료에서 보여 줄 열·포함할 행·정렬 순서를 나눈다.
3. [기존 JOIN 읽기](reused/handbook-v47/sql-join/reader.ko.md): 과정·수강이라는 별도 합성 표에서 결합 결과의 행 단위와 ON/WHERE·COUNT·EXISTS를 비교한다. 기존6문항은 재사용이며 신규 문항 집필이 아니다.

학습할 때는 같은 낱말보다 각 설명의 전제를 먼저 확인한다. 다음 표의 ‘함께 읽을 곳’은 개념 차이를 확인하기 위한 안내다.

| 연결해서 읽기 | 확인할 구분 | 함께 읽을 곳 |
| --- | --- | --- |
| 식별과 정렬 | 키는 허용 상태의 유일성 규칙이고, 정렬은 반환 행을 나열하는 기준이다. 같은 열을 사용해도 역할이 다르다. | 테이블 B2/B3 → SELECT B3/S5 |
| 열 선택과 행 반복 | 출력 열을 줄이는 것과 결과 중복 제거는 다른 활동이다. 한 과정 ID가 여러 결합 행에 보인다고 부모 기본키가 중복된 것은 아니다. | SELECT B1/S1 → JOIN J01 |
| 저장 제약과 결과 NULL | 원본 식별자 NOT NULL과 외부 결합의 미매칭 결과 NULL을 구분한다. | 테이블 B4 → JOIN J02/J05 |
| 조건의 전제 | 단일 표 NOT NULL 열의 괄호 예제와 외부 결합의 ON/WHERE·미매칭 NULL 예제는 전제가 다르다. | SELECT S3/S4 → JOIN J02/J03/J04 |
| 세는 대상 | 결합 결과 행·매칭한 식별자·값이 있는 reviewer를 각각 세고, 집계값을 명령의 처리 행 수나 업무 완료로 바꾸지 않는다. | JOIN J05 → 개념 검토 R09 |

장비 코드와 과정 ID는 각각 별도 가상 사례의 표식이다. 두 표식으로 실제 기관·개인·장비를 연결하지 않는다. 원래 학습목표·정답·해설은 각 자료에서 읽으며 이 표를 새 문제나 승인된 온톨로지 관계로 집계하지 않는다.

[양쪽 원형 정의와 연결 근거10건](reviews/industrial-three-reading-concepts-20261025/handoff.ko.md)에서 공통 핵심 후보2건, 사례 적용1건, 과정 맥락1건, 구분 필요5건, 검증 범위 지원1건을 확인할 수 있다. 해당 검토표는 편집자용이며 자동 개념 병합이나 전문가 판정이 아니다.

기존 [읽기 제안 V2](INFO_PROCESS_INDUSTRIAL_READING_PATH_20261025_V2.md), V1–V5 콘텐츠 현황, 5패키지 및 SELECT/JOIN 원형과 검증 기록을 보존한다. JOIN의 단원 소속 차이6건·원본 fixture 바이트 동일성은 미확정/HOLD다. 표시 자료 재구성 결과와 실제 원본 파일 재실행·학습자 관찰을 구분한다.

정보처리산업기사 공식 기준 판·세부 항목은 미확정이며 정보처리기사의 공식 출제범위를 전용하지 않는다. 공식 매핑·전문가/권리 승인·공개 HOLD·rightsStatus=UNKNOWN·publishable=false.
