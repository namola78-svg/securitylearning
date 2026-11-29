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


---

## draft-3 보완 — 2026-10-25

위 본문은 draft-2의 원문이다. 이전 시점·문항 수·배점·실행 표기는 당시 기록으로 보존했다. 기존 문제·실습·루브릭·출처·계획/SQL/관찰 대장은 유지하고 아래 추가분과 현재 메타데이터를 함께 읽는다.

### 추가 목표 LO4

포함된 노드 시간·버퍼와 반복 자료의 요약값을 중복 계산하지 않고 관찰 범위와 개선 주장의 한계를 기록한다.

다음 P1–P3는 직접 정한 합성 자료다. 표의 실제/actual 항목명도 실측 결과가 아니라 교육용 가정값이다. 원래의 sample_items 계획·이전 반복 노드 값·SQL 예제와 서로 다른 자료이므로 하나의 실제 실행 결과로 합치지 않는다.

<a id="source-block-9"></a>

### 평균 시간의 누적과 상위 포함 시간을 나눈다

P3의 합성 평균 총시간 0.150ms에 loops 3을 곱하면 0.450ms다. 이 값은 해당 내부 노드의 누적 시간 해석이다. P1의 0.800ms는 하위 작업을 포함한 상위 노드 시간으로 주어졌다. 따라서 0.800+0.200+0.450=1.450ms를 전체 지연으로 쓰지 않는다.

노드 시간은 전체 사용자 응답과도 다르다. PostgreSQL 문서는 계측 오버헤드와 클라이언트 전송 범위의 차이를 설명한다. 이번 자료는 시간 계측을 실행하지 않았고 SQL·서버·브라우저 응답을 관찰하지 않았다.

원고 ID: `editorial:block:98343a28-af0b-5e00-92a9-dc3dc08ae59a`. 참고: `editorial:reference:b60095e2-6dbd-5b43-907e-635a2f0f0e43`.

<a id="source-block-10"></a>

### 자체 합성 버퍼 집계: 이 표에서는 이미 누적된 값

| 노드 | shared hit | shared read | 해석 |
| --- | --- | --- | --- |
| P1 | 18 | 3 | 상위에 하위 활동이 포함됨 |
| P2 | 6 | 1 | 외부 스캔 집계 |
| P3 | 12 | 2 | 내부 반복을 포함한 합성 집계 |
| 피할 합산 | 36 | 6 | P1까지 자식과 다시 더하면 중복 |

자체 작성 교육용 자료. 각 행의 반환값과 남은 상태를 함께 확인한다.

원고 ID: `editorial:block:f8d64891-0cf4-5e2c-981a-0610bfb730e0`. 참고: 독자 합성 사례.

<a id="source-block-11"></a>

### 반복 자료: 중앙값이 작아진 것과 개선 검증은 다르다

다음 A·B 자료도 직접 정한 합성 지연시간이다. A를 정렬하면 8·9·10·11·12, B는 7·8·9·10·11이므로 중앙값은 10ms와 9ms다. A 중앙값을 기준으로 (10−9)÷10×100=10% 감소라는 산술 표현은 가능하다.

이 계산은 실제 시스템의 개선 성공·통계적 유의성·모든 인자의 우월성을 입증하지 않는다. 값이 합성 자료인 데다 환경·자료·실행 순서·캐시·동시 부하·결과의 동등성을 관찰하지 않았다. 쿼리 결과 행 수가 같아도 내용이 같은지까지 자동으로 보장되지는 않는다.

원고 ID: `editorial:block:271b91da-a900-52c3-be51-fbc3b219857c`. 참고: 독자 합성 사례.

<a id="source-block-12"></a>

### 자체 합성 반복 값: 실제 측정 아님

| 회차 | A 값(ms) | B 값(ms) |
| --- | --- | --- |
| 1 | 8 | 7 |
| 2 | 10 | 8 |
| 3 | 9 | 9 |
| 4 | 11 | 10 |
| 5 | 12 | 11 |
| 중앙값 | 10 | 9 |
| 중앙값 기준 감소율 | 기준 | 10% (합성 산술) |

자체 작성 교육용 자료. 각 행의 반환값과 남은 상태를 함께 확인한다.

원고 ID: `editorial:block:591df321-b037-5957-a025-8748b03ee0eb`. 참고: 독자 합성 사례.

<a id="source-block-13"></a>

### 버퍼·실행 옵션·미실행 표기를 관찰 범위에 맞춘다

BUFFERS의 hit·read는 시간값이 아니다. 상위 버퍼 수에는 하위 사용량이 포함되므로 모든 노드의 수를 전체 사용량처럼 합하지 않는다. 이 합성 표의 18=6+12 관계를 실제 모든 노드의 필수 등식으로 일반화하지 않는다. 같은 블록의 반복 접근을 포함할 수 있는 집계와 고유 블록 수·실제 I/O 지연을 구분해 확인한다.

EXPLAIN의 ANALYZE 옵션은 문장을 실제로 실행한다. 이것을 단순 계획 보기와 혼동하지 않는다. 실제 관찰을 한다면 먼저 실행할 문장과 환경·범위를 정해야 한다. 이번에는 명령을 실행하지 않고 공식 문서의 의미와 합성 산술만 점검했다.

별도 P0의 loops=0·시간 없음은 0ms 측정 표본이 아니다. 미실행 값을 0으로 넣으면 반복 지연시간 요약을 왜곡할 수 있다. 실제 출력의 표현·반올림·미실행 표기를 원문과 함께 보존하고 병렬 계획 등 이 예제 밖의 상황은 따로 읽는다.

원고 ID: `editorial:block:b5ec8781-caf0-5cc0-b131-7320e373092f`. 참고: `editorial:reference:8171c5f9-3742-5a9f-817e-2c507ae91b3c`.

<a id="source-block-14"></a>

### 실측 전에 채울 비교 기록표

| 항목 | 필요한 기록 | 이번 상태 |
| --- | --- | --- |
| 문장·인자·자료 | 원문·인자·자료 버전·결과 동등성 | 합성 수치만 있어 미확인 |
| DBMS·설정 | 버전·인덱스·계획 영향 설정 | 18판 문서만 참조, 서버 미실행 |
| 실행 조건 | 실행 순서·예열·캐시·동시 부하·반복 방법 | 미관찰 |
| 통계 범위 | 노드/전체·계획/실행·도구 오버헤드·전송 범위 | 기록할 질문만 제시 |
| 판정 | 요약값·편차·자료 한계·다음 조사 | 일반적 성능 개선은 미판정 |

자체 작성 교육용 자료. 각 행의 반환값과 남은 상태를 함께 확인한다.

원고 ID: `editorial:block:891c86bf-3c59-5e7d-b05f-4c673ff919a6`. 참고: 독자 합성 사례.

<a id="source-block-15"></a>

### 이번 합성 자료의 산술 점검 기록

**이전 합성 산술 기록.** 원고는 2026-10-24 Python 3.12.14에서 산술 13개 통과를 기록했다. source.snapshot.v11.json에 원형을 남겼으며 executedInThisRevision=true는 원고 당시 표기다. 이전 dataSha256을 이번 포장 데이터의 해시로 쓰지 않는다. 이번 계산의 결과·파일 해시는 [별도 receipt](execution.receipt.json)를 따른다. DB·성능 실측 근거는 아니다.

원고 ID: `editorial:block:9c60c33e-60ca-5593-a18e-27942819ae00`. 참고: 독자 합성 사례.

<a id="additional-cards"></a>

### 추가 복습 카드

| ID | 앞면 | 뒷면 |
| --- | --- | --- |
| FC5 | 평균 노드 시간×loops 뒤에도 주의할 것은? | 상위 시간이 하위를 포함하는지 확인한다. 노드별 누적을 모두 더하면 중복될 수 있다. |
| FC6 | 합성 반복 자료의 중앙값 10% 감소가 의미하는 것은? | 그 합성 수치의 산술 요약이다. 실측·통계적 유의성·일반적 성능 개선을 증명하지 않는다. |

### 공유 합성 계산과 비어 있는 실측 대장

합성 [수치](synthetic-nodes.json)·[산술 실행기](verify_synthetic_query.py)·[현재 계산 결과](execution.receipt.json)를 C09-B에 한 번 저장한다. 원고 표를 정규화한 새 포장 파일이므로 이전 원고의 데이터 바이트 해시와 동일하다고 주장하지 않는다.

[비교 관찰 대장](comparison-observations.json)과 [검증 범위](verification.scope.json)의 실제 DB 칸은 비어 있다. 산술 13개를 한 공유 계산으로 참조하며 모듈별 DB 시험 수로 합산하지 않는다. 이전 SQL·합성 계획·snapshot·관찰 대장은 바꾸지 않았다.

### 확인한 기술 원천과 교육 해석

PostgreSQL 18의 필드·실행 옵션·계측 한계에 대한 관련 본문을 다시 읽었다. 아래 자료는 한정된 기술 참고이며 P1–P3의 수치·관계·반복과 A/B 값은 독자 합성 사례다.

- `editorial:reference:72a5c911-4449-5b46-8da9-2c8600c4e3ee` / PG1: [PostgreSQL 18 — Using EXPLAIN](https://www.postgresql.org/docs/18/using-explain.html) — §14.1.1 estimated costs/rows; §14.1.2 actual time/rows/loops. 2026-10-25 관련 본문 재확인. 공식 출제범위·매핑 승인 근거가 아니다.

- `editorial:reference:b5d7aa46-341e-5916-98a2-3a9e0feefd3f` / PG2: [PostgreSQL 18 — EXPLAIN command](https://www.postgresql.org/docs/18/sql-explain.html) — ANALYZE, TIMING, SUMMARY; execution and instrumentation caveats. 2026-10-25 관련 본문 재확인. 공식 출제범위·매핑 승인 근거가 아니다.

- `editorial:reference:b60095e2-6dbd-5b43-907e-635a2f0f0e43` / QUERY-PG18-PLAN: [PostgreSQL 18 — Using EXPLAIN](https://www.postgresql.org/docs/18/using-explain.html) — §14.1.1, §14.1.2, §14.1.3. 2026-10-25 관련 본문 재확인. 공식 출제범위·매핑 승인 근거가 아니다.

- `editorial:reference:8171c5f9-3742-5a9f-817e-2c507ae91b3c` / QUERY-PG18-OPTIONS: [PostgreSQL 18 — EXPLAIN](https://www.postgresql.org/docs/18/sql-explain.html) — Description; ANALYZE; BUFFERS; TIMING; SERIALIZE. 2026-10-25 관련 본문 재확인. 공식 출제범위·매핑 승인 근거가 아니다.

C09-A에는 고정 번들의 공식 연결 후보가 없다. M09는 C09-B의 2026 필기 PDF 3쪽 참조로 유지하며 PROPOSED/UNRESOLVED다. 이를 C09-A로 옮기지 않는다. 공식 PDF 재판독·재해시·매핑 승인 없이 기존 위치를 승계했다. 전문가·저작권·정식 온톨로지/매핑·운영 공개 HOLD.
