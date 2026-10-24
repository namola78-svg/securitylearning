# C09-B 집필·검토 인계

2026-10-24 / Asia/Seoul · Codex AI

기존 모듈 `editorial:20261024:query-execution-measurement:1`와 편집 ID `editorial:lesson:1a7261ba-35f9-5853-88fe-d3c4945636f8`를 보존한다. 원고 개정 draft-2와 후보 정의 draft-2는 별개 축이다.

기존 6문항·4카드·실습 1개와 합성 계획/SQL을 재사용했다. 빈 관찰 양식만 저장소 편집의 보조 자료로 추가했다.

## 신원·범위

| 후보 | 판·모드 | PDF 물리 위치 | 유지 상태 |
| --- | --- | --- | --- |
| M09 | 2026 필기 | 3쪽 | PROPOSED / UNRESOLVED |

선택 엔티티의 원문 JSON·의미 해시·포인터를 source.snapshot.json에 고정했다. 원본 Library HTML·ZIP의 바이트 동일성 검증이나 정식 schema 검증을 의미하지 않는다. 원본 파일은 수정하지 않았다.

## 실행 근거

C09-A의 sample_items 합성 계획(예상 6행), C09-B의 반복 노드 합성 값(3행×4회), C09-B 독립 SQL의 임시 자료 5행은 서로 다른 예제다. 하나의 실제 실행 결과로 합치지 않는다.

PostgreSQL 18 문서의 추정 비용/행 수, 반복 노드 평균과 loops, ANALYZE 실행과 계측·네트워크 범위의 관련 절을 읽었다. 실제 parser·서버·DB·측정·ROLLBACK은 실행하지 않았다. 합성 계산 확인을 DB 검증으로 승격하지 않는다.

## 남은 검토

| 검토 | 남은 확인 | 현재 |
| --- | --- | --- |
| 교육 | 예제의 독립성·평균/포함 비용·답안·배점·난이도 | 전문가 미지정 / HOLD |
| 실제 실행 | 독립 PostgreSQL 18 환경의 SQL·버전·자료·조건·실제 계획·로그 결속 | NOT_RUN / HOLD |
| 권리 | 각 자산의 주체·허가·허용 행위·지역·기간·검토자·증거 | UNKNOWN / HOLD |
| 정식 온톨로지 | 후보 정의·관계·공식 연결의 권한 있는 검토 | HOLD |
| 운영 공개 | 교육·권리·대상 이용자·서버 gate | publishable=false / HOLD |

앱/API/DB/검색/학습 evidence에 연결하지 않았다. [배치 인계](../../../QUERY_ANALYSIS_AUTHORING_REVIEW.md)에 소스 보존과 검증 범위를 기록한다.
