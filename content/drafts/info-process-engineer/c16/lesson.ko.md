# 스칼라 사용자 정의 DB 함수

입력·단일 반환값·쿼리 호출을 구분하기

모듈 `editorial:20261024:scalar-db-function:1` / 원고 개정 draft-2 / C16 정의 draft-1 / ko-KR

정보처리기사 · 전문가 검토 HOLD · 권리 UNKNOWN/확인 HOLD · 정식 온톨로지·매핑 승인 HOLD · 운영 공개 HOLD

기존 원고와 최신 통합 교재를 재사용한 편집본이다. PostgreSQL 18의 독립 학습 예제를 다룬다. 다른 DBMS의 호출·반환·트랜잭션 규칙에 그대로 적용하지 않는다.

<a id="objectives"></a>
## 학습목표

- LO1: 함수 이름·인자 형식·반환 형식을 읽는다.
- LO2: 한 번의 스칼라 호출과 전체 쿼리의 행 수를 구분한다.
- LO3: 불변성·NULL 처리의 명시적 선언을 확인한다.

<a id="concept"></a>
## 개념 설명

### 스칼라는 한 번의 호출 결과에 관한 말이다

이번 대상은 사용자가 DBMS에 정의하고 결과를 단일 값으로 돌려주는 함수다. 자체 작성 minutes_to_seconds는 분 단위 numeric 값을 받아 초 단위 numeric 값 하나로 환산한다. RETURNS numeric을 읽어 반환 형식을 확인한다. 집합·테이블 반환 함수 전체로 범위를 확대하지 않는다.

### 쿼리 안에서 함수를 적용한다

PostgreSQL에서는 이 함수를 SELECT 식으로 호출할 수 있다. 입력 행 네 개에 각각 적용하면 쿼리 결과도 네 행일 수 있다. 각 호출의 결과가 값 하나라는 사실과 전체 SELECT가 한 행이라는 주장은 다르다. 아래 예제는 A·B·C·D 네 입력을 순서대로 관찰한다.

### 성질은 이름으로 추정하지 않는다

예제는 입력 값에 60을 곱할 뿐이고, IMMUTABLE을 명시했다. PostgreSQL에서 이 속성은 같은 인자에 같은 결과라는 등의 약속을 최적화기에 전달한다. 모든 스칼라 함수가 자동으로 불변이거나 무부작용이라는 뜻은 아니다. 함수의 본문·참조 데이터·설정을 함께 검토해야 한다.

### NULL 처리를 별도로 읽는다

예제는 STRICT를 선언했다. PostgreSQL은 인자가 NULL이면 함수를 실행하지 않고 NULL 결과를 가정한다. NULL을 0으로 변환하는 예제가 아니며, 이 성질도 '스칼라'라는 말만으로 결정되지 않는다. 실습의 수치는 작은 유한 값으로 한정하며 업무상 음수 허용 같은 정책은 정의하지 않았다.

<a id="example"></a>
## 사례와 예상 결과

### 함수의 구성 읽기

| 구성 | 예제 | 의미 |
| --- | --- | --- |
| 이름 | minutes_to_seconds | 호출할 사용자 정의 함수 |
| 인자 | p_minutes numeric | 분 단위 수치 입력 |
| 반환 형식 | RETURNS numeric | 호출 한 번당 수치 값 하나 |
| 본문 | RETURN p_minutes * 60 | 환산식 |
| 명시한 속성 | IMMUTABLE / STRICT | 불변성 약속 / NULL 입력 처리 |

### 자체 작성 결과표 — 실행 로그가 아닌 예상값

| 입력 행 | minutes | seconds 예상 |
| --- | --- | --- |
| A | 1 | 60 |
| B | 2.5 | 150 |
| C | 0 | 0 |
| D | NULL | NULL |

### PostgreSQL 18 예제 범위에서의 비교

| 구분 | C08 프로시저 예제 | C16 스칼라 함수 예제 |
| --- | --- | --- |
| 정의 | CREATE PROCEDURE | CREATE FUNCTION ... RETURNS numeric |
| 호출 | CALL ... | SELECT ... 또는 쿼리 식 |
| 관찰 | 재고 표의 값이 변경됨 | 호출 식의 수치 결과 |
| 주의 | 출력 매개변수를 가질 수도 있음 | 전체 함수가 자동으로 불변·무부작용인 것은 아님 |

<a id="sql-example"></a>
## 독립 SQL 예제

아래 SQL은 [example.sql](example.sql)과 같은 본문이다. 이번 환경에는 PostgreSQL 실행 도구가 없어 DB에서 실행하지 않았다. 표의 값은 예상값이며 반환 결과나 ROLLBACK 성공 로그가 아니다.

```sql
-- PostgreSQL 18 / 새 실습용 DB에서 실행하는 독립 예제
-- 아래 결과표는 예상값이며 이번 환경에서 실행한 로그가 아니다.
BEGIN;

CREATE SCHEMA sl_lesson_c16_20261024;

CREATE FUNCTION sl_lesson_c16_20261024.minutes_to_seconds(
    p_minutes numeric
)
RETURNS numeric
LANGUAGE SQL
IMMUTABLE
STRICT
RETURN p_minutes * 60;

-- 한 번의 호출에서 numeric 값 하나를 예상한다.
SELECT sl_lesson_c16_20261024.minutes_to_seconds(2.5) AS seconds;

-- 입력 행 네 개마다 함수를 적용한다.
SELECT label,
       sl_lesson_c16_20261024.minutes_to_seconds(minutes) AS seconds
  FROM (VALUES
        ('A', 1::numeric),
        ('B', 2.5::numeric),
        ('C', 0::numeric),
        ('D', NULL::numeric)
       ) AS samples(label, minutes)
 ORDER BY label;

ROLLBACK;
```

### 예제 사용 조건

- 스키마 생성 권한이 있는 새 실습용 DB와 해당 이름의 스키마가 없는 상태를 전제로 한다.
- 첫 SELECT의 예상값은 수치 150이다. 도구가 표시하는 소수 자릿수는 여기서 동일성을 판정하는 기준이 아니다.
- D 행의 NULL은 0이 아니다. 출력 도구에서 빈칸처럼 보이더라도 의미를 구분한다.
- 실습은 별도 스키마에서 시작해 마지막 ROLLBACK으로 끝나도록 구성했다. 이번 환경에서 실행한 SQL 로그는 없다.

스키마가 없는 별도 PostgreSQL 18 실습 DB에서 시작한다는 원고의 조건을 유지한다. 예제 파일은 앱 migration·자동 실행·운영 연결에 등록하지 않았다. 실제 DB가 없는 경우에는 SQL을 읽고 예상표를 작성하는 문서 실습만 수행할 수 있다.

## 혼동하기 쉬운 점

- 스칼라 함수가 포함된 모든 SELECT는 한 행만 반환한다고 생각하기.
- 사용자 정의 함수이면 모두 같은 인자에 항상 같은 결과라고 가정하기.
- STRICT가 NULL을 0으로 바꾼다고 이해하기.
- 프로시저와 함수의 호출문을 제품 구분 없이 서로 바꾸기.

<a id="review-cards"></a>
## 복습 카드

| 카드 | 앞면 | 뒷면 |
| --- | --- | --- |
| FC1 | 스칼라 사용자 정의 DB 함수의 이번 범위? | 인자를 받아 호출 한 번에 단일 값을 반환하는 DB 함수. |
| FC2 | RETURNS는 무엇을 읽는 단서인가? | 반환 형식. 이 예제는 numeric이다. |
| FC3 | 한 호출의 단일 값과 쿼리 행 수는 같은가? | 다르다. 여러 입력 행에 각각 함수를 적용할 수 있다. |
| FC4 | STRICT와 IMMUTABLE은 자동 성질인가? | 아니다. PostgreSQL에서 별도로 읽고 검토할 함수 속성이다. |

<a id="practice"></a>
## 연습문제와 실습

[practice.ko.json](practice.ko.json)의 Q1–Q6과 EX1을 풀고 [answers.ko.md](answers.ko.md)의 예시와 비교한다. 문항 12점·실습 8점은 편집용 제안 배점이며 합격선·자동 채점·자격 능력 판정은 없다.

C16 Q5처럼 범위 경계를 묻는 문항에는 학습목표를 억지로 부여하지 않았다. 목표 연결은 기존 AI 편집 제안 상태를 유지하며 전문가 승인·학습 성취가 아니다.

두 루틴의 비교는 [짝 모듈](../c08/lesson.ko.md)을 함께 읽을 수 있다. 이는 읽기 권고이며 canonical 관계나 다른 트랙의 공식 매핑을 생성하지 않는다.

<a id="ontology"></a>
## 온톨로지와 출제기준 참조

| 후보 | 판·모드 | PDF 물리 위치 | 유지 상태 |
| --- | --- | --- | --- |
| M16 | 2026 필기 | 4쪽 | PROPOSED / UNRESOLVED |
| M26 | 2027-2029 필기 | 4쪽 | PROPOSED / UNRESOLVED |
| M32 | 2026 실기 | 20쪽 | PROPOSED / UNRESOLVED |
| M38 | 2027-2029 실기 | 19쪽 | PROPOSED / UNRESOLVED |

공식 PDF 판·기간·해시·위치는 PR31의 고정 기록에서 승계했다. 이번 Q-net 접근·PDF 재취득·재해시·본문 대조는 없다. 물리 페이지 위치와 후보 ID는 정의·매핑의 승인이 아니다. 2027–2029판은 2027-01-01부터이며 2026으로 소급하지 않는다.

### 이번 원고의 경계

집합·테이블 반환 함수 전체, 성능·동시성 보장, 모든 함수의 불변성·무부작용 증명, DBMS 간 포괄적 등가성은 제외한다.

<a id="sources"></a>
## 원천 사실과 독자 집필의 구분

후보 정의·매핑 상태는 고정 GitHub 기록에서, PostgreSQL 18의 관련 구문·속성은 공식 문서에서 확인했다. 루틴 이름·상품·입력·관찰표·문제·답안은 기존 독자 집필 원고를 재사용했다. 공식 문장·기출문제·문서 예제를 복제하지 않았다. 작성자의 독창성 진술은 독립 권리 심사가 아니다.

- [PostgreSQL 18 — CREATE FUNCTION](https://www.postgresql.org/docs/18/sql-createfunction.html), Synopsis; rettype; SETOF; volatility; STRICT; SQL body / 관련 절 확인 2026-10-24.
- [PostgreSQL 18 — CALL](https://www.postgresql.org/docs/18/sql-call.html), Description; Notes / 관련 절 확인 2026-10-24.
- [PostgreSQL 18 — User-Defined Procedures §36.4](https://www.postgresql.org/docs/18/xproc.html), procedure/function differences / 관련 절 확인 2026-10-24.
- [PostgreSQL 18 — ROLLBACK](https://www.postgresql.org/docs/18/sql-rollback.html), Description / 관련 절 확인 2026-10-24.

통합 교재의 선택 엔티티는 [source.snapshot.json](source.snapshot.json)에 고정했다. 원본 파일 바이트가 아닌 추출 JSON의 의미 해시다. 출처·개별 권리·검토 신원은 [module.json](module.json), 미해결 검토는 [AUTHORING_REVIEW.md](AUTHORING_REVIEW.md)를 따른다.


---

## draft-3 추가 보완 — 2026-10-25

위 본문은 draft-2의 원문이다. 기존 예제 SQL·출처 snapshot·Q1–Q6·FC1–FC4·EX1과 루브릭을 보존했다. 원문 안의 시점·문항 수·배점은 이전 단계 기록이며 아래 추가분과 현재 module.json을 함께 읽는다.

### 추가 목표 LO4

NULL 처리·불변성·실행 권한 속성을 독립적으로 읽고 스칼라 반환과 본문 실행 횟수를 혼동하지 않는다.

새 비교 SQL과 예상 결과는 독자 교육 사례다. 문헌에서 확인한 PostgreSQL 18의 한정된 동작과 별도의 업무 가정을 구분한다. SQL 파서·서버 실행·호출 결과·롤백·권한·동시성은 모두 NOT_RUN이다.

<a id="source-block-9"></a>

### 두 함수의 차이는 스칼라 여부가 아니라 NULL 계약이다

plus_strict(a,b)는 numeric 두 값을 더하고 STRICT를 명시했다. 어느 인자든 NULL이면 본문을 실행하지 않고 NULL 결과를 가정하는 속성이다. plus_zero(a,b)는 CALLED ON NULL INPUT을 명시하고 본문의 COALESCE로 각 NULL을 0으로 대체해 더한다.

두 함수는 모두 단일 numeric 값을 반환한다. NULL을 0으로 볼지는 업무 의미의 선택이므로 한 함수가 보편적으로 더 정확하다고 결론 내리지 않는다. 아래 함수명·입력·표는 자체 교육 자료이고 아직 실제 SQL을 실행하지 않았다.

원고 ID: `editorial:block:f0c30da0-54cd-53e3-a4c6-df079316651a`. 참고: `editorial:reference:8f6f9589-e345-5019-a08c-009c0572e4a7`, `editorial:reference:c2b7c1a4-3692-526b-9f71-78d9a678e063`.

<a id="source-block-10"></a>

### 두 함수의 예상값: 실행 로그 아님

| 행 | a | b | plus_strict 예상 | plus_zero 예상 |
| --- | --- | --- | --- | --- |
| A | 1 | 2 | 3 | 3 |
| B | NULL | 2 | NULL | 2 |
| C | 1 | NULL | NULL | 1 |
| D | NULL | NULL | NULL | 0 |
| E | 0 | 2 | 2 | 2 |

자체 작성 교육용 자료. 각 행의 반환값과 남은 상태를 함께 확인한다.

원고 ID: `editorial:block:d80c5b43-7b86-5b88-9b63-edca730d922f`. 참고: 독자 교육 사례.

<a id="source-block-11"></a>

### 본문에 COALESCE가 있어도 STRICT가 먼저 영향을 준다

plus_zero의 본문을 그대로 둔 채 선언을 STRICT로 바꾸면 NULL 인자가 있는 호출에서 본문 자체가 실행되지 않는다. 따라서 COALESCE가 있으니 항상 0으로 대체한다고 읽을 수 없다. 입력·선언·본문을 함께 확인한다.

두 예제는 인자의 수치 계산만 수행하므로 IMMUTABLE을 선언한 초안이다. 같은 인자로도 참조 표나 설정에 따라 값이 달라지는 함수를 이름이나 스칼라라는 이유로 IMMUTABLE로 표시하면 안 된다. 이 속성은 최적화기에 전달하는 동작의 약속이며 잘못 붙이면 결과 재사용 판단 등에 영향을 줄 수 있다.

입력 다섯 행에 대한 결과 다섯 행을 예상해도 함수 본문이 정확히 다섯 번 실행됐다는 증거는 아니다. NULL 처리와 최적화·식 전개 등의 영향을 따로 본다. 이번 원고는 실행 횟수·속도·쿼리 계획을 측정하지 않았다.

원고 ID: `editorial:block:4d498d40-24f1-545a-bc8a-1f856b125f1e`. 참고: `editorial:reference:8f6f9589-e345-5019-a08c-009c0572e4a7`, `editorial:reference:35d000bb-9d03-5257-8adb-edaa92839669`.

<a id="source-block-12"></a>

### 서로 다른 속성을 한 묶음으로 외우지 않는다

| 속성 | 이 초안의 선택 | 그 속성만으로 알 수 없는 것 |
| --- | --- | --- |
| 반환 형식 | RETURNS numeric: 스칼라 값 | NULL 대체·불변성·실행 권한 |
| NULL 처리 | STRICT / CALLED ON NULL INPUT+COALESCE 비교 | 업무상 미입력이 0과 같은 의미인지 |
| 변동성 | IMMUTABLE: 인자만 계산한다는 약속 | 측정 성능·실제 본문 실행 횟수 |
| 실행 권한 | SECURITY INVOKER | 로그인한 제품 사용자의 대상별 인가 완료 |

자체 작성 교육용 자료. 각 행의 반환값과 남은 상태를 함께 확인한다.

원고 ID: `editorial:block:e983950c-c823-548a-872a-fa54e762b471`. 참고: 독자 교육 사례.

<a id="source-block-13"></a>

### 프로시저·함수 비교용 독립 SQL 초안

```sql
-- PostgreSQL 18 teaching draft. NOT EXECUTED in this authoring environment.
-- Use an independent practice database with schema creation and language privileges.
-- The schema must not already exist. No OR REPLACE, IF NOT EXISTS, or production objects.
BEGIN;
CREATE SCHEMA sl_routine_lab_20261025;

CREATE TABLE sl_routine_lab_20261025.stock (
    item_id integer PRIMARY KEY,
    quantity integer NOT NULL CHECK (quantity >= 0)
);
INSERT INTO sl_routine_lab_20261025.stock VALUES (101, 3), (202, 8);

CREATE PROCEDURE sl_routine_lab_20261025.set_stock(
    IN p_item_id integer,
    IN p_quantity integer,
    INOUT p_rows bigint
)
LANGUAGE plpgsql
SECURITY INVOKER
AS $body$
BEGIN
    UPDATE sl_routine_lab_20261025.stock
       SET quantity = p_quantity
     WHERE item_id = p_item_id;
    GET DIAGNOSTICS p_rows = ROW_COUNT;
END;
$body$;

-- Expected output parameter: 1. Quantity of 101 becomes 5.
CALL sl_routine_lab_20261025.set_stock(101, 5, 0::bigint);
SELECT item_id, quantity FROM sl_routine_lab_20261025.stock ORDER BY item_id;
-- Expected output parameter: 1 again. Quantity remains 5; this is not a retry policy.
CALL sl_routine_lab_20261025.set_stock(101, 5, 0::bigint);
-- Expected output parameter: 0. No row is inserted for 999.
CALL sl_routine_lab_20261025.set_stock(999, 5, 0::bigint);
SELECT item_id, quantity FROM sl_routine_lab_20261025.stock ORDER BY item_id;

CREATE FUNCTION sl_routine_lab_20261025.plus_strict(a numeric, b numeric)
RETURNS numeric
LANGUAGE SQL
IMMUTABLE
STRICT
SECURITY INVOKER
RETURN a + b;

CREATE FUNCTION sl_routine_lab_20261025.plus_zero(a numeric, b numeric)
RETURNS numeric
LANGUAGE SQL
IMMUTABLE
CALLED ON NULL INPUT
SECURITY INVOKER
RETURN COALESCE(a, 0::numeric) + COALESCE(b, 0::numeric);

SELECT label, a, b,
       sl_routine_lab_20261025.plus_strict(a, b) AS strict_result,
       sl_routine_lab_20261025.plus_zero(a, b) AS zero_result
  FROM (VALUES
        ('A', 1::numeric, 2::numeric),
        ('B', NULL::numeric, 2::numeric),
        ('C', 1::numeric, NULL::numeric),
        ('D', NULL::numeric, NULL::numeric),
        ('E', 0::numeric, 2::numeric)
       ) AS samples(label, a, b)
 ORDER BY label;

-- No COMMIT/ROLLBACK occurs inside the procedure body.
-- This rollback undoes the new schema/table/routines as well as data changes.
ROLLBACK;

```

- 패키지 routine-comparison-lab.sql과 같은 내용이다. SQL 파서·PostgreSQL 서버 검증은 하지 않았다.
- 새 독립 연습 DB와 스키마 생성·언어 권한, 해당 스키마 이름이 없는 상태를 전제로 한다.
- 오류 RP4·RP5는 정상 흐름의 실행 SQL에 넣지 않고 별도 관찰 계획으로 분리했다.
- DB 사용자 권한·트랜잭션 상태를 실제로 확인한 실행 로그는 제공하지 않는다.

원고 ID: `editorial:block:1a9ac262-c3da-5f36-9e72-b594b6d90909`. 참고: `editorial:reference:02ecb281-636f-5e6a-bb76-a4d50def6ab9`, `editorial:reference:bb4e3dd2-1d33-5620-b3c8-31657fc45f10`, `editorial:reference:8f6f9589-e345-5019-a08c-009c0572e4a7`, `editorial:reference:c2b7c1a4-3692-526b-9f71-78d9a678e063`, `editorial:reference:6b6844fa-cee6-5f6f-b118-10e1809b4355`.

<a id="source-block-14"></a>

### 예상표·문헌 대조·실행 증거를 서로 다른 상태로 남긴다

PostgreSQL 18 공식 문서의 정의·NULL 처리·변동성·권한·진단값 설명과 예제를 대조했다. 그러나 이 환경에 PostgreSQL 서버와 클라이언트가 없어 정의문·CALL·SELECT·ROLLBACK은 실행하지 않았다. Python 산술이나 SQLite를 실행해 이 SQL의 실행 증거로 바꾸지도 않았다.

이 패키지의 구조 검증은 원고·ID·참조·SQL 파일과 본문의 동일성을 확인한다. SQL 문법을 엔진이 받아들이는지, INOUT 출력·오류·롤백·실행 권한이 실제로 어떻게 관찰되는지는 별도 실행 근거가 필요하다. 이전 코드·실습의 실행 기록도 이번에 재실행하지 않았다.

원고 ID: `editorial:block:5b15c1ba-51c5-5c88-bb4f-8cc943ce0dbf`. 참고: 독자 교육 사례.

<a id="source-block-15"></a>

### 실제 실행에서 채울 대장: 현재 모두 미실행

| 관찰할 항목 | 예상 또는 준비 내용 | 현재 실행 증거 |
| --- | --- | --- |
| 환경·권한 | PostgreSQL 18, 독립 DB·스키마/언어 권한 확인 | 없음 |
| 프로시저 호출 | p_rows와 SELECT 수량을 같이 기록 | 예상표만 있음 |
| NULL 함수 비교 | A~E 다섯 입력의 NULL과 numeric 비교 | 예상표만 있음 |
| 오류 계획 | RP4·RP5를 별도 세션/트랜잭션 범위로 준비 | 계획만 있음 |
| ROLLBACK·정리 | 이번에 만든 새 스키마·객체 제거 확인 | 미관찰 |

자체 작성 교육용 자료. 각 행의 반환값과 남은 상태를 함께 확인한다.

원고 ID: `editorial:block:acb47ddb-b735-5229-88c9-6ce37497b876`. 참고: 독자 교육 사례.

<a id="additional-cards"></a>

### 추가 복습 카드

| ID | 앞면 | 뒷면 |
| --- | --- | --- |
| FC5 | STRICT와 COALESCE를 함께 볼 때 먼저 물을 것은? | NULL 인자에서 본문이 호출되는지 확인한다. STRICT이면 본문의 대체식까지 가지 않는다. |
| FC6 | IMMUTABLE을 붙이기 전에 무엇을 보는가? | 인자 외의 표·설정·시간 등 결과 의존성과 동작을 확인한다. 스칼라라는 이름으로 정하지 않는다. |

### 공유 SQL과 비어 있는 관찰 대장

새 [비교 SQL](../c08/routine-comparison-lab.sql)·[관찰 계획](../c08/observation-plan.json)·[검증 범위](../c08/verification.scope.json)은 C08에 한 번 저장하고 C16이 참조한다. 기존 example.sql과 초기 source.snapshot.json은 바꾸지 않았다. 현재 원고 포인터는 source.snapshot.v10.json에 별도로 고정해 예전 출처 포인터를 보존한다.

관찰 계획은 RP1–RP3 정상 호출 순서, 별도 RP4/RP5, 함수 결과 A–E, 환경·권한 사전 확인과 롤백 정리로 나눈다. 모두 미실행이며 관찰·증거는 비어 있다. SQL에 없는 RP2 직후 SELECT 같은 추가 관찰은 향후 별도 수동 단계로 기록한다. 서버 응답·행 수·오류·객체 제거를 관찰했다고 쓰지 않는다.

### 기술 원천과 출제기준의 경계

PostgreSQL 18 공식 자료의 관련 본문만 다시 읽었다. 정의·NULL 속성·ROW_COUNT·UPDATE 처리 행 수·권한·트랜잭션 규칙은 한정된 기술 참고다. 재고·대입값·가상 상품·입력 정책·예상표는 독자 교육 적용이며 실제 제품 정책이 아니다.

- `editorial:reference:7dec7404-68a9-50ef-8af1-51759b4c3aba` / P3: [PostgreSQL 18 — CREATE FUNCTION](https://www.postgresql.org/docs/18/sql-createfunction.html) — Synopsis; rettype; SETOF; volatility; STRICT; SQL body. 2026-10-25 관련 본문 재확인. 공식 시험 범위·매핑 승인을 뜻하지 않는다.

- `editorial:reference:a11b6c86-e869-5af1-8b35-921783905b75` / P2: [PostgreSQL 18 — CALL](https://www.postgresql.org/docs/18/sql-call.html) — Description; Notes. 2026-10-25 관련 본문 재확인. 공식 시험 범위·매핑 승인을 뜻하지 않는다.

- `editorial:reference:180527ac-8637-51b1-874d-090b93b4daed` / P4: [PostgreSQL 18 — User-Defined Procedures §36.4](https://www.postgresql.org/docs/18/xproc.html) — procedure/function differences. 2026-10-25 관련 본문 재확인. 공식 시험 범위·매핑 승인을 뜻하지 않는다.

- `editorial:reference:21b2f7da-c67a-53c2-8f62-7f4ef2317757` / P5: [PostgreSQL 18 — ROLLBACK](https://www.postgresql.org/docs/18/sql-rollback.html) — Description. 2026-10-25 관련 본문 재확인. 공식 시험 범위·매핑 승인을 뜻하지 않는다.

- `editorial:reference:8f6f9589-e345-5019-a08c-009c0572e4a7` / RT-PG18-FUNCTION: [PostgreSQL 18 — CREATE FUNCTION](https://www.postgresql.org/docs/18/sql-createfunction.html) — STRICT / CALLED ON NULL INPUT; SECURITY INVOKER/DEFINER. 2026-10-25 관련 본문 재확인. 공식 시험 범위·매핑 승인을 뜻하지 않는다.

- `editorial:reference:35d000bb-9d03-5257-8adb-edaa92839669` / RT-PG18-VOLATILITY: [PostgreSQL 18 — Function Volatility Categories](https://www.postgresql.org/docs/18/xfunc-volatility.html) — §36.7: promises to the optimizer. 2026-10-25 관련 본문 재확인. 공식 시험 범위·매핑 승인을 뜻하지 않는다.

- `editorial:reference:c2b7c1a4-3692-526b-9f71-78d9a678e063` / RT-PG18-COALESCE: [PostgreSQL 18 — Conditional Expressions](https://www.postgresql.org/docs/18/functions-conditional.html) — §9.18.2 COALESCE. 2026-10-25 관련 본문 재확인. 공식 시험 범위·매핑 승인을 뜻하지 않는다.

- `editorial:reference:02ecb281-636f-5e6a-bb76-a4d50def6ab9` / RT-PG18-PROCEDURE: [PostgreSQL 18 — CREATE PROCEDURE](https://www.postgresql.org/docs/18/sql-createprocedure.html) — Argument modes; SECURITY INVOKER/DEFINER. 2026-10-25 관련 본문 재확인. 공식 시험 범위·매핑 승인을 뜻하지 않는다.

- `editorial:reference:bb4e3dd2-1d33-5620-b3c8-31657fc45f10` / RT-PG18-DIAGNOSTICS: [PostgreSQL 18 — PL/pgSQL Basic Statements](https://www.postgresql.org/docs/18/plpgsql-statements.html) — §41.5.5: GET DIAGNOSTICS / ROW_COUNT. 2026-10-25 관련 본문 재확인. 공식 시험 범위·매핑 승인을 뜻하지 않는다.

- `editorial:reference:6b6844fa-cee6-5f6f-b118-10e1809b4355` / RT-PG18-TRANSACTION: [PostgreSQL 18 — PL/pgSQL Transaction Management](https://www.postgresql.org/docs/18/plpgsql-transactions.html) — §41.8: transaction control and call-stack restrictions. 2026-10-25 관련 본문 재확인. 공식 시험 범위·매핑 승인을 뜻하지 않는다.

출제기준 버전·PDF 위치는 module.json의 기존 programme·conceptBinding·mappingReferences에서 승계했다. 공식 PDF 재판독·재해시·매핑 승인을 수행하지 않았다. PROPOSED/UNRESOLVED이며 확정 출제범위로 표시하지 않는다. 전문가·저작권·정식 온톨로지/매핑·운영 공개 HOLD.
