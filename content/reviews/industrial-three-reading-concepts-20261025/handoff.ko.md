# 테이블·키 → SELECT → JOIN 개념 연결 검토

2026-10-25 Asia/Seoul · 원형 정의를 나란히 읽는 편집 검토 · 전문가/권리 승인/공식 매핑/공개 HOLD

공통 핵심 후보2건, 사례 적용 후보1건, 과정 맥락 구분1건, 반드시 구분할 항목5건, 검증 범위 지원 후보1건을 별도로 읽는다. 후보10건은 승인 관계나 새 학습 문항이 아니다. 의미 판정은 수행하지 않았다.

기존5패키지/196엔티티/607관계, SELECT 보충37엔티티/111관계, JOIN 재사용22ID/33선언참조와 기존29+4검토 건수는 그대로다. 이10건을 그 수에 소급 합산하지 않는다.

## 한눈에 보는 경계

| 항목 | 왼쪽 원형 | 오른쪽 원형 | 검토 분류 |
| --- | --- | --- |
| R01 | 테이블과 한 행의 의미 | SQL 테이블과 키 | SHARED_CORE_CANDIDATE |
| R02 | 필수 값과 참조 제약 | SQL 테이블과 키 | SHARED_CORE_CANDIDATE |
| R03 | 회차별 복합 식별 | 최소 식별자와 키의 선택 | NARROWER_APPLICATION_CANDIDATE |
| R04 | 테이블과 한 행의 의미 | 수학적 관계형 데이터 모델 | DIFFERENT_COURSE_CONTEXT |
| R05 | 결과 순서와 동률 | 최소 식별자와 키의 선택 | DISTINCTION_REQUIRED |
| R06 | 조회 열과 입력 표 | SQL 결과 중복 | DISTINCTION_REQUIRED |
| R07 | 필수 값과 참조 제약 | SQL NULL 비교 | DISTINCTION_REQUIRED |
| R08 | 행 선택과 조건 묶음 | SQL NULL 비교 | DISTINCTION_REQUIRED |
| R09 | 테이블과 한 행의 의미 | SQL 처리 행 수 | DISTINCTION_REQUIRED |
| R10 | LO5 | 검증 근거의 범위 | CROSS_CUTTING_EVIDENCE_CANDIDATE |

## R01. 행·열로 자료를 읽는 공통 기초

후보 ID: `editorial:comparison:131ea0c5-ff7a-54c2-9104-2fbc70640548` · `SHARED_CORE_CANDIDATE` · PROPOSED

### 왼쪽: 테이블과 한 행의 의미

- 원래 ID: `editorial:concept:f54886e0-8210-51f0-9b0d-ed1d894910a3` · 종류 `concept`
- 원래 정의/목표: 표의 한 행이 표현할 대상을 먼저 정하고 이름 있는 열로 그 속성을 구분하는 편집 학습 개념.
- 문맥: `cred:info_process_industrial_engineer` / EDITORIAL_AUDIENCE_ONLY
- 원형: [고정 원문](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/learning-package.json) · `/concepts/0`
- 선택값 SHA-256: `eb5ac1424bad993cd9be0c6d4dc97af005a42b15b6082f363ce2bea39a5cf8af`

### 오른쪽: SQL 테이블과 키

- 원래 ID: `editorial:concept:10fc35b0-76f0-5eec-9d12-dd65c42abacd` · 종류 `concept`
- 원래 정의/목표: SQL 테이블·행·열 및 키·참조 제약을 구분하는 입문 학습 주제.
- 문맥: 고정 교재 원래 단원 문맥; 새 과정 소속을 추론하지 않음
- 원형: [고정 원문](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/reused/handbook-v47/sql-join/source-values.json) · `/records/4/value`
- 선택값 SHA-256: `3f7a78c1543ff9fbb9789ac52f30c9e2aa3876847f09cd58fa66ceebec0619dd`

원래 단원 ID: `editorial:lesson:566cb9e6-9a71-5d5f-9ae6-a28390175b5c`

### 제안 근거와 유지할 경계

장비 한 대·점검 한 건과 수강 사례 모두 표의 한 행이 표현할 대상을 먼저 설명한다. 행·열을 구분하는 기초라는 공통 핵심 후보만 제안한다.

왼쪽은 한 행의 업무 의미, 오른쪽은 키·참조까지 포함하는 더 넓은 입문 주제다. 정의 전체의 동일성이나 두 과정의 동등성을 뜻하지 않는다.

함께 읽을 본문: [근거1](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/lesson.ko.md#b1), [근거2](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/reused/handbook-v47/sql-join/reader.ko.md)

검토자 null · 판정 null · semanticEquivalenceApproved=false · canonicalRelationId=null.


## R02. 제약의 책임을 나누는 공통 기초

후보 ID: `editorial:comparison:bcb05218-017b-54b7-bba7-4031d50564a0` · `SHARED_CORE_CANDIDATE` · PROPOSED

### 왼쪽: 필수 값과 참조 제약

- 원래 ID: `editorial:concept:382279bb-9e33-515c-abc1-6aea5e7bc241` · 종류 `concept`
- 원래 정의/목표: 값의 필수성·유일성·부모 키 존재를 서로 다른 제약의 책임으로 해석하는 학습 개념.
- 문맥: `cred:info_process_industrial_engineer` / EDITORIAL_AUDIENCE_ONLY
- 원형: [고정 원문](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/learning-package.json) · `/concepts/3`
- 선택값 SHA-256: `791dbbfb44d5c680b86b6ef64321118914cd8e10686c1eae3f2036cfec2b769b`

### 오른쪽: SQL 테이블과 키

- 원래 ID: `editorial:concept:10fc35b0-76f0-5eec-9d12-dd65c42abacd` · 종류 `concept`
- 원래 정의/목표: SQL 테이블·행·열 및 키·참조 제약을 구분하는 입문 학습 주제.
- 문맥: 고정 교재 원래 단원 문맥; 새 과정 소속을 추론하지 않음
- 원형: [고정 원문](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/reused/handbook-v47/sql-join/source-values.json) · `/records/4/value`
- 선택값 SHA-256: `3f7a78c1543ff9fbb9789ac52f30c9e2aa3876847f09cd58fa66ceebec0619dd`

원래 단원 ID: `editorial:lesson:566cb9e6-9a71-5d5f-9ae6-a28390175b5c`

### 제안 근거와 유지할 경계

필수 값·유일성·부모 존재를 각각의 제약으로 나누어 설명하는 기초를 공통 후보로 검토한다.

원문 입문 주제 전체와 세 제약의 좁은 정의를 병합하지 않는다. 이 후보는 참조 값의 현실성·업무 승인·인가를 보장하지 않는다.

함께 읽을 본문: [근거1](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/lesson.ko.md#b4), [근거2](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/reused/handbook-v47/sql-join/reader.ko.md)

검토자 null · 판정 null · semanticEquivalenceApproved=false · canonicalRelationId=null.


## R03. 일반 식별 규칙의 회차별 적용

후보 ID: `editorial:comparison:91d2cae4-18f9-5157-a02c-73d70bfbcb6f` · `NARROWER_APPLICATION_CANDIDATE` · PROPOSED

### 왼쪽: 회차별 복합 식별

- 원래 ID: `editorial:concept:71ec356f-5861-57b7-a0f9-5f44b18dbdeb` · 종류 `concept`
- 원래 정의/목표: 한 장비의 여러 회차와 같은 회차의 여러 장비를 두 열 조합으로 구분하는 이 사례의 학습 관점.
- 문맥: `cred:info_process_industrial_engineer` / EDITORIAL_AUDIENCE_ONLY
- 원형: [고정 원문](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/learning-package.json) · `/concepts/2`
- 선택값 SHA-256: `d87244549615b496361315ef5bb2c1f8eb55ea2293bb5f8a3ba5f7ad80e36fe0`

### 오른쪽: 최소 식별자와 키의 선택

- 원래 ID: `editorial:concept:e7f229f8-1a7c-55e8-aabb-74fb5489c681` · 종류 `concept`
- 원래 정의/목표: 허용되는 모든 상태의 유일성과 부분집합의 최소성을 구분하고 후보키 중 기본키를 선택하는 학습 개념.
- 문맥: `cred:info_process_industrial_engineer` / EDITORIAL_AUDIENCE_ONLY
- 원형: [고정 원문](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/learning-package.json) · `/concepts/1`
- 선택값 SHA-256: `140b13fc350b50bef395ad5192278fa2695c0a0cf8f730f675c097ef4f9030f3`

### 제안 근거와 유지할 경계

장비·회차 두 열 조합의 최소 식별은 일반적인 유일성·최소성을 이 사례에 적용해 읽을 후보이다.

정보처리산업기사 패키지 내부의 적용 비교다. 서로 다른 개념 ID를 유지하며 승인된 하위 개념·선수 관계나 자격 간 난도 순서를 만들지 않는다.

함께 읽을 본문: [근거1](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/lesson.ko.md#b2), [근거2](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/lesson.ko.md#b3)

검토자 null · 판정 null · semanticEquivalenceApproved=false · canonicalRelationId=null.


## R04. SQL 표 입문과 수학적 관계의 문맥

후보 ID: `editorial:comparison:756be65e-aff0-5393-9726-dbf64017c344` · `DIFFERENT_COURSE_CONTEXT` · PROPOSED

### 왼쪽: 테이블과 한 행의 의미

- 원래 ID: `editorial:concept:f54886e0-8210-51f0-9b0d-ed1d894910a3` · 종류 `concept`
- 원래 정의/목표: 표의 한 행이 표현할 대상을 먼저 정하고 이름 있는 열로 그 속성을 구분하는 편집 학습 개념.
- 문맥: `cred:info_process_industrial_engineer` / EDITORIAL_AUDIENCE_ONLY
- 원형: [고정 원문](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/learning-package.json) · `/concepts/0`
- 선택값 SHA-256: `eb5ac1424bad993cd9be0c6d4dc97af005a42b15b6082f363ce2bea39a5cf8af`

### 오른쪽: 수학적 관계형 데이터 모델

- 원래 ID: `editorial:concept:ab4ea2a7-8a11-53d6-874d-cc67c95c7512` · 종류 `concept`
- 원래 정의/목표: 정해진 정의역의 값으로 만든 튜플들의 집합으로 관계를 다루는 모델.
- 문맥: 고정 교재 원래 단원 문맥; 새 과정 소속을 추론하지 않음
- 원형: [고정 원문](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/reused/handbook-v47/sql-join/source-values.json) · `/records/3/value`
- 선택값 SHA-256: `d73efab1223c9f531c43d4272087199516332516d8f267d31de5bbd88d1e3cf6`

원래 단원 ID: `editorial:lesson:eaa41636-88b5-519e-aee5-dcd74d6a268f`

### 제안 근거와 유지할 경계

한 행의 의미를 설명하는 활동과 튜플 집합을 다루는 수학적 모델을 나란히 읽는다.

정보처리산업기사의 장비 표 입문과 기존 C10의 수학적 관계 문맥을 구분한다. SQL 결과의 중복·NULL을 집합 모델에 자동 전이하지 않는다. C10 원형의 소속을 새 과정으로 이동하지 않는다.

함께 읽을 본문: [근거1](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/lesson.ko.md#b1), [근거2](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/reused/handbook-v47/sql-join/reader.ko.md)

검토자 null · 판정 null · semanticEquivalenceApproved=false · canonicalRelationId=null.


## R05. 키의 유일성과 결과 순서는 다르다

후보 ID: `editorial:comparison:e6b4f769-dfe7-5d8f-97ec-a19739526e5d` · `DISTINCTION_REQUIRED` · PROPOSED

### 왼쪽: 결과 순서와 동률

- 원래 ID: `editorial:concept:99b25e97-90da-5298-9735-fc50e11976dd` · 종류 `concept`
- 원래 정의/목표: ORDER BY 기준의 우선순위와 같은 값의 동률 해소를 읽는 편집 개념.
- 문맥: `cred:info_process_industrial_engineer` / EDITORIAL_AUDIENCE_ONLY
- 원형: [고정 원문](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/select-reading/learning-supplement.json) · `/concepts/2`
- 선택값 SHA-256: `c8cd78b56e113e326aac907a2c37b9d23d81d2c02f45e1a7bc5da90b485d7f66`

### 오른쪽: 최소 식별자와 키의 선택

- 원래 ID: `editorial:concept:e7f229f8-1a7c-55e8-aabb-74fb5489c681` · 종류 `concept`
- 원래 정의/목표: 허용되는 모든 상태의 유일성과 부분집합의 최소성을 구분하고 후보키 중 기본키를 선택하는 학습 개념.
- 문맥: `cred:info_process_industrial_engineer` / EDITORIAL_AUDIENCE_ONLY
- 원형: [고정 원문](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/learning-package.json) · `/concepts/1`
- 선택값 SHA-256: `140b13fc350b50bef395ad5192278fa2695c0a0cf8f730f675c097ef4f9030f3`

### 제안 근거와 유지할 경계

장비·회차 조합은 점검을 구분하는 규칙이고 ORDER BY는 결과를 나열하는 기준이다. SELECT S5의 동률 기준을 키 선택과 비교한다.

같은 두 열이 쓰이더라도 유일성 제약이 정렬을 보장하거나 정렬이 키 제약을 생성하는 것은 아니다. 이 항목은 동일성 후보가 아니다.

함께 읽을 본문: [근거1](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/lesson.ko.md#b2), [근거2](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/select-reading/lesson.ko.md#b3), [근거3](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/select-reading/lesson.ko.md#s5)

검토자 null · 판정 null · semanticEquivalenceApproved=false · canonicalRelationId=null.


## R06. 출력 열 선택과 중복 제거를 나눈다

후보 ID: `editorial:comparison:d92bbb45-3319-53af-93ee-5f1ba980a89c` · `DISTINCTION_REQUIRED` · PROPOSED

### 왼쪽: 조회 열과 입력 표

- 원래 ID: `editorial:concept:37193c27-f360-5125-9dc2-9e9dfeb16e0a` · 종류 `concept`
- 원래 정의/목표: SELECT의 결과 열 목록과 FROM이 지정하는 원본 표를 구분하는 입문 편집 개념.
- 문맥: `cred:info_process_industrial_engineer` / EDITORIAL_AUDIENCE_ONLY
- 원형: [고정 원문](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/select-reading/learning-supplement.json) · `/concepts/0`
- 선택값 SHA-256: `b1dee1d02da03aa16c2bd3c7b743572c423b072f2fe7a7f2be14406df9abdbc5`

### 오른쪽: SQL 결과 중복

- 원래 ID: `editorial:concept:3ebf554a-ca91-5012-8576-3a4b071a20ab` · 종류 `concept`
- 원래 정의/목표: 일반 SELECT의 중복 유지와 DISTINCT의 출력 열 기준 중복 제거를 구분하는 학습 개념.
- 문맥: 고정 교재 원래 단원 문맥; 새 과정 소속을 추론하지 않음
- 원형: [고정 원문](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/reused/handbook-v47/sql-join/source-values.json) · `/records/6/value`
- 선택값 SHA-256: `342498a6e5d83190a028619548c8c92f433dd3ba955ff931012e26bafaeef3e3`

원래 단원 ID: `editorial:lesson:eaa41636-88b5-519e-aee5-dcd74d6a268f`

### 제안 근거와 유지할 경계

SELECT 보충 S1은 원본 세 열에서 두 열을 출력한다. 기존 JOIN J01은 같은 과정 ID를 여러 결과 행에 표시한다. 출력 열의 수와 행의 수를 따로 적는다.

열을 고르는 활동과 DISTINCT의 출력 열 기준 중복 제거는 다른 범위다. SELECT 보충은 DISTINCT를 실행하지 않았다. JOIN의 반복을 원본 기본키 위반으로 판정하지 않는다.

함께 읽을 본문: [근거1](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/select-reading/lesson.ko.md#b1), [근거2](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/select-reading/lesson.ko.md#s1), [근거3](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/reused/handbook-v47/sql-join/reader.ko.md)

검토자 null · 판정 null · semanticEquivalenceApproved=false · canonicalRelationId=null.


## R07. 입력 제약과 식의 NULL 판정을 나눈다

후보 ID: `editorial:comparison:bbb4f914-8fbb-527a-9752-5a91ec56b0a2` · `DISTINCTION_REQUIRED` · PROPOSED

### 왼쪽: 필수 값과 참조 제약

- 원래 ID: `editorial:concept:382279bb-9e33-515c-abc1-6aea5e7bc241` · 종류 `concept`
- 원래 정의/목표: 값의 필수성·유일성·부모 키 존재를 서로 다른 제약의 책임으로 해석하는 학습 개념.
- 문맥: `cred:info_process_industrial_engineer` / EDITORIAL_AUDIENCE_ONLY
- 원형: [고정 원문](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/learning-package.json) · `/concepts/3`
- 선택값 SHA-256: `791dbbfb44d5c680b86b6ef64321118914cd8e10686c1eae3f2036cfec2b769b`

### 오른쪽: SQL NULL 비교

- 원래 ID: `editorial:concept:64507dd9-4352-51e5-9008-df07265efd0b` · 종류 `concept`
- 원래 정의/목표: 일반 비교의 미확정 결과와 NULL 검사·중복 제거의 문맥을 구분하는 학습 개념.
- 문맥: 고정 교재 원래 단원 문맥; 새 과정 소속을 추론하지 않음
- 원형: [고정 원문](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/reused/handbook-v47/sql-join/source-values.json) · `/records/5/value`
- 선택값 SHA-256: `fe1816067d9e54be1c50f9ff21d625e9a02088a07c0ebf559837542e8014e405`

원래 단원 ID: `editorial:lesson:eaa41636-88b5-519e-aee5-dcd74d6a268f`

### 제안 근거와 유지할 경계

테이블 단원의 NOT NULL은 허용할 저장 값의 조건이다. JOIN 원고의 NULL 설명은 원본 nullable 값과 외부 결합에서 생긴 결과 NULL을 구분해 읽도록 한다.

제약 선언과 비교식 평가를 같은 개념으로 합치지 않는다. 원본 식별자 NOT NULL이 LEFT JOIN의 미매칭 결과에도 값이 있다는 뜻은 아니다. nullable 외래 키의 다른 전제를 이번 필수 열에 전이하지 않는다.

함께 읽을 본문: [근거1](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/lesson.ko.md#b4), [근거2](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/reused/handbook-v47/sql-join/reader.ko.md)

검토자 null · 판정 null · semanticEquivalenceApproved=false · canonicalRelationId=null.


## R08. 조건 묶음과 외부 결합의 경계

후보 ID: `editorial:comparison:f10f9e86-9aae-5c4c-9f3c-6422e8ece687` · `DISTINCTION_REQUIRED` · PROPOSED

### 왼쪽: 행 선택과 조건 묶음

- 원래 ID: `editorial:concept:76f9d551-d91e-5a24-ad62-9129717f6fce` · 종류 `concept`
- 원래 정의/목표: WHERE 조건이 참인 행의 선택과 AND/OR 괄호의 포함 범위를 읽는 편집 개념.
- 문맥: `cred:info_process_industrial_engineer` / EDITORIAL_AUDIENCE_ONLY
- 원형: [고정 원문](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/select-reading/learning-supplement.json) · `/concepts/1`
- 선택값 SHA-256: `54197e66cc643213b5f936c07147002ffc6405b7a4cd0f2f7b9b9a66c6155970`

### 오른쪽: SQL NULL 비교

- 원래 ID: `editorial:concept:64507dd9-4352-51e5-9008-df07265efd0b` · 종류 `concept`
- 원래 정의/목표: 일반 비교의 미확정 결과와 NULL 검사·중복 제거의 문맥을 구분하는 학습 개념.
- 문맥: 고정 교재 원래 단원 문맥; 새 과정 소속을 추론하지 않음
- 원형: [고정 원문](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/reused/handbook-v47/sql-join/source-values.json) · `/records/5/value`
- 선택값 SHA-256: `fe1816067d9e54be1c50f9ff21d625e9a02088a07c0ebf559837542e8014e405`

원래 단원 ID: `editorial:lesson:eaa41636-88b5-519e-aee5-dcd74d6a268f`

### 제안 근거와 유지할 경계

SELECT S3/S4는 NOT NULL 열에서 AND/OR 묶음의 차이를 읽는다. 기존 JOIN J02/J03/J04는 매칭 조건·결과 필터·미매칭 행의 NULL을 함께 비교한다.

WHERE라는 이름만으로 두 사례를 합치지 않는다. SELECT의 단일 표·NOT NULL 전제를 외부 결합에 복사하지 않으며 OR e.id IS NULL이 모든 제외된 왼쪽 행을 되살린다고 추론하지 않는다.

함께 읽을 본문: [근거1](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/select-reading/lesson.ko.md#b2), [근거2](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/select-reading/lesson.ko.md#s3), [근거3](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/select-reading/lesson.ko.md#s4), [근거4](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/reused/handbook-v47/sql-join/reader.ko.md)

검토자 null · 판정 null · semanticEquivalenceApproved=false · canonicalRelationId=null.


## R09. COUNT 집계와 처리 행 수 연결의 범위 검토

후보 ID: `editorial:comparison:75e77616-7ee3-54d7-b33d-7744eba9940a` · `DISTINCTION_REQUIRED` · PROPOSED

### 왼쪽: 테이블과 한 행의 의미

- 원래 ID: `editorial:concept:f54886e0-8210-51f0-9b0d-ed1d894910a3` · 종류 `concept`
- 원래 정의/목표: 표의 한 행이 표현할 대상을 먼저 정하고 이름 있는 열로 그 속성을 구분하는 편집 학습 개념.
- 문맥: `cred:info_process_industrial_engineer` / EDITORIAL_AUDIENCE_ONLY
- 원형: [고정 원문](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/learning-package.json) · `/concepts/0`
- 선택값 SHA-256: `eb5ac1424bad993cd9be0c6d4dc97af005a42b15b6082f363ce2bea39a5cf8af`

### 오른쪽: SQL 처리 행 수

- 원래 ID: `editorial:concept:412b473b-05fc-53b9-9fea-1f3b6f0591c6` · 종류 `concept`
- 원래 정의/목표: SQL 명령이 처리한 행의 수를 값이 달라진 개수·업무 성공·인가 완료와 구분해 읽는 개념.
- 문맥: 고정 교재 원래 단원 문맥; 새 과정 소속을 추론하지 않음
- 원형: [고정 원문](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/reused/handbook-v47/sql-join/source-values.json) · `/records/8/value`
- 선택값 SHA-256: `64a4e285db1d0f29f6d81b73507d69d708415171ed390ca4d95e0492093cda2b`

원래 단원 ID: `editorial:lesson:d8a2193f-d16e-5a2a-a941-4791e60e232d`

### 제안 근거와 유지할 경계

기존 SJQ04는 J05의 COUNT(*)와 COUNT(e.id)를 비교하면서 S-DB-ROWCOUNT를 참조한다. 그 개념 원형의 정의는 SQL 명령이 처리한 행 수를 업무 성공·인가와 구분하는 설명이다.

집계 함수가 반환한 수와 명령의 처리/영향 행 수 메타데이터를 자동 동일시하지 않는다. 기존 참조는 보존하되 범위가 적합한지, 더 좁은 개념이 필요한지는 전문가 검토 HOLD다. 이 검토만으로 기존 연결을 오답·승인으로 확정하지 않는다.

함께 읽을 본문: [근거1](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/lesson.ko.md#b1), [근거2](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/reused/handbook-v47/sql-join/reader.ko.md)

기존 참조 원형: [SJQ04 원문](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/reused/handbook-v47/sql-join/source-values.json) · `/records/0/value/questions/3/conceptIds/0` → `editorial:concept:412b473b-05fc-53b9-9fea-1f3b6f0591c6`

이 참조의 범위 검토는 HOLD다. 원래 질문 ID `editorial:sql-join-question:b4894379-6274-504b-8abb-a75304d1d712`, 답안·해설·개념 참조를 수정하지 않았다.

검토자 null · 판정 null · semanticEquivalenceApproved=false · canonicalRelationId=null.


## R10. 관찰한 결과와 승인 주장을 나누는 검토 습관

후보 ID: `editorial:comparison:50ef783c-63b1-5655-8df8-1b26bce7e308` · `CROSS_CUTTING_EVIDENCE_CANDIDATE` · PROPOSED

### 왼쪽: LO5

- 원래 ID: `editorial:objective:f2e61401-0338-516d-bc04-ceef52e46cd6` · 종류 `objective`
- 원래 정의/목표: 예측·메모리 SQL 관찰·업무 승인·공식 개념 매핑의 근거를 구분해 기록한다.
- 문맥: `cred:info_process_industrial_engineer` / EDITORIAL_AUDIENCE_ONLY
- 원형: [고정 원문](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/learning-package.json) · `/objectives/4`
- 선택값 SHA-256: `18e9a5c1e0f0c94543f520da070f5b2f2211f49208abe633a7a72a099012a383`

### 오른쪽: 검증 근거의 범위

- 원래 ID: `editorial:concept:6ce5ba0e-9cbe-513f-a4ae-2ad40e13f4e2` · 종류 `concept`
- 원래 정의/목표: 실행·관찰·계획의 상태와 적용 환경을 구분해 확인한 주장과 미검증 주장을 나누는 개념.
- 문맥: 고정 교재 원래 단원 문맥; 새 과정 소속을 추론하지 않음
- 원형: [고정 원문](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/reused/handbook-v47/sql-join/source-values.json) · `/records/7/value`
- 선택값 SHA-256: `fe373a19874b340076bd9f1d3d5fab942e083c2b3ca71d077ed2e5cb5e44dc83`

원래 단원 ID: `editorial:lesson:4543ab72-a02b-5178-9829-7d0c240e5343`, `editorial:lesson:00bffd1d-378e-5013-925a-1ef8136c3543`

### 제안 근거와 유지할 경계

테이블 LO5와 SELECT의 관찰 범위 설명은 SQL 실행 결과·원본 불변과 실제 업무/인가/공식 승인을 나눈다. 기존 교재의 검증 근거 범위 개념을 이 목표의 읽기 지원 후보로 제안한다.

목표와 개념은 다른 종류다. 이 항목은 개념 동일성 후보나 공식 목표 달성 판정이 아니다. JOIN 표시 자료의 재구성 PASS도 미확보 원본 파일의 바이트 동일성 증거로 승격하지 않는다.

함께 읽을 본문: [근거1](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/lesson.ko.md#b5), [근거2](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/drafts/info-process-industrial-engineer/tables-keys/select-reading/lesson.ko.md#b4), [근거3](https://github.com/namola78-svg/securitylearning/blob/f597607cddb3abc1a26780e09ae7664efb99e9d6/content/reused/handbook-v47/sql-join/reader.ko.md)

검토자 null · 판정 null · semanticEquivalenceApproved=false · canonicalRelationId=null.

## 남겨 둔 상태

JOIN 원고와6문항의 sourceUnitId 차이6건은 원형 보존/HOLD다. 원본 fixture 바이트는 없고 표시 SQL SHA는 선언값과0/6일치한다. 표시 자료 재구성6질의의 PASS를 원본 파일 동일성이나 현재 학습자 관찰로 바꾸지 않는다.

정보처리산업기사 공식 기준의 적용 판·세부 항목은 미확정이다. 정보처리기사 공식 출제범위·배점·난도·선수 관계를 가져오지 않는다. 공통 후보는 편집 질문이며 개념 병합·canonical 계층·공식 동등성 승인이 아니다.

[검토 범위와 재현](README.ko.md) · [기계 판독 자료](concept-review.json) · [입력 핀](inputs.json) · [구조 검사 결과](validation.json)

관계 PROPOSED · 전문가/공식 매핑/권리 승인/공개 HOLD · rightsStatus=UNKNOWN · publishable=false · canonical/학습 evidence 쓰기0.
