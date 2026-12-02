# 관계형 데이터 모델

정의역·튜플·집합으로 된 관계를 SQL 표현과 구분하기

모듈 `editorial:20261024:relational-math-model:1` / 저장소 원고 draft-1 / 후보 C10 정의 draft-2 / ko-KR

정보처리기사 · 전문가 검토 HOLD · 권리 UNKNOWN/확인 HOLD · 정식 온톨로지·매핑 승인 HOLD · 운영 공개 HOLD

기존 통합 교재의 독자 집필 원고·보강 사례를 재사용했다. 원고의 기존 ID를 유지하며 신규 집필로 중복 집계하지 않는다.

<a id="objectives"></a>
## 학습목표

- LO1: 정의역에서 값을 고른 튜플과 튜플 집합인 관계를 설명한다.
- LO2: 관계 원소의 순서와 튜플 내부 자리의 의미를 구분한다.
- LO3: SQL의 중복·정렬 동작과 수학적 관계를 자동 동일시하지 않는다.

<a id="concept"></a>
## 개념 설명과 사례

<a id="block-1"></a>
### 값을 고를 범위를 먼저 정한다

Codd의 관계 설명은 주어진 정의역들에서 값을 취한 튜플의 집합을 사용한다. 이 단원은 두 정의역 D_member와 D_course를 두고 (member, course) 순서로 쓴다. 가능한 모든 쌍의 집합 D_member × D_course에서 일부를 고른 관계 R을 생각하면 된다.

<a id="block-2"></a>
### 튜플 안의 자리와 관계 원소의 나열 순서는 다르다

자체 예제에서 (M1, C1)의 첫 값은 회원, 둘째 값은 과정이다. 자리를 바꾼 (C1, M1)은 같은 뜻으로 읽을 수 없고 주어진 정의역에도 맞지 않는다. 반면 관계 R의 원소 두 개를 화면에서 어느 줄에 먼저 적는지는 R 자체를 바꾸지 않는다.

<a id="block-3"></a>
### 같은 튜플을 다시 적어도 집합은 늘지 않는다

R을 {(M1, C1), (M2, C2)}로 두면 같은 (M1, C1)을 다시 나열해도 서로 다른 원소는 두 개다. 정의역에서 가능한 조합이 네 개라고 R이 네 개 모두를 포함해야 하는 것은 아니다. 아래 Python set 예제는 이 가상 수학 사례를 계산하는 보조 수단이다.

<a id="block-4"></a>
### SQL 테이블과 완전히 같은 동작이라고 가정하지 않는다

PostgreSQL의 SELECT는 중복을 유지할 수 있고 DISTINCT는 중복 제거를 지정한다. 정렬하지 않은 결과의 표시 순서도 의존할 대상이 아니다. SQL 테이블·키·NULL·쿼리 동작 전체를 여기의 관계 정의와 동일시하지 않는다. 기존 테이블·PK·FK 원고는 SQL 입문 보충으로 따로 두고, 이 예제는 NULL을 정의역에 포함하지 않는다.

<a id="block-5"></a>
### 자체 작성 수학 예제

| 대상 | 내용 | 구분 |
| --- | --- | --- |
| D_member | {M1, M2} | 회원 값을 고르는 범위 |
| D_course | {C1, C2} | 과정 값을 고르는 범위 |
| 가능한 모든 쌍 | {(M1,C1),(M1,C2),(M2,C1),(M2,C2)} | 두 정의역의 곱 |
| 관계 R | {(M1,C1),(M2,C2)} | 가능한 쌍 가운데 선택된 원소 집합 |

<a id="block-6"></a>
### 표현 변경과 의미 변경

| 조작 | R에 대한 판단 | 이유 |
| --- | --- | --- |
| 두 원소의 화면 표시 순서 변경 | 같은 관계 | 집합 원소의 나열 순서가 바뀜 |
| (M1,C1)을 한 번 더 나열 | 원소 수는 여전히 2 | 같은 집합 원소의 반복 |
| (M1,C1)을 (C1,M1)로 바꿈 | 주어진 정의역·자리 규칙 위반 | 튜플 내부 자리의 의미가 다름 |
| (M1,C2)를 새로 추가 | 새 관계, 원소 수 3 | 다른 튜플이 추가됨 |

<a id="block-7"></a>
### 관계 모델과 SQL 입문을 나누어 읽기

| 관점 | 수학 예제 | SQL 비교 참고 |
| --- | --- | --- |
| 중복 | 같은 튜플의 반복은 새 집합 원소가 아님 | SELECT ALL / DISTINCT의 차이를 별도 확인 |
| 표시 순서 | 관계 원소를 어느 줄에 적는지로 R이 바뀌지 않음 | 필요한 출력 정렬은 ORDER BY로 지정 |
| 제약 이론 | 이번에는 정의역과 튜플 집합만 다룸 | PK·FK·NULL·정규화 전체는 별도 원고 범위 |

<a id="block-8"></a>
### 관계 집합의 보조 계산

[relation_example.py](relation_example.py)에 원문과 마지막 개행을 저장했다.

```python
from itertools import product

members = {"M1", "M2"}
courses = {"C1", "C2"}
observations = [("M1", "C1"), ("M1", "C1"), ("M2", "C2")]
relation = set(observations)

def in_domains(pair):
    return len(pair) == 2 and pair[0] in members and pair[1] in courses

results = {
    "observed_rows": len(observations),
    "relation_members": len(relation),
    "cartesian_product_members": len(set(product(members, courses))),
    "repeat_does_not_change_set": relation | {("M1", "C1")} == relation,
    "reorder_does_not_change_set": set(reversed(observations)) == relation,
    "all_members_in_domains": all(in_domains(t) for t in relation),
    "swapped_pair_is_valid": in_domains(("C1", "M1")),
}
for name, value in results.items():
    print(name, value)
```

- Python set은 사례의 원소 수·집합 동일성을 계산하기 위한 도구다. DBMS 실행이나 모든 관계 이론의 구현을 뜻하지 않는다.
- SQL SELECT의 실행 결과를 Python 계산으로 검증했다고 표현하지 않는다.

<a id="block-9"></a>
### 원고에 기록된 실행 근거

이 블록은 원본 교재의 **과거 실행 기록**이다. 원본 JSON은 source.snapshot.json에 그대로 보존했다. 현재 실행 범위와 결과는 [execution.receipt.json](execution.receipt.json)에 별도로 기록한다. 원본의 PASSED·executedInThisRevision 값은 이번 저장소 작업의 실행 판정이 아니다.

## 현재 검증과 해석의 경계

Python 집합 예제의 현재 관찰은 별도 영수증에서 확인한다. 관찰 입력 3개와 서로 다른 관계 원소 2개를 구분한다. SQL의 중복 제거·정렬 설명은 PostgreSQL 18 기술 문서를 참고했으며 SQL을 실행한 결과가 아니다.

SQL 테이블·키 입문 보충 원고는 이 단원의 수학적 정의와 별개다. 표제 유사성만으로 다른 자격 트랙의 데모 개념과 동일시하지 않는다.

## 혼동하기 쉬운 점

- 같은 튜플을 다시 적으면 관계의 원소 수가 증가한다고 생각하기.
- 관계 원소의 표시 순서와 튜플 내부 자리를 같은 문제로 보기.
- 정의역 곱의 모든 조합을 항상 저장해야 한다고 보기.
- SQL 구현의 모든 동작이 관계의 수학적 성질과 같다고 가정하기.

<a id="review-cards"></a>
## 복습 카드

| 카드 | 앞면 | 뒷면 |
| --- | --- | --- |
| FC1 | 이번 단원의 관계 R이란? | 각 자리의 정의역에 맞는 튜플들의 집합. |
| FC2 | 관계 원소를 다시 나열하면? | 같은 튜플이면 새 집합 원소가 늘지 않는다. |
| FC3 | 튜플 자리와 관계 원소 표시 순서의 차이? | 전자는 값의 역할에 관계하고 후자는 집합의 나열 표현이다. |
| FC4 | 기존 SQL 테이블·키 원고와의 관계? | 구현 입문 보충으로 분리해 읽고 이 수학적 정의와 자동 동일시하지 않는다. |

<a id="practice"></a>
## 연습과 실습

[practice.ko.json](practice.ko.json)의 6문항과 1실습을 풀고 [answers.ko.md](answers.ko.md)로 근거를 비교한다.

문항 12점과 실습 8점은 교육용 편집 배점이다. 자동 채점·합격선·역량 판정·학습자 evidence 쓰기는 없다.

<a id="ontology"></a>
## 온톨로지와 출제기준 참조

| 후보 | 판·모드 | 물리 PDF 위치 | 연결 수준 | 현재 상태 |
| --- | --- | --- | --- | --- |
| M10 | 2026 필기 | 5쪽 | LEAF | PROPOSED / UNRESOLVED / HOLD |
| M20 | 2027-2029 필기 | 5쪽 | LEAF | PROPOSED / UNRESOLVED / HOLD |

후보 정의·판·근거 위치는 PR31 고정 기록에서 승계했다. 공식 PDF 재취득·재해시·본문 대조는 이번에 수행하지 않았다. 원천 위치 확인은 공식 매핑·출제범위 승인과 다르다.

C10의 LEAF와 C11의 DETAIL 연결을 합치지 않는다. 2026년 두 세부항목의 인쇄 번호가 모두 1.인 상태도 형제 위치로 구분한다. 2027–2029 판의 번호를 구판에 덮어쓰지 않는다.

[짝 모듈](../c11/lesson.ko.md)은 수학적 데이터 모델과 모델링 활동의 차이를 읽는 보충 링크다. 정식 선수 학습 관계 승인이 아니다.

## 출처와 독자 집필 구분

기술 원천의 관련 절을 읽고 의미를 요약했다. 가상 회원·과정·신청 데이터, 문제·해설·카드·실습은 기존 독자 집필 자료다. 공식 기준 문장·기출문제·논문 그림·문서 예제를 복제하지 않았다. 권리 주체·허가·공개 권한은 아직 확인되지 않았다.

| 기술 자료 | 근거 위치 | 용도 |
| --- | --- | --- |
| [RM1](https://www.seas.upenn.edu/~zives/03f/cis550/codd.pdf) | §1.3, printed p.379 / PDF physical p.3 | 제한된 기술 참고 / 공식 매핑 승인 아님 |
| [PG1](https://www.postgresql.org/docs/18/tutorial-concepts.html) | §2.2 | 제한된 기술 참고 / 공식 매핑 승인 아님 |
| [PG2](https://www.postgresql.org/docs/18/queries-select-lists.html) | §7.3.3 DISTINCT / ALL | 제한된 기술 참고 / 공식 매핑 승인 아님 |
| [PG3](https://www.postgresql.org/docs/18/queries-order.html) | §7.5 | 제한된 기술 참고 / 공식 매핑 승인 아님 |

단원·내용 블록·문제·카드·실습별 원본 편집 ID·snapshot 포인터·해시는 [module.json](module.json)과 [source.snapshot.json](source.snapshot.json)에 연결했다. 학습목표 연결은 AI 편집 제안이다.


---

## draft-2 원고 보완 — 2026-10-25

위 본문은 draft-1의 원문이다. 이전 시점·문항 수·배점·실행 표기는 당시 기록으로 남겼다. 기존 코드·SQL·데이터·실행기·실행 receipt·source snapshot과 문항/실습/루브릭은 보존하고 아래 추가분과 현재 메타데이터를 함께 읽는다.

### 추가 목표 LO4

NULL 없는 관계의 차수·카디널리티·선택·투영·결합 결과를 계산하고 SQL의 중복 유지와 구분한다.

### 추가 목표 LO5

일반 비교·IS NULL·WHERE·DISTINCT의 NULL 처리 문맥을 구분하고 표본 유일성을 키 제약으로 단정하지 않는다.

<a id="source-block-10"></a>

### 같은 수강 자료를 수학적 관계와 SQL로 읽기

이번 수학 예제는 학생 영역 {s1,s2,s3}과 과정 영역 {A,B}를 정하고, 두 영역의 곱집합 중 네 튜플을 고른 R이다. R={(s1,A),(s1,B),(s2,A),(s3,B)}이며 NULL과 중복 튜플을 허용하지 않는다. 속성은 student와 course 두 개이므로 차수는 2, 튜플 수인 카디널리티는 4다. 표의 표시 순서는 관계의 의미가 아니다.

SQL 예제는 같은 이름의 열을 가진 VALUES 입력을 사용한다. SQL 출력이 항상 이 수학적 집합과 같은 중복 규칙을 가진다고 가정하지 않는다. 이 단원은 수학적 관계 C10의 개념 연결을 보강하며, 별도의 SQL 테이블·키 입문 단원이나 C11 데이터 모델링 단원을 합치지 않는다.

원고 ID: `editorial:block:c3009bc0-752d-5ca9-93e2-a4828a832df7`.

<a id="source-block-11"></a>

### 자체 수강 관계 R

| student | course |
| --- | --- |
| s1 | A |
| s1 | B |
| s2 | A |
| s3 | B |

자체 작성 교육용 예제. 집합 결과·SQL 행 중복·NULL 판정을 구분한다.

원고 ID: `editorial:block:edc39703-89e0-544c-a366-ddbd48f90c74`.

<a id="source-block-12"></a>

### 선택·투영·곱집합·결합을 직접 계산

| 연산 | 결과 또는 수 | 읽는 기준 |
| --- | --- | --- |
| 차수 / 카디널리티 | 2 / 4 | 속성 수와 튜플 수 |
| course=A인 튜플 선택 | {(s1,A),(s2,A)} · 2튜플 | 조건에 맞는 튜플을 고름 |
| course 속성에 투영 | {(A),(B)} · 2튜플 | 속성을 고르고 같은 결과 튜플을 한 번만 포함 |
| R × {active,cancelled} | 8튜플 · 차수 3 | 4×2 조합. 상태 속성을 추가한 새 결과 |
| 과정 C={(A,DB),(B,NET)}과 course로 결합 | 4튜플 · student,course,title | A의 DB, B의 NET를 붙임. 일치한 course는 한 번만 표시 |

자체 작성 교육용 예제. 집합 결과·SQL 행 중복·NULL 판정을 구분한다.

원고 ID: `editorial:block:e284d14e-1e4f-54e2-96ab-ed56d59053af`.

<a id="source-block-13"></a>

### SQL에서 열만 고르면 같은 값이 여러 행 남을 수 있다

Q1 SELECT course의 출력은 A,A,B,B 네 행이다. 수학적 투영의 두 튜플과 구분한다. Q2 SELECT DISTINCT course는 두 행 A,B만 남긴다. SQL의 일반 SELECT는 중복을 유지하고 DISTINCT는 선택된 출력 열 전체를 기준으로 중복을 제거한다.

Q3은 입력에 (s2,A)를 한 번 더 넣어 다섯 행을 만든다. 수학적 R에 동일 튜플을 다시 합쳐도 집합의 크기는 4지만, 이 SQL 입력은 다섯 행이다. Q4의 DISTINCT student,course는 네 행이 된다. DISTINCT를 쓰는 것만으로 기본 자료의 중복 원인·키·업무 제약이 교정된 것은 아니다.

이 실습은 비교할 결과를 안정적으로 표시하려고 ORDER BY를 명시했다. ORDER BY 없는 실행에서 우연히 같은 순서가 나와도 그 관찰을 정렬 계약으로 삼지 않는다.

원고 ID: `editorial:block:b53d1603-ead7-5bae-bca5-dc8f12766635`.

<a id="source-block-14"></a>

### 실행한 SQL별 입력·출력 비교

| 사례 | 핵심 | 관찰한 출력 |
| --- | --- | --- |
| Q1 | 일반 SELECT는 중복을 유지 | [["A"], ["A"], ["B"], ["B"]] |
| Q2 | DISTINCT 투영 | [["A"], ["B"]] |
| Q3 | 중복 튜플을 포함한 SQL 입력 | [["s1", "A"], ["s1", "B"], ["s2", "A"], ["s2", "A"], ["s3", "B"]] |
| Q4 | 전체 출력 열로 DISTINCT | [["s1", "A"], ["s1", "B"], ["s2", "A"], ["s3", "B"]] |
| Q5 | 다중 매칭 JOIN | [["s1", "A", "DB"], ["s1", "A", "DB2"], ["s1", "B", "NET"], ["s2", "A", "DB"], ["s2", "A", "DB2"], ["s3", "B", "NET"]] |
| Q6 | 제목을 버리고 DISTINCT하면 매칭 차이가 숨겨짐 | [["s1", "A"], ["s1", "B"], ["s2", "A"], ["s3", "B"]] |

자체 작성 교육용 예제. 집합 결과·SQL 행 중복·NULL 판정을 구분한다.

원고 ID: `editorial:block:e3489da2-c59e-5ad3-9e5b-3c8ebd1361d0`.

<a id="source-block-15"></a>

### JOIN 결과가 늘면 매칭 규칙을 먼저 읽는다

Q5는 과정 자료를 (A,DB),(A,DB2),(B,NET)로 바꾼다. A 수강 두 건이 각각 A의 두 제목과 맞아 4행, B 수강 두 건은 각각 1행이어서 합계 6행이다. 수강 건수가 늘었다는 뜻이 아니라 이 결합 조건의 매칭 쌍이 늘었다는 뜻이다.

Q6에서 제목을 출력하지 않고 DISTINCT student,course를 적용하면 다시 네 행만 보인다. 그러나 A에 제목이 둘이라는 원래의 차이는 해결되지 않고 결과에서 가려진다. 한 과정에 제목 하나만 있어야 하는 규칙이라면 그 제약·자료·결합 조건을 별도로 확인한다.

이 사례에서 student 단독은 s1이 반복되고 course 단독도 반복된다. 한 학생의 한 과정 수강은 최대 한 건이라는 교육 계약을 채택하면 (student,course)를 식별 기준으로 삼을 수 있다. 관찰한 표본이 우연히 유일하다는 사실만으로 향후 모든 허용 상태의 후보키를 증명할 수는 없다. 실제 수강 회차를 허용하면 계약과 키가 달라질 수 있다.

원고 ID: `editorial:block:7bf2a83b-4308-500d-a94b-2680928f5226`.

<a id="source-block-16"></a>

### NULL을 찾는 검사와 미확정 비교를 나눈다

성적 입력은 (s1,90),(s2,NULL),(s3,0),(s4,NULL)이다. NULL은 이 사례에서 점수 미확정 표시이며 0점과 구분한다. score=NULL은 NULL 행을 찾는 조건이 아니다. Q7 결과는 0행, Q8 score IS NULL은 s2와 s4 두 행이다.

일반 비교가 NULL을 만나 미확정이 되면 NOT을 붙여도 TRUE가 되지 않는다. Q9 NOT(score=90)은 0점인 s3만 남긴다. Q10 score=90 OR NOT(score=90)도 s1과 s3만 남기므로 미확정 점수의 행을 모두 포함하지 않는다. WHERE에서 유지하는 것은 TRUE인 행이다.

Q11 DISTINCT score는 NULL 표시 한 행과 0·90을 남긴다. 중복 제거 문맥의 NULL 판정은 일반 등호 비교와 다르다. 따라서 NULL=NULL의 미확정 결과와 DISTINCT에서 여러 NULL 표시가 한 행으로 줄어드는 결과를 모순으로 읽지 않는다.

Q12의 SQLite 결과에서 1은 해당 검사식의 참이며 Python 수신값 None은 SQL NULL이다. 이 표현을 PostgreSQL의 불리언 출력 형식이라고 표시하지 않는다. 이 교육 예제는 문자열 "NULL"이나 빈 문자열을 SQL NULL로 변환하지 않는다.

원고 ID: `editorial:block:ef9c3857-f891-5185-af95-444483383eb9`.

<a id="source-block-17"></a>

### NULL 사례의 실제 SQLite 결과

| 사례 | 조건 또는 문맥 | 관찰한 출력 (JSON null은 SQL NULL) |
| --- | --- | --- |
| Q7 | = NULL은 NULL 찾기가 아님 | [] |
| Q8 | IS NULL로 NULL 검사 | [["s2"], ["s4"]] |
| Q9 | NOT도 UNKNOWN을 TRUE로 만들지 않음 | [["s3"]] |
| Q10 | p OR NOT p가 NULL 행을 포함하지 않음 | [["s1"], ["s3"]] |
| Q11 | DISTINCT의 NULL 중복 판정 | [[null], [0], [90]] |
| Q12 | 값 비교와 NULL 검사 구분 | [[null, 1, null, null]] |

자체 작성 교육용 예제. 집합 결과·SQL 행 중복·NULL 판정을 구분한다.

원고 ID: `editorial:block:d6a23654-1ec4-5b22-9f43-36732fecdbe5`.

<a id="source-block-18"></a>

### 학습 목표와 문제를 연결하고 의미가 다른 항목을 구분한다

두 추가 목표는 집합 연산의 결과 계산과 SQL의 중복·NULL·키 해석을 각각 다룬다. 본문·문항·실습을 C10 단원의 편집용 ID에 귀속하고 문항·실습의 목표 연결을 검토 제안으로 기록했다. 카디널리티, JOIN 결과 행 수, 업무상 수강 건수는 같은 숫자로 자동 합치지 않는다.

현재 기록은 콘텐츠를 검색·검토·교환할 수 있게 만드는 집필 구조다. C10과 SQL 보충 원고의 동일 개념 판정이나 공식 출제 항목 승격은 하지 않았다. 선수 학습·동일성·확장 관계의 정식 온톨로지 승인은 별도 검토가 필요하다.

원고 ID: `editorial:block:e4f963cf-9830-5aea-a79e-2e9a5fc67584`.

<a id="source-block-19"></a>

### 검증 범위: 집합 8건과 SQLite 12문장을 실행했다

Python 3.12.14의 집합 연산 8건과 SQLite 3.53.1의 SELECT 12문장을 메모리 DB에서 실행했다. 독립적으로 작성한 기대 튜플·행 목록과 대조해 총 20건이 일치했다. 기본 자료는 자체 작성한 작은 표본이며 영구 DB나 운영 자료를 사용하지 않았다.

relation-sql-cases.json에 입력·SQL·기대값, verify_relation_cases.py에 실행·대조 코드, relation-sql-validation.json에 판본·관찰값·파일 해시를 담았다. PostgreSQL 18 문서의 중복·조건·NULL 의미도 대조했지만 PostgreSQL에서는 실행하지 않았다. 이전 저장 프로시저·함수의 NOT_RUN 상태와 과거 실행 기록을 그대로 보존한다.

원고 ID: `editorial:block:f18d46f2-fd4e-5af7-8f0e-5fc191bd162d`.

<a id="source-block-20"></a>

### 직접 비교할 SELECT 12문장

```sql
-- 자체 작성 수강·성적 비교. SQLite에서 실행한 SELECT 12문장. PostgreSQL 미실행.

-- Q1 일반 SELECT는 중복을 유지
WITH r(student,course) AS (VALUES ('s1','A'),('s1','B'),('s2','A'),('s3','B')) SELECT course FROM r ORDER BY course;

-- Q2 DISTINCT 투영
WITH r(student,course) AS (VALUES ('s1','A'),('s1','B'),('s2','A'),('s3','B')) SELECT DISTINCT course FROM r ORDER BY course;

-- Q3 중복 튜플을 포함한 SQL 입력
WITH r(student,course) AS (VALUES ('s1','A'),('s1','B'),('s2','A'),('s3','B'),('s2','A')) SELECT student,course FROM r ORDER BY student,course;

-- Q4 전체 출력 열로 DISTINCT
WITH r(student,course) AS (VALUES ('s1','A'),('s1','B'),('s2','A'),('s3','B'),('s2','A')) SELECT DISTINCT student,course FROM r ORDER BY student,course;

-- Q5 다중 매칭 JOIN
WITH r(student,course) AS (VALUES ('s1','A'),('s1','B'),('s2','A'),('s3','B')), c(course,title) AS (VALUES ('A','DB'),('A','DB2'),('B','NET')) SELECT r.student,r.course,c.title FROM r JOIN c ON r.course=c.course ORDER BY r.student,r.course,c.title;

-- Q6 제목을 버리고 DISTINCT하면 매칭 차이가 숨겨짐
WITH r(student,course) AS (VALUES ('s1','A'),('s1','B'),('s2','A'),('s3','B')), c(course,title) AS (VALUES ('A','DB'),('A','DB2'),('B','NET')) SELECT DISTINCT r.student,r.course FROM r JOIN c ON r.course=c.course ORDER BY r.student,r.course;

-- Q7 = NULL은 NULL 찾기가 아님
WITH g(student,score) AS (VALUES ('s1',90),('s2',NULL),('s3',0),('s4',NULL)) SELECT student FROM g WHERE score = NULL ORDER BY student;

-- Q8 IS NULL로 NULL 검사
WITH g(student,score) AS (VALUES ('s1',90),('s2',NULL),('s3',0),('s4',NULL)) SELECT student FROM g WHERE score IS NULL ORDER BY student;

-- Q9 NOT도 UNKNOWN을 TRUE로 만들지 않음
WITH g(student,score) AS (VALUES ('s1',90),('s2',NULL),('s3',0),('s4',NULL)) SELECT student FROM g WHERE NOT(score = 90) ORDER BY student;

-- Q10 p OR NOT p가 NULL 행을 포함하지 않음
WITH g(student,score) AS (VALUES ('s1',90),('s2',NULL),('s3',0),('s4',NULL)) SELECT student FROM g WHERE score = 90 OR NOT(score = 90) ORDER BY student;

-- Q11 DISTINCT의 NULL 중복 판정
WITH g(student,score) AS (VALUES ('s1',90),('s2',NULL),('s3',0),('s4',NULL)) SELECT DISTINCT score FROM g ORDER BY CASE WHEN score IS NULL THEN 0 ELSE 1 END,score;

-- Q12 값 비교와 NULL 검사 구분
SELECT NULL = NULL, NULL IS NULL, NOT(NULL = 90), (NULL = 90) OR NOT(NULL = 90);

```

- 각 WITH의 입력은 그 문장에만 적용되는 자체 표본이다. 영구 테이블을 만들지 않는다.
- 검증 프로그램은 같은 사례 파일의 SQL을 한 문장씩 실행해 전체 결과 행을 비교했다.
- PostgreSQL은 실행하지 않았다. Q11은 NULL 표시를 먼저 보이도록 CASE 정렬을 명시했다.

원고 ID: `editorial:block:1fad11b3-ba7f-5007-90f5-23065c61d0cd`.

<a id="source-block-21"></a>

### 이번 관계·SQL 비교 실행 기록

**이전 원고 실행 기록.** source.snapshot.v12.json에 원형을 보존했다. 원고의 passed·해시를 현재 실행 근거로 재사용하지 않는다. 이번 관계/SQL 비교와 통합 사례는 각각 별도 receipt를 따른다. 이전 코드·실습은 재실행하지 않았다.


<a id="source-block-22"></a>

### 통합 사례 3: 결합의 매칭 결과로 허용 후보를 읽기

권한 SQL은 document의 개설반에 enrollment를 연결하고, 같은 학습자와 같은 자료의 document_grant를 연결한다. 요청 문서 ID·신뢰된 학습자 ID·ACTIVE·allowed=1을 모두 제한한다. ID 두 값은 SQL 문자열에 이어 붙이지 않고 ? 매개변수로 전달한다.

이 표의 키 제약 아래에서는 한 학습자·자료 요청에 여러 허용 행이 생기지 않도록 구성했다. 읽기 함수도 결과가 정확히 한 행일 때만 본문을 조회한다. DISTINCT로 여러 행을 감춰 허용 판단을 맞추는 구성은 쓰지 않는다. SELECT에서 본문이나 타인의 학습 자료를 가져오지 않는다.

s1·DOC-0001은 한 매칭 행, s1·DOC-0002와 s2·DOC-0001은 0행이다. 거절 원인이 수강 취소인지 배정 값인지 설명하는 것은 교육 표의 내부 분석이며 외부 실패 응답에는 이 상세 이유를 추가하지 않았다.

원고 ID: `editorial:block:a204e8cc-c823-5114-a61b-7a3acf5ad7a3`.

<a id="source-block-23"></a>

### 조건을 AND로 읽는 세 요청

| 학습자·자료 | 해당 개설반 수강 | 자료 허용 값 | 매칭 행 / 응답 |
| --- | --- | --- | --- |
| s1 / DOC-0001 | O1 ACTIVE | 1 | 1행 / OK |
| s1 / DOC-0002 | O2 CANCELLED | 1 | 0행 / NOT_AVAILABLE |
| s2 / DOC-0001 | O1 ACTIVE | 0 | 0행 / NOT_AVAILABLE |

통합 교육 사례의 자체 규칙·입력·관찰값이다. 운영 정책·정식 온톨로지 승인이 아니다.

원고 ID: `editorial:block:8d7dceab-d723-5cc2-b5ab-624306c293aa`.

<a id="additional-cards"></a>

### 추가 복습 카드

| ID | 앞면 | 뒷면 |
| --- | --- | --- |
| FC5 | 관계의 차수와 카디널리티는? | 차수는 속성 수, 카디널리티는 튜플 수다. 이 R은 2와 4다. |
| FC6 | 집합의 투영과 일반 SQL SELECT의 중복 규칙은? | 집합 투영은 중복 튜플을 포함하지 않는다. 일반 SELECT는 중복을 유지하며 DISTINCT의 비교 대상은 출력 열 전체다. |
| FC7 | NULL 비교와 NULL 검사는? | 일반 비교의 미확정 결과와 IS NULL 검사를 구분한다. WHERE는 TRUE인 행만 남긴다. |
| FC8 | 표본 유일성과 키 제약의 차이는? | 현재 표본의 관찰과 모든 허용 상태를 제한하는 계약은 다르다. 키에는 식별과 최소성 검토가 필요하다. |
| FC9 | CAP 권한 결합이 의도와 달리 여러 행을 반환할 때 DISTINCT를 붙여 한 행으로 만들면 원래 제약 문제가 해결됐다고 볼 수 있는가? | 없다. 제약·매칭 조건의 원인을 검토해야 하며 이 읽기 함수는 정확히 한 행일 때만 본문을 조회한다. |

### 통합 사례와 현재 실행의 경계

[공유 학습 본문](../document-read-case/lesson.ko.md)·[공유 실습](../document-read-case/practice.ko.json)·[공유 해설](../document-read-case/answers.ko.md)·[현재 실행](../document-read-case/execution.receipt.json)을 참조한다. 여섯 후보의 교육용 연결 제안이며 공식 선수/동일성 관계나 제품 인가 정책이 아니다. C10/C11의 추가 부분만 이번 모듈에 반영했고 다른 네 모듈의 추가 반영은 별도다.

공유 사례는 원고의 읽기 함수·표 정의를 보존하고 공개된 표·결과에서 입력·실행기를 재구성했다. 원래 보지 못한 테스트 파일과 같은 바이트/해시라고 주장하지 않는다. 현재 메모리 DB 요청 18회·제약 거절 6건을 별도 receipt에 기록했다. 실제 인증·HTTP·동시 철회 원자성·운영 DB는 검증하지 않았다.

[관계/SQL 사례](relation-sql-cases.json)·[SELECT 파일](relation-comparison.sql)·[실행기](verify_relation_cases.py)·[현재 관찰](relation-sql.receipt.json)은 집합 8건·SQLite SELECT 12문장이다. S7/S8의 원래 테스트 입력은 source receipt에 없으므로 명시적인 새 정의역 반례를 사용했다. 관계 이론 전체·모든 DBMS의 증명이 아니며 PostgreSQL은 미실행이다.

### 원천 사실과 독자 교육 설명

추가 기술 참고는 SQL 중복·NULL·WHERE·JOIN과 SQLite 외래 키의 한정된 규칙이다. 표본·스키마·입력·실습·반례는 독자 교육 자료다. 이전 기술 출처 기록은 당시 시점을 유지하고 새 관련 참고의 확인 범위만 따로 기록한다.

- `editorial:reference:acc91028-fcf3-581c-8d9e-fe576023252f` / REL-PG18-SELECT: [PostgreSQL 18 — SELECT](https://www.postgresql.org/docs/18/sql-select.html) — Description steps 6–8; DISTINCT. 2026-10-25 관련 본문 확인. 공식 시험 매핑 승인이 아니다.

- `editorial:reference:4a4faf0d-fcc4-5d80-a4f5-3c4316a00910` / REL-PG18-COMPARISON: [PostgreSQL 18 — Comparison Functions and Operators](https://www.postgresql.org/docs/18/functions-comparison.html) — §9.2 ordinary comparisons and IS NULL. 2026-10-25 관련 본문 확인. 공식 시험 매핑 승인이 아니다.

- `editorial:reference:2a2b5665-1b7a-58b3-ad13-fe59a225afca` / REL-PG18-WHERE: [PostgreSQL 18 — Table Expressions](https://www.postgresql.org/docs/18/queries-table-expressions.html) — §7.2.1 joins; §7.2.2 WHERE. 2026-10-25 관련 본문 확인. 공식 시험 매핑 승인이 아니다.

- `editorial:reference:efbb561a-3893-5ec0-a0ef-6b6b37efe076` / REL-SQLITE-SELECT: [SQLite — SELECT](https://www.sqlite.org/lang_select.html) — §2.1 joins; §2.3 WHERE; §2.6 DISTINCT; §4 ORDER BY. 2026-10-25 관련 본문 확인. 공식 시험 매핑 승인이 아니다.

- `editorial:reference:3f87e682-c303-5b09-8cd9-9482bf075fc9` / REL-SQLITE-EXPR: [SQLite — SQL Language Expressions](https://www.sqlite.org/lang_expr.html) — §2 Operators and NULL. 2026-10-25 관련 본문 확인. 공식 시험 매핑 승인이 아니다.

기존 conceptBinding·programme·mappingReferences의 판·PDF 위치를 그대로 승계했다. 공식 PDF를 새로 판독·재해시하거나 출제범위를 승인하지 않았다. 매핑은 PROPOSED/UNRESOLVED이며 전문가·저작권·정식 온톨로지/매핑·운영 공개 HOLD다.
