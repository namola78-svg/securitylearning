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
