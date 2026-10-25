# 6패키지 + SQL 읽기 통합 후보

2026-10-26 Asia/Seoul · PR #123과 #125 고정 HEAD의 별도 통합 후보 · 공개 HOLD

[6패키지 기존 탐색](../../bridges/handbook-v47/PACKAGES_V6.ko.md) · [24개 목표 경로와 통합 색인](index.json) · [누적 변경·의존성](lineage.json) · [검증 기록](validation.json)

6패키지의 226개 편집 엔티티·726개 내부 관계·24개 학습목표 경로를 그대로 보존했다. 테이블·키의 5개 목표는 이미 그 24개에 포함된다. SELECT 보충 37엔티티·111관계·4목표 경로, JOIN 22개 기존 ID·33개 선언 참조·2개 원래 목표 참조와 경계 후보10건은 별도 집계다. 24+4+2를 30개 완성 패키지 경로로 표시하지 않는다. 신규 원고·문항·개념 정의·의미 후보 집필은0이다.

## SQL 읽는 순서

| 순서 | 읽기 | 목표 처리 |
| --- | --- | --- |
| 1 | [테이블·키](../../drafts/info-process-industrial-engineer/tables-keys/lesson.ko.md) | 기존24개 중5개, 중복 합산 없음 |
| 2 | [SELECT 보충](../../drafts/info-process-industrial-engineer/tables-keys/select-reading/lesson.ko.md) | 보충4개 경로, 패키지 수 증가 없음 |
| 3 | [기존 JOIN 읽기](../../reused/handbook-v47/sql-join/reader.ko.md) | 기존2개 목표 참조, 완전한 패키지 경로로 간주하지 않음 |

이는 편집 읽기 순서 제안이며 공식 선수 관계나 출제범위 승인이 아니다. 정보처리산업기사 대상 안내는 EDITORIAL_AUDIENCE_ONLY/COMPANION 제안이다. JOIN 원형에는 새 과정 소속을 부여하지 않았다.

## 개념 경계10건

[양쪽 원형 정의·근거·유지할 구분](../../reviews/industrial-three-reading-concepts-20261025/handoff.ko.md) · [학습자용 읽기 V3](../../INFO_PROCESS_INDUSTRIAL_READING_PATH_20261025_V3.md)

| 후보 | 분류 | 원형 종류 |
| --- | --- | --- |
| R01 | SHARED_CORE_CANDIDATE | concept → concept |
| R02 | SHARED_CORE_CANDIDATE | concept → concept |
| R03 | NARROWER_APPLICATION_CANDIDATE | concept → concept |
| R04 | DIFFERENT_COURSE_CONTEXT | concept → concept |
| R05 | DISTINCTION_REQUIRED | concept → concept |
| R06 | DISTINCTION_REQUIRED | concept → concept |
| R07 | DISTINCTION_REQUIRED | concept → concept |
| R08 | DISTINCTION_REQUIRED | concept → concept |
| R09 | DISTINCTION_REQUIRED | concept → concept |
| R10 | CROSS_CUTTING_EVIDENCE_CANDIDATE | objective → concept |

공통 핵심2·사례 적용1·과정 맥락1·구분 필요5·검증 범위 지원1이다. R10은 목표→개념이며 개념 동일성 후보로 집계하지 않는다. 모두 기존 PROPOSED 후보를 참조한다. R09의 SJQ04→S-DB-ROWCOUNT 원래 포인터·질문·답·해설을 보존하며 COUNT 집계와 처리/영향 행 수를 자동 통합하지 않는다.

## ID 재사용과 소속 경계

`S-EVIDENCE-SCOPE`는 SW TA07과 JOIN이 공유하는 기존 편집 ID/정의다. 226+37+22의 범위에서 한 번 중복되므로 고유 정의 ID는284개다. 이는 해당 세 집합만의 합집합이며 저장소 전체 고유 자산 수가 아니다. 검토표 sourceRecords·후보 참조를 새 정의로 재집계하지 않는다. SW 패키지의 독자 문맥과 JOIN 원래 단원 문맥을 구별하고 과정 소속을 전파하지 않는다.

## 검증과 미확정 사항

공통 조상 6d436e3부터 #123은 #121→#123의34개 추가, #125는 #119→#122→#125의68개 추가다. 누적 변경 경로 교집합0·변경/삭제0, 양쪽 원형1080개 파일의 바이트를 보존한다. 기존 schema/catalogue/lock/검증기와 입력 핀·과거 결과는 수정하지 않았다. 기존 V5의5패키지/196엔티티/607관계는 그 시점의 고정 집계이며 V6/통합 집계와 구분한다.

JOIN 원고/문항의 단원 차이6건, 원본 fixture 바이트 미확보, 표시 SQL SHA와 선언값0/6일치를 HOLD로 보존했다. TA07 원본 NOT_RUN·동시 철회/캐시 NOT_RUN도 유지한다. 새 통합 검증과 이번에 다시 실행한 보존 회귀 결과는 validation.json/로그에 기록하며 이전 PR의 PASS와 구별한다. 원격 CI는 별도 관찰한다. 미실행 검사를 PASS로 표시하지 않는다.

재현: `python scripts/six_package_sql_integration.py` 및 `python -m unittest discover -s tests -p test_six_package_sql_integration.py -v`.

canonical/학습 evidence 쓰기0·semanticEquivalenceApproved=false·officialMappings=[]·검토자/판정 null·공식 매핑/전문가/권리 확인/공개 HOLD·rightsStatus=UNKNOWN·publishable=false. 운영 DB·main 병합·배포·콘텐츠 공개는 수행하지 않는다.
