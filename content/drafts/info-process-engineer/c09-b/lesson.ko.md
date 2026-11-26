# 쿼리 실행 성능 측정

실행 조건·관측값·주장 범위를 함께 남기기

모듈 `editorial:20261024:query-execution-measurement:1` / 원고 개정 draft-2 / 후보 C09-B 정의 draft-2 / ko-KR

정보처리기사 집필 맥락 · 전문가 검토 HOLD · 권리 UNKNOWN/확인 HOLD · 정식 온톨로지·매핑 승인 HOLD · 운영 공개 HOLD

기존 원고와 통합 교재의 독자 집필 콘텐츠를 재사용했다. 실제 DB 실행·최적화 성공을 보고하는 문서가 아니다.

<a id="objectives"></a>
## 학습목표

- LO1: 실측에 필요한 쿼리·자료·환경·도구 조건을 기록한다.
- LO2: 추정 행 수와 실제 행 수·반복 횟수를 구분한다.
- LO3: 한 노드의 통계를 전체 응답 시간·개선 성공과 구분한다.

<a id="concept"></a>
## 개념 설명

### 실행 통계는 실제 실행을 동반한다

PostgreSQL EXPLAIN의 ANALYZE 옵션은 문장을 실제로 실행한다. 이 단원의 독립 실습은 SELECT만 관찰하도록 구성했다. 로컬에 PostgreSQL이 없어 아래 SQL 실행과 시간 측정은 하지 않았다.

### 조건을 빼면 숫자를 잘못 비교할 수 있다

쿼리·인자·데이터 버전·DBMS 버전·설정과 캐시·동시 작업 등 관찰 조건을 함께 기록한다. 실제로 기록하지 않은 조건은 미확인으로 둔다. 아래 3행·4회·0.025ms는 해석 연습을 위한 자체 합성 값이며 측정 증거가 아니다.

### 반복 노드의 평균과 전체를 구분한다

PostgreSQL의 반복 노드에서 actual rows와 노드 시간은 실행당 평균으로 표시된다. 합성 예의 rows=3, loops=4는 합계 12행에 해당한다. 평균 총시간 0.025ms에 4를 곱하면 그 노드의 누적 시간 0.100ms로 읽는다. 상하위 포함 시간이나 네트워크 전체 응답 시간으로 다시 합산하지 않는다.

### 관찰과 최적화 판정을 구분한다

추정 행 수와 실제 행 수가 다른지는 추가 조사 질문이 된다. 측정 도구 자체의 계측 비용과 클라이언트 전달 범위도 고려해야 한다. 한 번의 기록이 더 작다고 일반적인 속도 우월성·부하 처리량·통계적 개선 성공을 확정하지 않는다.

<a id="example"></a>
## 사례와 판단 범위

### 자체 합성 하위 노드 자료 — 실측 아님

| 필드 | 연습 값 | 해석 |
| --- | --- | --- |
| estimated rows | 2 | 실행당 예상 출력 |
| actual rows | 3 | 실행당 평균 실제 출력이라는 가정 |
| loops | 4 | 실행 횟수 |
| actual total time | 0.025ms | 실행당 평균 총시간이라는 가정 |
| 합계 출력·누적 시간 | 12행 / 0.100ms | 합성 자료의 산술 해석. 전체 쿼리 지연 아님 |

### 실행 후 채울 관찰 대장

| 기록할 항목 | 이번 자료의 상태 |
| --- | --- |
| DBMS 버전·환경 | PostgreSQL 18용 SQL 초안. 실제 서버 미실행 |
| 쿼리·데이터 | 아래 독립 실습 SQL |
| 인자·설정·동시 작업·캐시 조건 | 실제 관찰 전이므로 미확인 |
| 실제 계획·행 수·시간·반복 횟수 | 실행 로그 없음. 합성 수치와 구분 |
| 해석·다음 질문 | 추정-실제 차이와 조건을 확인하되 개선 성공은 미판정 |

### 독립된 예제 세 가지

C09-A의 sample_items 합성 계획(예상 6행), C09-B의 반복 노드 합성 값(3행×4회), C09-B 독립 SQL의 임시 자료 5행은 서로 다른 예제다. 하나의 실제 실행 결과로 합치지 않는다.

반복 노드 합성 예에서는 3과 0.025를 정확한 실행당 평균으로 주었다고 가정해 산술한다. 실제 출력의 값은 표시 정밀도·관찰 범위·반복별 조건을 확인해야 한다. 합성 누적 시간은 전체 쿼리 지연·클라이언트 응답 시간의 측정값이 아니다.

## 독립 실습 SQL — 실행 미검증

[example.sql](example.sql)는 아래 원문의 마지막 개행만 더한 파일이다.

```sql
-- PostgreSQL 18 / 독립 실습 DB용 초안
-- 이번 환경에서는 실행하지 않았다. 계획·시간은 실행 후 직접 기록한다.
BEGIN;

CREATE TEMP TABLE sl_query_demo_20261024 (
    item_id integer,
    group_id integer
);
INSERT INTO sl_query_demo_20261024 VALUES
    (1, 2), (2, 1), (3, 2), (4, 2), (5, 3);

EXPLAIN
SELECT item_id
  FROM sl_query_demo_20261024
 WHERE group_id = 2
 ORDER BY item_id;

EXPLAIN (ANALYZE, BUFFERS)
SELECT item_id
  FROM sl_query_demo_20261024
 WHERE group_id = 2
 ORDER BY item_id;

ROLLBACK;
```

- 임시 테이블 생성 권한이 있는 별도 실습 DB를 전제로 한다. 실제 서비스 DB에 연결하지 않았다.
- 입력 값의 group_id=2에 해당하는 item_id는 1·3·4다. 실제 계획의 비용·시간·노드 형태는 미리 고정하지 않는다.
- 이 SQL에는 데이터를 변경하는 문장에 대한 EXPLAIN ANALYZE를 넣지 않았다.

### 계획 출력과 SELECT 결과를 구분하기

이 SQL의 EXPLAIN 두 문장은 계획을 출력한다. ANALYZE는 안의 SELECT를 실행하지만 그 SELECT의 결과 행을 일반 SELECT처럼 클라이언트에 돌려주는 관찰과는 다르다. 주어진 임시 자료에서 조건에 맞는 item_id를 종이 위에서 골라 정렬하면 1·3·4다. 이것을 실제 반환 로그로 표시하지 않는다. 합성 12행이나 A의 예상 6행과 같은 실행에서 나온 값도 아니다.

### 실제 관찰 대장은 비워 둔다

[observation-template.json](observation-template.json)은 실제 버전·환경·자료·조건·계획 출력·시간·버퍼·오류·트랜잭션 결과를 모두 null로 둔다. 합성 숫자를 이 칸에 복사하지 않는다. 실제 실행한 경우에만 원문 SQL과 로그를 결속해 별도 관찰 기록으로 작성한다.

현재 PATH에 psql·initdb·postgres·docker가 없어 실행하지 않았다. 실제 계획 형태·비용·시간·버퍼·loops·ROLLBACK 결과도 관측하지 않았다. 파일은 앱 migration·자동 실행·운영 DB 접속에 연결하지 않았다.

## 혼동하기 쉬운 점

- EXPLAIN ANALYZE가 실행 없이 추정만 한다고 보기.
- actual rows와 loops의 관계를 놓치기.
- 노드 누적 시간을 전체 사용자 응답 시간과 동일시하기.
- 단일 측정의 차이를 최적화 성공 증명으로 기록하기.

<a id="review-cards"></a>
## 복습 카드

| 카드 | 앞면 | 뒷면 |
| --- | --- | --- |
| FC1 | 실측 숫자와 함께 남길 것? | 쿼리·자료·버전·환경·설정·관찰 조건. |
| FC2 | 반복 노드의 actual rows와 loops? | 실행당 평균과 실행 횟수를 나누어 읽는다. |
| FC3 | 계획 분석과 실행 측정의 차이? | 추정 처리 경로 해석과 실제 실행 통계 관찰의 차이. |
| FC4 | 합성 자료의 사용 범위? | 해석 연습이며 실제 DB 성능 증거가 아니다. |

<a id="practice"></a>
## 연습과 실습

[practice.ko.json](practice.ko.json)의 6문항과 EX1을 풀고 [answers.ko.md](answers.ko.md)로 근거를 비교한다. 범위 경계 문항에는 목표를 억지로 부여하지 않고 기존 AI 편집 연결 상태를 유지했다. 배점은 문항 12점·실습 6점의 제안이며 합격선·자동 채점·학습 evidence 쓰기는 없다.

[짝 모듈](../c09-a/lesson.ko.md)을 비교해 추정 계획 해석과 실제 실행 통계 관찰을 나누어 읽을 수 있다. 읽기 권고는 canonical 관계 승인이 아니다.

<a id="ontology"></a>
## 온톨로지와 출제기준 참조

| 후보 | 판·모드 | PDF 물리 위치 | 유지 상태 |
| --- | --- | --- | --- |
| M09 | 2026 필기 | 3쪽 | PROPOSED / UNRESOLVED |

두 후보의 정의·범위와 M09 상태는 PR31 고정 기록에서 읽었다. 공식 PDF는 재취득·재해시·본문 대조하지 않았다. M09의 원천 위치는 후보 연결의 승인이 아니며 C09-A로 자동 복제하지 않는다.

### 원고의 경계

처리량·부하 시험 방법 전체, 반복 측정의 통계 설계, 측정만으로 최적화 성공을 단정하는 범위는 제외한다.

<a id="sources"></a>
## 원천 사실과 독자 집필의 구분

PostgreSQL 18 공식 문서의 관련 절은 기술 참고로 읽었다. 수치·계획·표·문항·정답은 기존 독자 집필 합성 자료다. 공식 문서의 실행 출력·문장·기출문제를 복제하지 않았다. 출제범위·교육 정확성·권리 승인과도 구분한다.

- [PostgreSQL 18 — Using EXPLAIN](https://www.postgresql.org/docs/18/using-explain.html), §14.1.1 estimated costs/rows; §14.1.2 actual time/rows/loops / 관련 절 확인 2026-10-24.
- [PostgreSQL 18 — EXPLAIN command](https://www.postgresql.org/docs/18/sql-explain.html), ANALYZE, TIMING, SUMMARY; execution and instrumentation caveats / 관련 절 확인 2026-10-24.

선택한 원본 엔티티는 [source.snapshot.json](source.snapshot.json)에 고정했다. [module.json](module.json)에 의미 해시·후보 binding·개별 권리를, [AUTHORING_REVIEW.md](AUTHORING_REVIEW.md)에 남은 검토를 기록했다.
