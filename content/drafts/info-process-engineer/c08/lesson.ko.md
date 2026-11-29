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


---

## draft-3 추가 보완 — 2026-10-25

위 본문은 draft-2의 원문이다. 기존 예제 SQL·출처 snapshot·Q1–Q6·FC1–FC4·EX1과 루브릭을 보존했다. 원문 안의 시점·문항 수·배점은 이전 단계 기록이며 아래 추가분과 현재 module.json을 함께 읽는다.

### 추가 목표 LO4

출력 매개변수의 영향 행 수·실제 값 변화·입력 규칙·외부 트랜잭션의 판단 범위를 구분한다.

새 비교 SQL과 예상 결과는 독자 교육 사례다. 문헌에서 확인한 PostgreSQL 18의 한정된 동작과 별도의 업무 가정을 구분한다. SQL 파서·서버 실행·호출 결과·롤백·권한·동시성은 모두 NOT_RUN이다.

<a id="source-block-8"></a>

### 보강 예제: 증가 대신 값을 대입하고 영향 행 수를 돌려준다

새 set_stock은 p_item_id에 맞는 행의 quantity를 p_quantity로 대입한다. 이전 add_stock의 증가 연산과 다르다. INOUT p_rows는 UPDATE 바로 뒤의 GET DIAGNOSTICS ... ROW_COUNT로 덮어쓴다. bigint인 처리 행 수를 출력 매개변수로 돌려주는 PostgreSQL 18용 독립 실습 초안이다.

초기 값은 101번 수량 3, 202번 수량 8이며 트리거·동시 변경은 없는 것으로 가정한다. 아래 표는 문헌에 대조한 예상값이고 실제 PostgreSQL 호출 로그가 아니다. 루틴 이름·스키마·데이터는 자체 작성한 교육용 기호다.

원고 ID: `editorial:block:885cfba4-abbd-5353-96d5-cfa504594034`. 참고: `editorial:reference:02ecb281-636f-5e6a-bb76-a4d50def6ab9`, `editorial:reference:cd1f82ae-6c56-5fcd-a858-fd760096f2be`, `editorial:reference:bb4e3dd2-1d33-5620-b3c8-31657fc45f10`.

<a id="source-block-9"></a>

### 순서대로 실행할 정상 호출의 예상값: NOT_RUN

| 계획 | 호출 입력 (상품, 대입값, 초기 출력인자) | p_rows 예상 | 데이터 예상 |
| --- | --- | --- | --- |
| RP1 | (101, 5, 0) | 1 | [[101, 5], [202, 8]] |
| RP2 | (101, 5, 0) | 1 | [[101, 5], [202, 8]] |
| RP3 | (999, 5, 0) | 0 | [[101, 5], [202, 8]] |

자체 작성 교육용 자료. 각 행의 반환값과 남은 상태를 함께 확인한다.

원고 ID: `editorial:block:d3768295-520d-5869-86cc-79bf612ebe00`. 참고: 독자 교육 사례.

<a id="source-block-10"></a>

### 영향 행 수는 업무상 값이 달라진 개수와 같지 않다

PostgreSQL UPDATE의 처리 행 수에는 조건에 맞아 업데이트된 행 중 값이 같았던 행도 포함된다. 따라서 101번을 5로 다시 대입한 RP2에서도 p_rows=1을 예상한다. quantity가 여전히 5라는 사실과 UPDATE가 처리한 행 수를 분리한다. 트리거가 업데이트를 억제하는 등 실제 조건이 달라지면 다시 확인해야 한다.

RP3의 999번은 일치 행이 없으므로 0행이며 자동 INSERT하지 않는다. 이 프로시저는 존재하지 않는 대상을 업무 오류로 만들지 않았다. 0을 성공으로 허용할지·찾지 못함으로 알릴지는 추가 계약이다. 같은 최종 수량이 나왔다는 사실도 모든 재시도·감사·부수 효과가 한 번만 일어났다는 보장은 아니다.

테이블의 NOT NULL·CHECK는 해당 행을 저장할 때의 제약이다. 101번에 NULL을 대입하는 별도 RP4는 NOT NULL 오류를 예상하지만, 999번에 NULL을 보내는 RP5는 바꿀 행 자체가 없어 0행을 예상한다. 이 본문은 매칭 여부와 무관한 입력 검증을 별도로 구현하지 않았다. 오류 계획은 정상 SQL 흐름과 분리해 검토한다.

원고 ID: `editorial:block:069967fd-2a15-5f2f-9bf9-98ebbf75f235`. 참고: `editorial:reference:041dfb6a-88e9-5a4a-99a9-81150be6d501`.

<a id="source-block-11"></a>

### 트랜잭션·블록·권한을 나누어 읽는다

| 질문 | 이 예제의 조건 | 확대하지 않을 주장 |
| --- | --- | --- |
| CALL의 위치 | 외부 BEGIN 안에서 실행, 본문에 COMMIT/ROLLBACK 없음 | 프로시저면 어디서나 내부 COMMIT 가능 |
| 본문 BEGIN/END | PL/pgSQL 본문의 구문 블록 | 외부 트랜잭션 시작·확정과 같은 역할 |
| 최종 ROLLBACK | 같은 외부 트랜잭션에서 만든 스키마·표·루틴·자료 변경도 취소하는 구성 | 이번에 DB에서 실제 제거를 관찰했다는 주장 |
| 다른 호출 조건 | 상위 CALL·중간 명령·속성에 따라 트랜잭션 제어 제약 확인 필요 | 모든 DBMS·호출 스택의 동일 동작 |

자체 작성 교육용 자료. 각 행의 반환값과 남은 상태를 함께 확인한다.

원고 ID: `editorial:block:61f87de9-d302-5272-9f3e-face0b046a3d`. 참고: 독자 교육 사례.

<a id="source-block-12"></a>

### SECURITY INVOKER는 애플리케이션 소유자 검사가 아니다

이번 루틴은 SECURITY INVOKER를 명시해 호출 DB 사용자의 권한으로 실행하는 구성을 선택했다. SECURITY DEFINER는 소유 DB 사용자의 권한이라는 다른 속성이다. 단어 하나를 바꾸는 것을 호출 권한·데이터 접근 설계 전체의 해결책으로 다루지 않는다.

DB 사용자와 화면에서 로그인한 제품 사용자가 반드시 같은 주체는 아니다. 연결 역할을 공유하는 시스템이라면 애플리케이션의 대상별 인가를 별도로 설계해야 한다. 이 초안은 역할 분리·권한 부여·인가·검색 경로·동시성의 실제 시험 결과를 제공하지 않는다.

원고 ID: `editorial:block:200a17f6-7c5d-5718-a007-38dc23f910a9`. 참고: `editorial:reference:02ecb281-636f-5e6a-bb76-a4d50def6ab9`.

<a id="source-block-13"></a>

### 실행 전후에 남길 검토 기록

| 대상 | 확인할 것 | 이번 상태 |
| --- | --- | --- |
| 루틴 본문 | 대입인지 증가인지, 인자·영향 행 수를 어디서 읽는지 | 원고·정의문 대조 |
| 정상 호출 | 출력 p_rows와 별도 SELECT의 수량을 함께 기록 | 예상값만 있음 |
| 0행·NULL | 존재하지 않는 대상과 입력 거부 규칙을 분리 | 별도 미실행 계획 |
| 트랜잭션 | 외부 경계·오류 시 세션 상태·최종 정리 | SQL 초안, DB 미실행 |
| 권한·동시성 | DB 역할·대상별 인가·트리거·동시 업데이트 | 미검증 |

자체 작성 교육용 자료. 각 행의 반환값과 남은 상태를 함께 확인한다.

원고 ID: `editorial:block:6c32d6c0-0993-50ab-a4bc-11c92ce3c914`. 참고: 독자 교육 사례.

<a id="additional-cards"></a>

### 추가 복습 카드

| ID | 앞면 | 뒷면 |
| --- | --- | --- |
| FC5 | UPDATE 처리 행 수 1은 반드시 값이 달라졌다는 뜻인가? | 아니다. PostgreSQL에서는 같은 값을 대입한 처리 행도 셀 수 있다. 실제 조건·트리거와 함께 읽는다. |
| FC6 | 행 제약만으로 모든 매개변수 규칙을 검증했다고 볼 수 있는가? | 아니다. 어떤 행도 처리하지 않으면 행 제약 검사가 입력 계약을 대신하지 못할 수 있다. |

### 공유 SQL과 비어 있는 관찰 대장

새 [비교 SQL](routine-comparison-lab.sql)·[관찰 계획](observation-plan.json)·[검증 범위](verification.scope.json)은 C08에 한 번 저장하고 C16이 참조한다. 기존 example.sql과 초기 source.snapshot.json은 바꾸지 않았다. 현재 원고 포인터는 source.snapshot.v10.json에 별도로 고정해 예전 출처 포인터를 보존한다.

관찰 계획은 RP1–RP3 정상 호출 순서, 별도 RP4/RP5, 함수 결과 A–E, 환경·권한 사전 확인과 롤백 정리로 나눈다. 모두 미실행이며 관찰·증거는 비어 있다. SQL에 없는 RP2 직후 SELECT 같은 추가 관찰은 향후 별도 수동 단계로 기록한다. 서버 응답·행 수·오류·객체 제거를 관찰했다고 쓰지 않는다.

### 기술 원천과 출제기준의 경계

PostgreSQL 18 공식 자료의 관련 본문만 다시 읽었다. 정의·NULL 속성·ROW_COUNT·UPDATE 처리 행 수·권한·트랜잭션 규칙은 한정된 기술 참고다. 재고·대입값·가상 상품·입력 정책·예상표는 독자 교육 적용이며 실제 제품 정책이 아니다.

- `editorial:reference:b0a831ac-3bc0-5440-b1c5-c0c944eec71c` / P1: [PostgreSQL 18 — CREATE PROCEDURE](https://www.postgresql.org/docs/18/sql-createprocedure.html) — Synopsis; Description; sql_body; Notes. 2026-10-25 관련 본문 재확인. 공식 시험 범위·매핑 승인을 뜻하지 않는다.

- `editorial:reference:a11b6c86-e869-5af1-8b35-921783905b75` / P2: [PostgreSQL 18 — CALL](https://www.postgresql.org/docs/18/sql-call.html) — Description; Notes. 2026-10-25 관련 본문 재확인. 공식 시험 범위·매핑 승인을 뜻하지 않는다.

- `editorial:reference:180527ac-8637-51b1-874d-090b93b4daed` / P4: [PostgreSQL 18 — User-Defined Procedures §36.4](https://www.postgresql.org/docs/18/xproc.html) — procedure/function differences. 2026-10-25 관련 본문 재확인. 공식 시험 범위·매핑 승인을 뜻하지 않는다.

- `editorial:reference:21b2f7da-c67a-53c2-8f62-7f4ef2317757` / P5: [PostgreSQL 18 — ROLLBACK](https://www.postgresql.org/docs/18/sql-rollback.html) — Description. 2026-10-25 관련 본문 재확인. 공식 시험 범위·매핑 승인을 뜻하지 않는다.

- `editorial:reference:02ecb281-636f-5e6a-bb76-a4d50def6ab9` / RT-PG18-PROCEDURE: [PostgreSQL 18 — CREATE PROCEDURE](https://www.postgresql.org/docs/18/sql-createprocedure.html) — Argument modes; SECURITY INVOKER/DEFINER. 2026-10-25 관련 본문 재확인. 공식 시험 범위·매핑 승인을 뜻하지 않는다.

- `editorial:reference:cd1f82ae-6c56-5fcd-a858-fd760096f2be` / RT-PG18-XPROC: [PostgreSQL 18 — User-Defined Procedures](https://www.postgresql.org/docs/18/xproc.html) — §36.4: function/procedure distinctions. 2026-10-25 관련 본문 재확인. 공식 시험 범위·매핑 승인을 뜻하지 않는다.

- `editorial:reference:bb4e3dd2-1d33-5620-b3c8-31657fc45f10` / RT-PG18-DIAGNOSTICS: [PostgreSQL 18 — PL/pgSQL Basic Statements](https://www.postgresql.org/docs/18/plpgsql-statements.html) — §41.5.5: GET DIAGNOSTICS / ROW_COUNT. 2026-10-25 관련 본문 재확인. 공식 시험 범위·매핑 승인을 뜻하지 않는다.

- `editorial:reference:041dfb6a-88e9-5a4a-99a9-81150be6d501` / RT-PG18-UPDATE: [PostgreSQL 18 — UPDATE](https://www.postgresql.org/docs/18/sql-update.html) — Outputs. 2026-10-25 관련 본문 재확인. 공식 시험 범위·매핑 승인을 뜻하지 않는다.

- `editorial:reference:6b6844fa-cee6-5f6f-b118-10e1809b4355` / RT-PG18-TRANSACTION: [PostgreSQL 18 — PL/pgSQL Transaction Management](https://www.postgresql.org/docs/18/plpgsql-transactions.html) — §41.8: transaction control and call-stack restrictions. 2026-10-25 관련 본문 재확인. 공식 시험 범위·매핑 승인을 뜻하지 않는다.

- `editorial:reference:8f6f9589-e345-5019-a08c-009c0572e4a7` / RT-PG18-FUNCTION: [PostgreSQL 18 — CREATE FUNCTION](https://www.postgresql.org/docs/18/sql-createfunction.html) — STRICT / CALLED ON NULL INPUT; SECURITY INVOKER/DEFINER. 2026-10-25 관련 본문 재확인. 공식 시험 범위·매핑 승인을 뜻하지 않는다.

- `editorial:reference:c2b7c1a4-3692-526b-9f71-78d9a678e063` / RT-PG18-COALESCE: [PostgreSQL 18 — Conditional Expressions](https://www.postgresql.org/docs/18/functions-conditional.html) — §9.18.2 COALESCE. 2026-10-25 관련 본문 재확인. 공식 시험 범위·매핑 승인을 뜻하지 않는다.

출제기준 버전·PDF 위치는 module.json의 기존 programme·conceptBinding·mappingReferences에서 승계했다. 공식 PDF 재판독·재해시·매핑 승인을 수행하지 않았다. PROPOSED/UNRESOLVED이며 확정 출제범위로 표시하지 않는다. 전문가·저작권·정식 온톨로지/매핑·운영 공개 HOLD.
