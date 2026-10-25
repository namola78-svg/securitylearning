# LEFT JOIN의 조건 위치와 집계 단위 읽기

고정 교재47판의 기존 원고 재사용 · 신규 집필0 · 전문가/권리 확인/공식 매핑/공개 HOLD

아래 본문·문항·답안은 원형의 문장을 유지했다. 원문의 “이번 실행” 등 시점 표현은 당시 기록이며, 현재 재구성 실행 결과는 별도 execution.receipt.json에 기록한다. 이 자료는 정보처리산업기사의 편집 보충 읽기 제안이며 공식 출제/단원 소속 승인이 아니다.

원문에서 읽기 sourceUnitId와6문항 sourceUnitId가 다르다. 그 차이를 그대로 보존하고 소속·개념 동일성을 추론하지 않았다. [검토와 한계](README.ko.md)를 먼저 확인한다.

## 원문에 연결된 기존 목표

- `editorial:objective:97d60594-5389-52d0-ae02-c24d74d62efe`: SQL의 중복·정렬 동작과 수학적 관계를 자동 동일시하지 않는다.
- `editorial:objective:4c10da3a-015e-563d-bb65-41d3b425f547`: 일반 비교·IS NULL·WHERE·DISTINCT의 NULL 처리 문맥을 구분하고 표본 유일성을 키 제약으로 단정하지 않는다.

## 기존 본문4절

### 1. 원본 행과 결합 결과의 행을 나누어 읽기

자체 가상 데이터는 과정 3행과 수강 4행이다. C1에는 ACTIVE 2건·CANCELLED 1건, C2에는 CANCELLED 1건, C3에는 수강이 없다. reviewer의 R1·R2는 가상 표식이며 실제 사람이나 검토 완료 증거가 아니다.

과정 ID가 기본 키여도 수강과 결합한 결과에는 같은 과정 ID가 여러 번 나온다. J01은 과정 3개를 결과 5행으로 나타낸다. 결과의 반복을 원본 기본 키 중복이나 데이터 오류로 곧바로 해석하지 않는다.

### 2. 매칭 조건과 결과 필터의 위치를 비교하기

LEFT JOIN의 ON은 오른쪽 행과의 매칭 조건이다. 매칭되지 않은 왼쪽 행에는 오른쪽 열이 NULL인 결과 행이 붙는다. WHERE는 이 결과에서 조건이 참인 행만 남긴다. 이 설명은 SQL의 의미를 읽는 순서이며 물리 실행계획의 관찰이 아니다.

활성 수강만 ON에서 매칭하는 J02는 모든 과정을 남긴다. 같은 조건을 WHERE에 둔 J03은 C2·C3을 제외한다. OR e.id IS NULL을 더한 J04도 C2를 되살리지 못한다. C2는 E4와 이미 매칭됐고 E4가 필터에서 제외되었기 때문이다.

### 3. 집계 함수가 무엇을 세는지 열 이름까지 적기

J05의 COUNT(*)는 결합 결과 행을 세고 COUNT(e.id)는 NULL이 아닌 수강 식별자를 센다. e.id는 원본에서 NOT NULL이다. 따라서 C2·C3의 1·0은 각각 보존된 결과 행 1개와 활성 수강 매칭 0개라는 다른 수량이다.

C1의 COUNT(e.reviewer)=1은 reviewer 값이 기록된 활성 수강 행이 1개라는 뜻이다. 활성 수강 매칭은 2개다. 값의 존재를 실제 검토 완료·권한 승인·학습 성취로 바꾸어 읽지 않는다. 이 데이터의 NULL은 미기록으로 설정했지만 업무 의미를 다른 표에 자동 적용하지 않는다.

### 4. 원하는 출력 단위와 실행한 범위를 명시하기

활성 수강이 있는 과정만 필요하면 J06처럼 EXISTS로 존재를 판정할 수 있다. 바깥 courses의 각 행이 한 번씩 평가되고 원본 ID는 기본 키다. 활성 수강 2건을 가진 C1도 결과에는 한 번 나온다. 수강별 상세가 필요하면 그와 다른 출력 단위를 선택해야 한다.

이번 실습은 새 SQLite 메모리 DB의 자체 데이터와 SELECT 6개를 대조한다. PostgreSQL·실서비스·동시성·권한 검사·실행계획·성능을 실행하거나 측정한 결과가 아니다. 기존 예제의 실행 기록과 공개 보류 상태도 그대로 유지한다.

## 표시된 SQL과 결과6개

원본 fixture 파일의 바이트는 확보하지 못했다. 아래 SQL/반환 표는 고정 HTML에 표시된 값을 추출한 것이다. 표시 SQL SHA와 원문 선언 query SHA의 바이트 동일성을 승인하지 않는다.

### J01. 조건 없는 수강 결합

원래 ID: `editorial:sql-join-query:21cc66ea-4f97-54e6-855f-05fcb6905c8b`

```sql
SELECT c.id AS course_id, e.id AS enrollment_id, e.status, e.reviewer
FROM courses AS c LEFT JOIN enrollments AS e ON e.course_id=c.id
ORDER BY c.id,e.id;
```

표시 열: `["course_id", "enrollment_id", "status", "reviewer"]`

표시 결과: `[["C1", "E1", "ACTIVE", null], ["C1", "E2", "ACTIVE", "R1"], ["C1", "E3", "CANCELLED", "R2"], ["C2", "E4", "CANCELLED", null], ["C3", null, null, null]]`

### J02. ON에서 활성 수강만 매칭

원래 ID: `editorial:sql-join-query:8b537189-d396-5adc-a82a-c4ad9854a556`

```sql
SELECT c.id AS course_id, e.id AS enrollment_id, e.status, e.reviewer
FROM courses AS c LEFT JOIN enrollments AS e ON e.course_id=c.id AND e.status='ACTIVE'
ORDER BY c.id,e.id;
```

표시 열: `["course_id", "enrollment_id", "status", "reviewer"]`

표시 결과: `[["C1", "E1", "ACTIVE", null], ["C1", "E2", "ACTIVE", "R1"], ["C2", null, null, null], ["C3", null, null, null]]`

### J03. WHERE에서 활성 행만 통과

원래 ID: `editorial:sql-join-query:c846b1ae-9ee5-57c7-be02-0ae40c15f56d`

```sql
SELECT c.id AS course_id, e.id AS enrollment_id, e.status, e.reviewer
FROM courses AS c LEFT JOIN enrollments AS e ON e.course_id=c.id
WHERE e.status='ACTIVE'
ORDER BY c.id,e.id;
```

표시 열: `["course_id", "enrollment_id", "status", "reviewer"]`

표시 결과: `[["C1", "E1", "ACTIVE", null], ["C1", "E2", "ACTIVE", "R1"]]`

### J04. WHERE에 OR IS NULL을 덧붙인 반례

원래 ID: `editorial:sql-join-query:60ef9a39-f8cd-5b11-a232-32092d50051d`

```sql
SELECT c.id AS course_id, e.id AS enrollment_id, e.status, e.reviewer
FROM courses AS c LEFT JOIN enrollments AS e ON e.course_id=c.id
WHERE e.status='ACTIVE' OR e.id IS NULL
ORDER BY c.id,e.id;
```

표시 열: `["course_id", "enrollment_id", "status", "reviewer"]`

표시 결과: `[["C1", "E1", "ACTIVE", null], ["C1", "E2", "ACTIVE", "R1"], ["C3", null, null, null]]`

### J05. 행·수강 식별자·알려진 검토자 집계

원래 ID: `editorial:sql-join-query:d5a37ed9-53aa-5518-8394-ac0954410428`

```sql
SELECT c.id AS course_id, COUNT(*) AS join_rows,
       COUNT(e.id) AS active_enrollments, COUNT(e.reviewer) AS known_reviewers
FROM courses AS c LEFT JOIN enrollments AS e
  ON e.course_id=c.id AND e.status='ACTIVE'
GROUP BY c.id
ORDER BY c.id;
```

표시 열: `["course_id", "join_rows", "active_enrollments", "known_reviewers"]`

표시 결과: `[["C1", 2, 2, 1], ["C2", 1, 0, 0], ["C3", 1, 0, 0]]`

### J06. 활성 수강이 존재하는 과정만 한 번 반환

원래 ID: `editorial:sql-join-query:4c19fa13-b5a9-5115-a184-2f0ddb7bb745`

```sql
SELECT c.id AS course_id
FROM courses AS c
WHERE EXISTS (SELECT 1 FROM enrollments AS e
              WHERE e.course_id=c.id AND e.status='ACTIVE')
ORDER BY c.id;
```

표시 열: `["course_id"]`

표시 결과: `[["C1"]]`

## 기존 문항6개와 답안·해설

### SJQ01

원래 ID: `editorial:sql-join-question:362dfbca-64d0-5b95-b4cb-3ceadc2f289d`

J01은 몇 행을 반환하며 과정 C1은 몇 번 나타나는가? 결과 행 5개를 과정 5개로 읽는 풀이를 수강 식별자와 매칭 관계로 교정하라.

정답 예시: J01은 5행이고 C1은 3번 나타난다. C1에는 E1·E2·E3이 각각 매칭되고 C2에는 E4가 매칭된다. C3은 오른쪽 열이 NULL인 보존 행 1개다. 과정은 C1·C2·C3의 3개이며 결과 행 수와 다르다.

과정 ID가 반복돼도 원본 courses의 기본 키 중복을 뜻하지 않는다. 일대다 매칭으로 같은 왼쪽 행이 여러 결과 행에 기여했다. 실제 수강 행 4개와 미매칭 보존 행 1개를 분리한다.

답안 기준:

- 결과 5행·C1 3회·과정 3개를 구분한다.
- E1~E3의 일대다 매칭을 설명한다.
- C3의 NULL 보존 행을 실제 수강으로 세지 않는다.

원문 query 참조: J01

원문 단원 참조: `editorial:lesson:eaa41636-88b5-519e-aee5-dcd74d6a268f`

### SJQ02

원래 ID: `editorial:sql-join-question:60ce5b12-528b-56fd-96de-2514d069e411`

모든 과정을 남기면서 ACTIVE 수강만 연결하려고 한다. J02와 J03의 결과 행 수와 남는 과정 ID를 적고, 조건을 ON에서 WHERE로 옮겼을 때 C2·C3이 사라지는 이유를 설명하라.

정답 예시: J02는 4행으로 C1·C2·C3을 남기고 J03은 2행으로 C1만 남긴다. J02는 활성 수강과 매칭되지 않는 C2·C3을 NULL 확장 행으로 보존한다. J03의 WHERE는 C2의 CANCELLED 행과 C3의 NULL 확장 행을 모두 통과시키지 않는다.

읽기 순서는 개념적인 결합·NULL 확장·WHERE 필터다. 실행계획의 물리 수행 순서를 측정했다는 뜻은 아니다. 오른쪽 조건의 위치는 이 외부 결합에서 결과 의미를 바꾼다.

답안 기준:

- J02 4행·과정 3개, J03 2행·C1만을 적는다.
- ON의 매칭 조건과 WHERE의 결과 필터를 구분한다.
- CANCELLED와 NULL 비교가 각각 통과하지 않음을 설명한다.

원문 query 참조: J02, J03

원문 단원 참조: `editorial:lesson:eaa41636-88b5-519e-aee5-dcd74d6a268f`

### SJQ03

원래 ID: `editorial:sql-join-question:4d45b3d3-3f17-5472-ad08-a3f4d4ebaea7`

J04처럼 WHERE에 OR e.id IS NULL을 추가하면 J02와 같은 결과가 된다는 주장이 있다. C2와 C3의 차이를 반례로 들어 이 주장을 검토하라.

정답 예시: 같지 않다. J04는 C1의 활성 2행과 C3의 NULL 확장 1행, 총 3행이다. C2는 E4와 이미 매칭되어 e.id가 NULL이 아니다. E4는 CANCELLED라 두 조건을 모두 만족하지 못해 제외된다. J02는 ACTIVE를 ON에 두어 C2도 NULL 확장 행으로 남긴다.

오른쪽에 어떤 매칭 행도 없었던 C3과, 매칭 행이 있지만 원하는 상태가 아닌 C2는 다르다. 나중의 WHERE가 제거한 행을 LEFT JOIN이 다시 NULL 확장해 주지는 않는다.

답안 기준:

- J04 3행과 C2 누락을 찾는다.
- C2의 E4 실제 매칭과 C3의 미매칭을 구분한다.
- OR IS NULL이 ON 필터 이동의 일반 대체가 아님을 설명한다.

원문 query 참조: J02, J04

원문 단원 참조: `editorial:lesson:eaa41636-88b5-519e-aee5-dcd74d6a268f`

### SJQ04

원래 ID: `editorial:sql-join-question:b4894379-6274-504b-8abb-a75304d1d712`

J05의 C2·C3에서 join_rows=1인데 active_enrollments=0이다. 각 COUNT가 무엇을 세는지 설명하고, 실제 활성 수강이 1개 있다는 보고를 교정하라.

정답 예시: C2와 C3의 값은 각각 COUNT(*)=1, COUNT(e.id)=0, COUNT(e.reviewer)=0이다. COUNT(*)는 NULL 확장 결과 행도 센다. COUNT(e.id)는 NULL을 세지 않으며 이 데이터의 수강 ID는 원본에서 NOT NULL이므로 0은 활성 수강 매칭이 없다는 뜻이다.

오른쪽의 존재를 셀 때에는 원본에서 NULL이 허용되지 않는 매칭 식별자를 선택했는지 확인한다. NULL 허용 열을 세어 0이 나왔다고 매칭 자체가 없다고 일반화하면 J05의 C1처럼 다른 의미를 놓칠 수 있다.

답안 기준:

- C2·C3의 1·0·0을 정확히 적는다.
- 보존 행 수와 실제 오른쪽 매칭 수를 구분한다.
- e.id의 NOT NULL 전제를 명시한다.

원문 query 참조: J05

원문 단원 참조: `editorial:lesson:eaa41636-88b5-519e-aee5-dcd74d6a268f`

### SJQ05

원래 ID: `editorial:sql-join-question:5222d786-25c0-504d-b643-0806cbfc1816`

J05의 C1에서 active_enrollments=2이고 known_reviewers=1이다. 누락된 것은 수강 매칭인가, reviewer 값인가? 이 집계만으로 실제 검토 완료 수를 확정할 수 있는지도 설명하라.

정답 예시: C1은 활성 수강 E1·E2가 매칭되어 COUNT(e.id)=2다. E1의 reviewer는 NULL이고 E2는 R1이므로 COUNT(e.reviewer)=1이다. 적어도 이 표에서는 수강 매칭과 reviewer 값의 존재를 다르게 세고 있다. 검토 완료 상태·완료 시각·결과 증거는 없어 완료 수를 확정할 수 없다.

known_reviewers는 NULL이 아닌 reviewer 값의 개수라는 SQL 별칭이다. 업무적으로 승인된 검토 완료 지표가 아니다. 이 예제에서는 NULL이 미기록을 나타내도록 설정했지만, 실서비스에서 NULL의 업무 의미는 따로 정의해야 한다.

답안 기준:

- 활성 매칭 2개·NULL 아닌 reviewer 1개를 구분한다.
- E1의 reviewer NULL을 근거로 제시한다.
- 값 존재와 실제 검토 완료를 같은 것으로 단정하지 않는다.

원문 query 참조: J05

원문 단원 참조: `editorial:lesson:eaa41636-88b5-519e-aee5-dcd74d6a268f`

### SJQ06

원래 ID: `editorial:sql-join-question:c03e57eb-7550-5e43-b3bb-a013d435203d`

활성 수강이 하나 이상 있는 과정 ID만 한 번씩 필요하다. J03의 과정 ID를 그대로 나열한 결과와 J06을 비교하고, EXISTS 결과가 더 적은 이유 및 성능에 대해 말할 수 있는 범위를 설명하라.

정답 예시: J03의 과정 ID는 C1·C1로 2행이고 J06은 C1 1행이다. J06은 courses의 각 행에 대해 활성 수강의 존재 여부로 포함을 결정한다. 원본 courses.id가 기본 키이므로 여기서는 과정별 한 행이다. 반환 행 수 차이만으로 J06이 더 빠르다고 결론 내릴 수는 없다.

EXISTS의 역할은 일치하는 하위 행의 존재를 판정하는 것이다. 이 사례는 결과 의미를 대조했으며 실행계획·지연시간·데이터 규모별 성능을 측정하지 않았다. 업무가 원하는 출력 단위를 먼저 정한다.

답안 기준:

- J03 C1 2행과 J06 C1 1행을 비교한다.
- EXISTS와 바깥 courses 기본 키의 역할을 설명한다.
- 실행계획·성능 우위를 측정 없이 주장하지 않는다.

원문 query 참조: J03, J06

원문 단원 참조: `editorial:lesson:eaa41636-88b5-519e-aee5-dcd74d6a268f`

## 매칭·보존·필터·집계의 근거를 채우기

원래 ID: `editorial:sql-join-worksheet:c6f145f7-be60-5c30-b6a9-ad9d16d036c9`

- 과정별 원본 수강과 J01 결과의 매칭을 적는다.
- J02·J03·J04의 C2·C3 포함 여부를 서로 대조한다.
- J05의 세 COUNT가 세는 대상을 분리한다.
- J06의 출력 단위와 이 실험이 입증하지 않은 성능·업무 완료를 기록한다.

확인 기준:

- SQL·원본 데이터·결과 행을 같은 사례 코드로 연결한다.
- 실제 오른쪽 매칭과 NULL 확장 보존 행을 구분한다.
- 표본 결과를 실제 검토 완료·공식 범위 승인으로 확대하지 않는다.

내포 과제의 learnerState는 `NOT_OBSERVED`다. 별도 신규 실습이나 학습자 완료로 집계하지 않는다.

## 원문 기술 참고

- [SQLite SELECT](https://www.sqlite.org/lang_select.html): 2.1 FROM clause processing, 2.3 WHERE clause filtering · 원문 확인일 2026-10-25 · LEFT JOIN NULL extension and ON/WHERE semantics only
- [SQLite Built-in Aggregate Functions](https://www.sqlite.org/lang_aggfunc.html): 3 count(X), count(*) · 원문 확인일 2026-10-25 · Aggregate count definitions only
- [SQLite SQL Language Expressions](https://www.sqlite.org/lang_expr.html): 10 EXISTS operator · 원문 확인일 2026-10-25 · EXISTS truth value and row existence only

기술 참고는 원문 시점 기록이다. 이번 투영 작업에서 외부 원천·권리·공식 출제범위를 새로 검증하지 않았다. 원래 NOT_REVIEWED/UNKNOWN/HOLD와 canonicalId=null을 보존한다.
