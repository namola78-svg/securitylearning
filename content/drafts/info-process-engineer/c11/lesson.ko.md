# 데이터 모델링

업무 문장을 개체·관계·제약의 표현으로 바꾸기

모듈 `editorial:20261024:data-modeling:1` / 저장소 원고 draft-1 / 후보 C11 정의 draft-1 / ko-KR

정보처리기사 · 전문가 검토 HOLD · 권리 UNKNOWN/확인 HOLD · 정식 온톨로지·매핑 승인 HOLD · 운영 공개 HOLD

기존 통합 교재의 독자 집필 원고·보강 사례를 재사용했다. 원고의 기존 ID를 유지하며 신규 집필로 중복 집계하지 않는다.

<a id="objectives"></a>
## 학습목표

- LO1: 개체·관계·속성을 업무 의미로 구분한다.
- LO2: 과정과 개설반처럼 구분해야 할 대상을 식별한다.
- LO3: 모델의 가정·제약과 변경 영향을 기록한다.
- LO4: 명시된 업무 규칙에서 함수 종속과 복합 식별 조합을 도출한다.
- LO5: 주어진 단일 후보키 사례를 2정규형과 3정규형 구조로 나누고 이유를 설명한다.
- LO6: 분해한 표의 재결합·중복·참조 누락 반례로 논리 모델을 점검한다.

<a id="concept"></a>
## 개념 설명과 사례

<a id="block-1"></a>
### 업무의 의미를 표현한다

Chen의 ER 모델은 개체·관계와 그 속성을 구분하는 관점을 제공한다. Microsoft의 EDM 설명도 저장 스키마와 분리한 개념적 개체·관계를 다룬다. 이 단원은 업무 문장을 개념 수준으로 정리하는 입문 연습이며 논리 설계·정규화·품질 검증 전체가 아니다.

<a id="block-2"></a>
### 가상 교실의 규칙을 먼저 읽는다

하나의 과정은 여러 시기에 개설될 수 있고 회원은 여러 개설반에 신청할 수 있다고 하자. 신청 하나는 회원 한 명과 개설반 하나를 반드시 가리킨다. 같은 회원이 같은 개설반에 중복 신청하는 것은 금지한다. 이들은 자체 작성한 업무 가정이며 실제 서비스 정책이 아니다.

<a id="block-3"></a>
### 과정과 개설반을 구분한다

과정 C1과 그 과정의 가을반 O1·봄반 O2는 다른 대상을 표현한다. 신청을 과정에만 연결하면 어느 시기의 반에 신청했는지 잃을 수 있다. 신청 상태는 회원 자체나 과정 제목의 속성으로 붙이기보다 그 신청과 연결해 의미를 설명한다.

<a id="block-4"></a>
### 표를 만든 뒤 놓친 질문을 검토한다

이름이 같은 회원을 구분하는 식별 기준, 신청의 필수 연결, 중복 금지 범위를 적는다. 재수강·반 이동·신청 취소 정책이 바뀌면 표현과 제약도 다시 본다. 이 개념 표만으로 실제 DB의 제약 집행이나 모델의 모든 품질 조건이 검증되지는 않는다.

<a id="block-5"></a>
### 자체 작성 개념 모델

| 대상 | 식별 예 | 속성·관계의 예 |
| --- | --- | --- |
| 회원 | M1, M2 | 이름. 동명이인은 다른 회원일 수 있음 |
| 과정 | C1 | 제목 |
| 개설반 | O1, O2 | 시기. 각 개설반은 과정 하나에 속함 |
| 수강신청 | E1, E2 | 상태. 회원 하나·개설반 하나를 필수로 가리킴 |

<a id="block-6"></a>
### 업무 규칙과 검토 질문

| 가상 규칙 | 모델에 남길 것 | 변경 때의 질문 |
| --- | --- | --- |
| 과정은 여러 시기에 개설 가능 | 과정과 개설반의 구분 | 새 개설반의 식별 기준은 무엇인가? |
| 회원은 여러 개설반 신청 가능 | 회원-신청-개설반 연결 | 회원별·반별 신청을 찾을 수 있는가? |
| 동일 회원·개설반 중복 신청 금지 | 중복 금지 조합의 범위 | 취소 후 재신청을 새 신청으로 남길지? |
| 신청의 회원·개설반은 필수 | 연결 누락을 허용하지 않는 가정 | 탈퇴·반 폐쇄 시 이력을 어떻게 보존할지? |

<a id="block-7"></a>
### 보강 사례: 수강신청 한 행의 의미부터 고정한다

다음 표는 한 시점의 현재 신청만 저장하는 자체 가상 사례다. 한 회원은 여러 개설반에 신청할 수 있지만 같은 개설반에는 한 번만 신청한다. 재신청 이력은 저장하지 않는다. 회원ID는 현재 회원명 하나를, 개설반ID는 과정ID 하나를, 과정ID는 현재 과정명 하나를 결정한다. 동명이인·같은 과정명은 허용한다. 이 규칙 외의 유일성은 가정하지 않는다.

표본 몇 행이 우연히 서로 다르다는 이유로 이름을 키로 정하지 않는다. 모든 허용 상태에 적용할 업무 규칙이 종속의 근거다. 여기서 X → Y는 X가 같은 두 행의 Y도 같아야 한다는 뜻이다. 이름 변경 이력을 저장한다면 시간에 관한 규칙과 식별 구조를 다시 설계해야 한다.

<a id="block-8"></a>
### 분해 전 신청 표 R

| 회원ID | 회원명 | 개설반ID | 과정ID | 과정명 | 신청상태 |
| --- | --- | --- | --- | --- | --- |
| M1 | 민 | O1 | C1 | SQL 기초 | 신청 |
| M2 | 준 | O1 | C1 | SQL 기초 | 대기 |
| M1 | 민 | O2 | C1 | SQL 기초 | 수강 |
| M2 | 준 | O3 | C2 | 네트워크 기초 | 신청 |

자체 작성한 가상 교육 자료. 실제 서비스·운영 데이터가 아니다.

<a id="block-9"></a>
### 이 사례의 함수 종속과 식별

| 종속 또는 조합 | 업무 의미 | 설계에서 볼 점 |
| --- | --- | --- |
| 회원ID → 회원명 | 회원 하나의 현재 이름 | 복합키의 일부에만 종속 |
| 개설반ID → 과정ID | 한 개설반은 과정 하나에 속함 | 복합키의 일부에만 종속 |
| 과정ID → 과정명 | 과정 하나의 현재 명칭 | 개설반을 거친 이행 종속 |
| (회원ID, 개설반ID) → 신청상태 | 상태는 회원과 반의 조합에 속함 | 어느 한 ID만으로는 상태를 결정하지 않음 |
| 유일한 후보키: (회원ID, 개설반ID) | 나머지 속성을 모두 결정하며 각 ID 단독은 부족 | 이 사례에 제시한 종속과 유일성 규칙을 전제로 함 |

자체 작성한 가상 교육 자료. 실제 서비스·운영 데이터가 아니다.

<a id="block-10"></a>
### 1NF에서 2NF, 3NF로 나누는 이유

이 사례는 한 칸에 해당 도메인의 값 하나를 담고, 과정1·과정2 같은 반복 열이 없다고 전제한다. 이를 1NF 출발점으로 삼는다. 한 칸에 여러 개설반 목록을 넣으면 같은 모형을 유지할 수 없다. 값을 어디까지 하나로 다룰지는 사용할 도메인과 업무 연산을 함께 정한다.

2NF 단계: 후보키 (회원ID, 개설반ID)의 일부에만 달린 정보를 분리한다. 회원(회원ID, 회원명), 개설반임시(개설반ID, 과정ID, 과정명), 신청(회원ID, 개설반ID, 신청상태)으로 나눈다. 개설반임시는 기본키가 단일 개설반ID라 부분 종속 문제는 없지만, 개설반ID → 과정ID → 과정명의 이행 종속은 남는다.

3NF 단계: 개설반임시를 개설반(개설반ID, 과정ID)과 과정(과정ID, 과정명)으로 나눈다. 과정명을 한 곳에서 고치면 된다. 이 설명은 명시한 후보키와 종속만 있는 입문 사례에 적용한 절차다. 여러 후보키·키 속성이 등장하는 일반 2NF·3NF 판정이나 BCNF 판정의 완전한 정의로 외우지 않는다.

<a id="block-11"></a>
### 분해 후 네 표와 검토할 제약

| 표 | 키와 열 | 이 사례의 제약 |
| --- | --- | --- |
| 회원 | 회원ID PK, 회원명 | 회원명 NOT NULL. 이름 자체의 유일성은 요구하지 않음 |
| 과정 | 과정ID PK, 과정명 | 과정명 NOT NULL. 같은 명칭 허용 |
| 개설반 | 개설반ID PK, 과정ID FK | 과정ID NOT NULL, 존재하는 과정 참조 |
| 신청 | (회원ID, 개설반ID) PK, 신청상태 | 두 FK 모두 NOT NULL. 상태는 신청·대기·수강·취소 중 하나 |

자체 작성한 가상 교육 자료. 실제 서비스·운영 데이터가 아니다.

<a id="block-12"></a>
### 재결합과 반례로 확인하는 범위

정상 표본의 네 표를 회원ID·개설반ID·과정ID로 결합하면 원래 신청 4행의 여섯 값이 모두 복원되어야 한다. 이 분해에서는 각 분리의 공통 속성이 분리된 표의 키이므로, 제시한 함수 종속을 만족하는 관계를 투영해 분해할 때 무손실로 결합할 수 있다. 단순히 이번 표본이 맞았다는 사실과 일반적인 무손실 조건은 구분한다.

같은 회원·개설반의 두 번째 신청, 없는 회원이나 개설반 참조, 없는 과정 참조, 신청상태 누락·허용 목록 밖 값, 필수 연결 누락을 각각 넣어 보는 반례를 만든다. 회원명은 중복 가능하므로 이를 이유로 거절하면 업무 규칙에 어긋난다. 정규화만으로 모든 업무 규칙·보안·데이터 품질이 보장되지는 않는다.

교육용 SQLite 연결에서는 PRAGMA foreign_keys = ON을 트랜잭션 전에 실행하고 켜졌는지 조회한다. 텍스트·복합 기본키 열에도 NOT NULL을 명시한다. 다음 코드는 개념 모델 전체나 실제 서비스 스키마가 아니라 가상 사례를 확인하는 최소 예제다.

<a id="block-13"></a>
### 선택 실습: SQLite 교육용 제약과 재결합

[schema.fragment.sql](schema.fragment.sql)에 원문과 마지막 개행을 저장했다.

```sql
PRAGMA foreign_keys = ON;
CREATE TABLE member (
  member_id TEXT NOT NULL PRIMARY KEY,
  member_name TEXT NOT NULL
);
CREATE TABLE course (
  course_id TEXT NOT NULL PRIMARY KEY,
  course_title TEXT NOT NULL
);
CREATE TABLE offering (
  offering_id TEXT NOT NULL PRIMARY KEY,
  course_id TEXT NOT NULL REFERENCES course(course_id)
);
CREATE TABLE enrollment (
  member_id TEXT NOT NULL REFERENCES member(member_id),
  offering_id TEXT NOT NULL REFERENCES offering(offering_id),
  status TEXT NOT NULL CHECK(status IN ('신청','대기','수강','취소')),
  PRIMARY KEY(member_id, offering_id)
);
-- 부모 표부터 데이터 입력 후 재결합한다.
SELECT m.member_id, m.member_name, o.offering_id,
       c.course_id, c.course_title, e.status
FROM enrollment AS e
JOIN member AS m ON m.member_id = e.member_id
JOIN offering AS o ON o.offering_id = e.offering_id
JOIN course AS c ON c.course_id = o.course_id;
```

- 실행·데이터·검사 코드는 패키지의 verify_worked_examples.py에 포함한다.
- 외래 키 설정과 초기 데이터를 포함해 실행한다. 이 코드 조각만으로 4행이 생기지는 않는다.
- 취소 후 재신청·이력 보존·반 이동 정책은 다루지 않는다.

<a id="block-14"></a>
### 이번 보강 사례의 실행 확인 기록

이 블록은 원본 교재의 **과거 실행 기록**이다. 원본 JSON은 source.snapshot.json에 그대로 보존했다. 현재 실행 범위와 결과는 [execution.receipt.json](execution.receipt.json)에 별도로 기록한다. 원본의 PASSED·executedInThisRevision 값은 이번 저장소 작업의 실행 판정이 아니다.

## 현재 검증과 해석의 경계

개념 입문 설명 뒤의 정규화 보강은 **이미 존재하던 교육용 예제**다. 본문의 종속과 현재 상태만 저장하는 가정을 전제로 한다. 후보 C11 정의 draft-1의 보류·근거 한계와 공식 연결 M11/M21의 UNRESOLVED는 그대로 유지한다.

[sample-data.json](sample-data.json)은 본문 표의 4행·6속성이다. [verify_worked_examples.py](verify_worked_examples.py)는 이 파일과 SQL 조각을 읽어 :memory: SQLite에서만 실행한다. SQL 조각 단독으로는 부모·신청 표본이 생기지 않는다. 실행 명령은 `python3 verify_worked_examples.py`이며 표본 영수증 JSON을 표준 출력으로 낸다.

원본 실행 기록에는 C01 지연시간 산술까지 합쳐진 18검사가 있다. 이번에는 C11 관련 표본만 독립 확인하며 C01 지연시간 5검사를 실행했다고 표시하지 않는다. 일반 무손실 분해 정리의 증명·모든 정규형 정의·성능·동시성·실제 서비스 품질 검증과도 구분한다.

## 혼동하기 쉬운 점

- 표 이름을 고르는 일만으로 업무 모델링이 끝났다고 보기.
- 과정과 개설반을 합쳐 신청의 시간적 대상을 잃기.
- 이름을 식별자로 사용해도 항상 구분된다고 보기.
- 개념 모델과 물리 DB 집행·정규화 완료를 동일시하기.

<a id="review-cards"></a>
## 복습 카드

| 카드 | 앞면 | 뒷면 |
| --- | --- | --- |
| FC1 | 개체와 관계를 읽는 질문? | 무엇을 구분하고, 그 대상들이 어떻게 연결되는가? |
| FC2 | 과정과 개설반을 나누는 이유? | 같은 과정의 서로 다른 운영 시기·신청 대상을 표현하기 위해서. |
| FC3 | 업무 제약은 어디에 기록하는가? | 대상·연결과 함께 필수성·중복 범위·가정으로 남긴다. |
| FC4 | 개념 모델 뒤 남는 검토? | 변경 정책·논리 설계·DB 집행·품질 조건을 별도로 확인한다. |
| FC5 | 함수 종속은 표본에서 서로 다른 값을 찾으면 확정되는가? | 아니다. 허용되는 모든 상태에 적용할 업무 규칙과 가정으로 확인한다. |
| FC6 | 이 사례에서 2NF 분리 후 남는 문제는? | 개설반ID → 과정ID → 과정명의 이행 종속. 과정 정보를 별도 표로 분리한다. |

<a id="practice"></a>
## 연습과 실습

[practice.ko.json](practice.ko.json)의 10문항과 2실습을 풀고 [answers.ko.md](answers.ko.md)로 근거를 비교한다.

문항 20점과 실습 16점은 교육용 편집 배점이다. 자동 채점·합격선·역량 판정·학습자 evidence 쓰기는 없다.

<a id="ontology"></a>
## 온톨로지와 출제기준 참조

| 후보 | 판·모드 | 물리 PDF 위치 | 연결 수준 | 현재 상태 |
| --- | --- | --- | --- | --- |
| M11 | 2026 필기 | 5쪽 | DETAIL | PROPOSED / UNRESOLVED / HOLD |
| M21 | 2027-2029 필기 | 5쪽 | DETAIL | PROPOSED / UNRESOLVED / HOLD |

후보 정의·판·근거 위치는 PR31 고정 기록에서 승계했다. 공식 PDF 재취득·재해시·본문 대조는 이번에 수행하지 않았다. 원천 위치 확인은 공식 매핑·출제범위 승인과 다르다.

C10의 LEAF와 C11의 DETAIL 연결을 합치지 않는다. 2026년 두 세부항목의 인쇄 번호가 모두 1.인 상태도 형제 위치로 구분한다. 2027–2029 판의 번호를 구판에 덮어쓰지 않는다.

[짝 모듈](../c10/lesson.ko.md)은 수학적 데이터 모델과 모델링 활동의 차이를 읽는 보충 링크다. 정식 선수 학습 관계 승인이 아니다.

## 출처와 독자 집필 구분

기술 원천의 관련 절을 읽고 의미를 요약했다. 가상 회원·과정·신청 데이터, 문제·해설·카드·실습은 기존 독자 집필 자료다. 공식 기준 문장·기출문제·논문 그림·문서 예제를 복제하지 않았다. 권리 주체·허가·공개 권한은 아직 확인되지 않았다.

| 기술 자료 | 근거 위치 | 용도 |
| --- | --- | --- |
| [DM1](https://bit.csc.lsu.edu/~chen/pdf/erd-5-pages.pdf) | 1976 paper, first five printed pages 9–13; §2.2 entities, relationships, attributes | 제한된 기술 참고 / 공식 매핑 승인 아님 |
| [DM2](https://learn.microsoft.com/en-us/dotnet/framework/data/adonet/entity-data-model) | conceptual entities/relationships independent of storage schema | 제한된 기술 참고 / 공식 매핑 승인 아님 |
| [EXP-NORM](https://support.microsoft.com/en-us/access/database-design-basics) | Applying the normalization rules; one-to-many and many-to-many relationships | 제한된 기술 참고 / 공식 매핑 승인 아님 |
| [EXP-SQLITE-FK](https://www.sqlite.org/foreignkeys.html) | §2 Enabling Foreign Key Support | 제한된 기술 참고 / 공식 매핑 승인 아님 |
| [EXP-SQLITE-TABLE](https://www.sqlite.org/lang_createtable.html) | §3.5–3.8 PRIMARY KEY, UNIQUE, CHECK, NOT NULL | 제한된 기술 참고 / 공식 매핑 승인 아님 |

단원·내용 블록·문제·카드·실습별 원본 편집 ID·snapshot 포인터·해시는 [module.json](module.json)과 [source.snapshot.json](source.snapshot.json)에 연결했다. 학습목표 연결은 AI 편집 제안이다.


---

## draft-2 원고 보완 — 2026-10-25

위 본문은 draft-1의 원문이다. 이전 시점·문항 수·배점·실행 표기는 당시 기록으로 남겼다. 기존 코드·SQL·데이터·실행기·실행 receipt·source snapshot과 문항/실습/루브릭은 보존하고 아래 추가분과 현재 메타데이터를 함께 읽는다.

<a id="source-block-15"></a>

### 통합 사례 2: 수강 관계와 자료별 배정을 별도 표로

offering은 개설반, enrollment는 학습자·개설반의 수강 상태, document는 자료·개설반 연결, document_grant는 학습자·자료의 허용 값을 담는다. “배정 있음”과 “수강 중”을 한 열이나 한 관계로 합치지 않는다. 자료 본문은 이 DB에 넣지 않고 별도의 교육용 콜백에서만 반환한다.

수강 키는 (learner_id,offering_id), 배정 키는 (learner_id,document_id)로 정했다. 관련 ID는 NOT NULL이며 개설반·자료에 외래 키를 둔다. 상태는 ACTIVE/CANCELLED, 허용 값은 0/1로 제한했다. 이 계약에서 대기 상태 WAITING은 정의하지 않았다.

각 메모리 연결에서 PRAGMA foreign_keys를 켜고 1인지 확인한 뒤 검사했다. 중복 수강·중복 배정·없는 참조·정의 밖 상태·허용 값의 여섯 입력이 거절됐다. 학습자 신원 원장과 실제 계정 연결은 구현하지 않았으며 DB 구조가 사용자의 인증을 증명하지 않는다.

원고 ID: `editorial:block:71d6347e-d7b8-5c27-b339-8ff7667152b2`.

<a id="source-block-16"></a>

### 실행한 교육용 표 정의와 초기 자료

```sql
-- 자체 작성 교육 자료. SQLite 메모리 DB에서만 검증한다.
PRAGMA foreign_keys = ON;
CREATE TABLE offering(offering_id TEXT PRIMARY KEY NOT NULL);
CREATE TABLE enrollment(
 learner_id TEXT NOT NULL,
 offering_id TEXT NOT NULL REFERENCES offering(offering_id),
 status TEXT NOT NULL CHECK(status IN ('ACTIVE','CANCELLED')),
 PRIMARY KEY(learner_id,offering_id)
);
CREATE TABLE document(
 document_id TEXT PRIMARY KEY NOT NULL,
 offering_id TEXT NOT NULL REFERENCES offering(offering_id)
);
CREATE TABLE document_grant(
 learner_id TEXT NOT NULL,
 document_id TEXT NOT NULL REFERENCES document(document_id),
 allowed INTEGER NOT NULL CHECK(allowed IN (0,1)),
 PRIMARY KEY(learner_id,document_id)
);
INSERT INTO offering VALUES ('O1'),('O2');
INSERT INTO enrollment VALUES ('s1','O1','ACTIVE'),('s1','O2','CANCELLED'),('s2','O1','ACTIVE');
INSERT INTO document VALUES ('DOC-0001','O1'),('DOC-0002','O2');
INSERT INTO document_grant VALUES ('s1','DOC-0001',1),('s1','DOC-0002',1),('s2','DOC-0001',0);

```

- 실제 검증과 같은 SQL이다. 영구 DB를 만들지 않는다.
- 수강·배정 키와 개설반·자료 참조를 분리한다. 이 작은 모델의 전체 업무 적합성·일반 정규화 증명은 아니다.

원고 ID: `editorial:block:5606a38b-2270-5559-b765-1b9767c4800e`.

<a id="additional-cards"></a>

### 추가 복습 카드

| ID | 앞면 | 뒷면 |
| --- | --- | --- |
| FC7 | CAP 모델에서 document_grant의 중복 키를 막으면 그 학습자가 해당 개설반을 수강 중이라는 사실까지 보장되는가? | 아니다. 배정 키의 유일성과 개설반 수강 상태는 별도 조건이다. |

### 통합 사례와 현재 실행의 경계

[공유 학습 본문](../document-read-case/lesson.ko.md)·[공유 실습](../document-read-case/practice.ko.json)·[공유 해설](../document-read-case/answers.ko.md)·[현재 실행](../document-read-case/execution.receipt.json)을 참조한다. 여섯 후보의 교육용 연결 제안이며 공식 선수/동일성 관계나 제품 인가 정책이 아니다. C10/C11의 추가 부분만 이번 모듈에 반영했고 다른 네 모듈의 추가 반영은 별도다.

공유 사례는 원고의 읽기 함수·표 정의를 보존하고 공개된 표·결과에서 입력·실행기를 재구성했다. 원래 보지 못한 테스트 파일과 같은 바이트/해시라고 주장하지 않는다. 현재 메모리 DB 요청 18회·제약 거절 6건을 별도 receipt에 기록했다. 실제 인증·HTTP·동시 철회 원자성·운영 DB는 검증하지 않았다.

### 원천 사실과 독자 교육 설명

추가 기술 참고는 SQL 중복·NULL·WHERE·JOIN과 SQLite 외래 키의 한정된 규칙이다. 표본·스키마·입력·실습·반례는 독자 교육 자료다. 이전 기술 출처 기록은 당시 시점을 유지하고 새 관련 참고의 확인 범위만 따로 기록한다.

- `editorial:reference:7fd94bb3-537c-5bd6-8f36-61ee1a0725ba` / CAP-SQLITE-FK: [SQLite — Foreign Key Support](https://www.sqlite.org/foreignkeys.html) — §2 Enabling Foreign Key Support. 2026-10-25 관련 본문 확인. 공식 시험 매핑 승인이 아니다.

기존 conceptBinding·programme·mappingReferences의 판·PDF 위치를 그대로 승계했다. 공식 PDF를 새로 판독·재해시하거나 출제범위를 승인하지 않았다. 매핑은 PROPOSED/UNRESOLVED이며 전문가·저작권·정식 온톨로지/매핑·운영 공개 HOLD다.
