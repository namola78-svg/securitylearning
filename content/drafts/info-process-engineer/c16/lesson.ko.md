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
