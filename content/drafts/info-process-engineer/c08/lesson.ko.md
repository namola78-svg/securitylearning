# DBMS 저장 프로시저

이름 있는 DB 루틴의 정의·매개변수·호출을 읽기

모듈 `editorial:20261024:db-stored-procedure:1` / 원고 개정 draft-2 / C08 정의 draft-2 / ko-KR

정보처리기사 · 전문가 검토 HOLD · 권리 UNKNOWN/확인 HOLD · 정식 온톨로지·매핑 승인 HOLD · 운영 공개 HOLD

기존 원고와 최신 통합 교재를 재사용한 편집본이다. PostgreSQL 18의 독립 학습 예제를 다룬다. 다른 DBMS의 호출·반환·트랜잭션 규칙에 그대로 적용하지 않는다.

<a id="objectives"></a>
## 학습목표

- LO1: 루틴의 이름·입력 매개변수·본문을 식별한다.
- LO2: PostgreSQL 18에서 프로시저를 정의하고 CALL로 호출하는 흐름을 설명한다.
- LO3: 실행 전후 데이터 상태와 호출 횟수를 구분한다.

<a id="concept"></a>
## 개념 설명

### 루틴을 정의하는 일과 호출하는 일

DBMS 저장 프로시저는 DBMS에 정의한 이름 있는 루틴이다. 이 단원은 PostgreSQL 18의 CREATE PROCEDURE와 CALL을 예로 든다. 정의문은 처리할 본문을 등록하고, 호출문은 구체적인 인자를 전달해 실행한다. 애플리케이션의 모든 데이터 접근 코드를 저장 프로시저라고 부르지 않는다.

### 입력 값이 본문의 대상과 연산을 정한다

자체 작성 예제 add_stock의 p_item_id는 변경할 상품을 고르고, p_delta는 더할 수량이다. 본문은 일치하는 행의 quantity에 p_delta를 더한다. 같은 인자를 다시 보내면 같은 증가 연산을 한 번 더 수행하도록 작성했다. 등록한 루틴 이름이 있다고 중복 실행이 자동으로 제거되는 것은 아니다.

### 반환과 데이터 변경을 구분한다

PostgreSQL의 프로시저는 함수 값의 RETURNS 선언으로 결과를 내는 형태가 아니지만 출력 매개변수로 데이터를 돌려줄 수 있다. 이번 예제에는 출력 매개변수가 없고, 별도 SELECT로 변경 후 표를 관찰한다. 따라서 '모든 프로시저는 결과를 전혀 돌려주지 않는다'는 식으로 일반화하지 않는다.

### 트랜잭션은 별도 규칙을 따른다

PostgreSQL에서 명시적 트랜잭션 블록 안의 CALL은 호출된 프로시저 내부에서 트랜잭션 제어문을 실행할 수 없다. 이 예제의 프로시저 본문에는 COMMIT·ROLLBACK이 없다. 바깥 BEGIN과 ROLLBACK으로 실습을 구성한다. BEGIN ATOMIC은 SQL 본문의 블록 표기이며 외부 BEGIN과 같은 역할로 읽지 않는다.

<a id="example"></a>
## 사례와 예상 결과

### 정의·호출·관찰의 구분

| 구문 | 역할 | 이번 예제에서 볼 것 |
| --- | --- | --- |
| CREATE PROCEDURE | DBMS에 루틴 정의 | 이름·두 입력 형식·UPDATE 본문 |
| CALL add_stock(101, 2) | 인자를 넣어 실행 | 101번 행에 2를 더함 |
| SELECT ... ORDER BY item_id | 변경 후 데이터 관찰 | 101번 수량 5, 202번 수량 5 예상 |
| ROLLBACK | 바깥 트랜잭션 취소 | 실습 변경을 확정하지 않음 |

### 자체 작성 상태 추적 — 실행 로그가 아닌 예상값

| 시점 | 101번 수량 | 202번 수량 | 해석 |
| --- | --- | --- | --- |
| 초기 | 3 | 5 | 두 행에서 시작 |
| add_stock(101, 2) 1회 뒤 | 5 | 5 | 101만 증가 |
| 같은 호출 2회 누적 뒤 | 7 | 5 | 증가가 다시 적용됨 |
| add_stock(999, 2) 뒤 | 7 | 5 | 일치 행 없음. 999 행 자동 생성 없음 |

<a id="sql-example"></a>
## 독립 SQL 예제

아래 SQL은 [example.sql](example.sql)과 같은 본문이다. 이번 환경에는 PostgreSQL 실행 도구가 없어 DB에서 실행하지 않았다. 표의 값은 예상값이며 반환 결과나 ROLLBACK 성공 로그가 아니다.

```sql
-- PostgreSQL 18 / 새 실습용 DB에서 실행하는 독립 예제
-- 아래 결과표는 예상값이며 이번 환경에서 실행한 로그가 아니다.
BEGIN;

CREATE SCHEMA sl_lesson_c08_20261024;

CREATE TABLE sl_lesson_c08_20261024.stock (
    item_id integer PRIMARY KEY,
    quantity integer NOT NULL CHECK (quantity >= 0)
);

INSERT INTO sl_lesson_c08_20261024.stock (item_id, quantity)
VALUES (101, 3), (202, 5);

CREATE PROCEDURE sl_lesson_c08_20261024.add_stock(
    p_item_id integer,
    p_delta integer
)
LANGUAGE SQL
BEGIN ATOMIC
    UPDATE sl_lesson_c08_20261024.stock
       SET quantity = quantity + p_delta
     WHERE item_id = p_item_id;
END;

CALL sl_lesson_c08_20261024.add_stock(101, 2);

-- 관찰 A: (101, 5), (202, 5)를 예상한다.
SELECT item_id, quantity
  FROM sl_lesson_c08_20261024.stock
 ORDER BY item_id;

CALL sl_lesson_c08_20261024.add_stock(101, 2);
CALL sl_lesson_c08_20261024.add_stock(999, 2);

-- 관찰 B: (101, 7), (202, 5)를 예상한다.
-- 999 행은 자동 생성되지 않는다.
SELECT item_id, quantity
  FROM sl_lesson_c08_20261024.stock
 ORDER BY item_id;

ROLLBACK;
```

### 예제 사용 조건

- 스키마 생성 권한이 있는 새 실습용 DB를 전제로 한다. 실제 서비스 DB와 연결하는 절차는 포함하지 않는다.
- 해당 이름의 스키마가 없는 상태에서 전체 스크립트를 순서대로 실행하도록 구성했다.
- 없는 상품을 오류로 처리하거나 중복 호출을 제어하는 요구는 예제 본문에 구현하지 않았다.
- 관찰 결과가 나오기 전 종료하거나 오류가 발생하면 같은 세션의 트랜잭션 상태를 확인한다. 이 자료는 DBMS 실행 로그를 제공하지 않는다.

스키마가 없는 별도 PostgreSQL 18 실습 DB에서 시작한다는 원고의 조건을 유지한다. 예제 파일은 앱 migration·자동 실행·운영 연결에 등록하지 않았다. 실제 DB가 없는 경우에는 SQL을 읽고 예상표를 작성하는 문서 실습만 수행할 수 있다.

## 혼동하기 쉬운 점

- CREATE PROCEDURE를 실행하면 곧바로 재고 변경 본문도 수행된다고 생각하기.
- 프로시저라는 이유로 중복 호출이 자동 방지된다고 생각하기.
- 일치 행이 없는데 자동 INSERT가 일어날 것으로 기대하기.
- 한 DBMS의 호출·반환·트랜잭션 규칙을 모든 DBMS에 적용하기.

<a id="review-cards"></a>
## 복습 카드

| 카드 | 앞면 | 뒷면 |
| --- | --- | --- |
| FC1 | 저장 프로시저의 핵심 구성? | DBMS에 정의된 이름·매개변수·실행 본문. |
| FC2 | PostgreSQL 18의 프로시저 호출문? | CALL 이름(인자). 함수 호출과 구분한다. |
| FC3 | 예제에서 같은 증가 호출을 반복하면? | 본문이 다시 수행되어 수량이 추가로 증가한다. |
| FC4 | 출력 매개변수가 없을 때 데이터 변경은 어떻게 관찰하는가? | 예제에서는 별도 SELECT로 변경 전후 표를 비교한다. |

<a id="practice"></a>
## 연습문제와 실습

[practice.ko.json](practice.ko.json)의 Q1–Q6과 EX1을 풀고 [answers.ko.md](answers.ko.md)의 예시와 비교한다. 문항 12점·실습 8점은 편집용 제안 배점이며 합격선·자동 채점·자격 능력 판정은 없다.

C16 Q5처럼 범위 경계를 묻는 문항에는 학습목표를 억지로 부여하지 않았다. 목표 연결은 기존 AI 편집 제안 상태를 유지하며 전문가 승인·학습 성취가 아니다.

두 루틴의 비교는 [짝 모듈](../c16/lesson.ko.md)을 함께 읽을 수 있다. 이는 읽기 권고이며 canonical 관계나 다른 트랙의 공식 매핑을 생성하지 않는다.

<a id="ontology"></a>
## 온톨로지와 출제기준 참조

| 후보 | 판·모드 | PDF 물리 위치 | 유지 상태 |
| --- | --- | --- | --- |
| M08 | 2026 필기 | 3쪽 | PROPOSED / UNRESOLVED |
| M30 | 2026 실기 | 20쪽 | PROPOSED / UNRESOLVED |
| M36 | 2027-2029 실기 | 19쪽 | PROPOSED / UNRESOLVED |

공식 PDF 판·기간·해시·위치는 PR31의 고정 기록에서 승계했다. 이번 Q-net 접근·PDF 재취득·재해시·본문 대조는 없다. 물리 페이지 위치와 후보 ID는 정의·매핑의 승인이 아니다. 2027–2029판은 2027-01-01부터이며 2026으로 소급하지 않는다.

### 이번 원고의 경계

DBMS별 상세 트랜잭션·권한·동시성·오류 처리·성능 보장, 모든 애플리케이션 데이터 접근 루틴은 제외한다. 이 예제는 실제 재고 업무의 완성 구현이 아니다.

<a id="sources"></a>
## 원천 사실과 독자 집필의 구분

후보 정의·매핑 상태는 고정 GitHub 기록에서, PostgreSQL 18의 관련 구문·속성은 공식 문서에서 확인했다. 루틴 이름·상품·입력·관찰표·문제·답안은 기존 독자 집필 원고를 재사용했다. 공식 문장·기출문제·문서 예제를 복제하지 않았다. 작성자의 독창성 진술은 독립 권리 심사가 아니다.

- [PostgreSQL 18 — CREATE PROCEDURE](https://www.postgresql.org/docs/18/sql-createprocedure.html), Synopsis; Description; sql_body; Notes / 관련 절 확인 2026-10-24.
- [PostgreSQL 18 — CALL](https://www.postgresql.org/docs/18/sql-call.html), Description; Notes / 관련 절 확인 2026-10-24.
- [PostgreSQL 18 — User-Defined Procedures §36.4](https://www.postgresql.org/docs/18/xproc.html), procedure/function differences / 관련 절 확인 2026-10-24.
- [PostgreSQL 18 — ROLLBACK](https://www.postgresql.org/docs/18/sql-rollback.html), Description / 관련 절 확인 2026-10-24.

통합 교재의 선택 엔티티는 [source.snapshot.json](source.snapshot.json)에 고정했다. 원본 파일 바이트가 아닌 추출 JSON의 의미 해시다. 출처·개별 권리·검토 신원은 [module.json](module.json), 미해결 검토는 [AUTHORING_REVIEW.md](AUTHORING_REVIEW.md)를 따른다.
