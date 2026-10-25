# 다섯 패키지 의미 검토 안내 — 신규 맥락 후보4건

2026-10-25 Asia/Seoul · 양쪽 정의와 근거를 보존한 편집 검토 자료 · 사람 판정 없음

기존29건은 [원형 검토표](../four-package-ontology-20261025/handoff.ko.md)에서 읽는다. 아래4건은 #117에서 제안한 맥락 연결이며 다른 유형의 자료다. 33개 승인 관계나 정식 동일성·선수 관계로 합산하지 않는다.

## 맥락 후보 1

- 분류: `SHARED_CORE_CANDIDATE` · 편집 predicate: `relatedEditorialContext`
- 제안 근거·한계: 테이블·행·열의 공통 기초. 전체 단원/개념의 정확한 동등성은 미승인.
- 상태: PROPOSED · 검토자 null · 판정 null · semanticEquivalenceApproved=false · 공개 HOLD

### 주어: 테이블과 한 행의 의미

- ID: `editorial:concept:f54886e0-8210-51f0-9b0d-ed1d894910a3`
- 정의: 표의 한 행이 표현할 대상을 먼저 정하고 이름 있는 열로 그 속성을 구분하는 편집 학습 개념.
- 정의 판: `draft-1` (package revision이며 개별 개념 승인 판이 아님)
- 편집 독자: `cred:info_process_industrial_engineer` · EDITORIAL_AUDIENCE_ONLY
- 원형: [고정 package](https://github.com/namola78-svg/securitylearning/blob/0d28a9d4dfdc30f32fccedfe0ef538c962eb6556/content/drafts/info-process-industrial-engineer/tables-keys/learning-package.json) · `/concepts/0`
- 지원 본문·문제·카드·실습: block/B1, question/Q1, question/Q8, flashcard/FC1, practice/EX1
- 문맥 기술 참고: SQLite CREATE TABLE · Unversioned live documentation, read 2026-10-25; not pinned engine documentation · §3.5 PRIMARY KEY / §3.6 UNIQUE / §3.8 NOT NULL; SQLite Foreign Key Support · Unversioned live documentation, read 2026-10-25; not pinned engine documentation · §1 referential constraints; §2 connection-level enabling
- 위 참고는 개별 정의 전체·공식 출제 연결·권리의 직접 승인 근거가 아니다.

### 목적어: SQL 테이블과 키

- ID: `editorial:concept:10fc35b0-76f0-5eec-9d12-dd65c42abacd` · 검토 키: `handbook:editorial:concept:10fc35b0-76f0-5eec-9d12-dd65c42abacd`
- 정의: SQL 테이블·행·열 및 키·참조 제약을 구분하는 입문 학습 주제.
- 정의 판: 개별 버전 없음 · 교재 version47 · 1.47-seven-track-domain-content-draft
- 편집 과정 배정: `cred:info_process_industrial_engineer`
- 원형 위치: `content/bridges/handbook-v47/source-values.json` · `/contentOntologyDraft/concepts/23`
- 대상 값 SHA-256: `3f7a78c1543ff9fbb9789ac52f30c9e2aa3876847f09cd58fa66ceebec0619dd`
- 범위 주석: 기존 원고의 범위와 검토 한계를 유지한다.

### 사람이 확인할 구분

두 정의의 포함·제외 범위와 지원 본문이 이 맥락 연결을 뒷받침하는지 검토한다. 같은 ID·이름·표 구조가 의미 동일성이나 공식 과정 동등성을 입증하지 않는다. 판정은 기록하지 않았다.

## 맥락 후보 2

- 분류: `NARROWER_APPLICATION_CANDIDATE` · 편집 predicate: `relatedEditorialContext`
- 제안 근거·한계: 무결성 제약 중 최소 식별과 키 선택에 한정. 상하위 정식 관계 미승인.
- 상태: PROPOSED · 검토자 null · 판정 null · semanticEquivalenceApproved=false · 공개 HOLD

### 주어: 최소 식별자와 키의 선택

- ID: `editorial:concept:e7f229f8-1a7c-55e8-aabb-74fb5489c681`
- 정의: 허용되는 모든 상태의 유일성과 부분집합의 최소성을 구분하고 후보키 중 기본키를 선택하는 학습 개념.
- 정의 판: `draft-1` (package revision이며 개별 개념 승인 판이 아님)
- 편집 독자: `cred:info_process_industrial_engineer` · EDITORIAL_AUDIENCE_ONLY
- 원형: [고정 package](https://github.com/namola78-svg/securitylearning/blob/0d28a9d4dfdc30f32fccedfe0ef538c962eb6556/content/drafts/info-process-industrial-engineer/tables-keys/learning-package.json) · `/concepts/1`
- 지원 본문·문제·카드·실습: block/B2, block/B3, question/Q2, question/Q3, question/Q7, flashcard/FC2, flashcard/FC3, practice/EX1
- 문맥 기술 참고: SQLite CREATE TABLE · Unversioned live documentation, read 2026-10-25; not pinned engine documentation · §3.5 PRIMARY KEY / §3.6 UNIQUE / §3.8 NOT NULL; SQLite Foreign Key Support · Unversioned live documentation, read 2026-10-25; not pinned engine documentation · §1 referential constraints; §2 connection-level enabling
- 위 참고는 개별 정의 전체·공식 출제 연결·권리의 직접 승인 근거가 아니다.

### 목적어: DB 데이터 무결성 제약

- ID: `editorial:concept:9881808e-b1fc-5d37-b470-5ec75fae7a52` · 검토 키: `handbook:editorial:concept:9881808e-b1fc-5d37-b470-5ec75fae7a52`
- 정의: 저장할 자료의 식별·참조·허용 값 등 조건을 제한하는 데이터베이스 제약.
- 정의 판: 개별 버전 없음 · 교재 version47 · 1.47-seven-track-domain-content-draft
- 편집 과정 배정: `cred:info_process_engineer`, `cred:info_process_industrial_engineer`
- 원형 위치: `content/bridges/handbook-v47/source-values.json` · `/contentOntologyDraft/concepts/29`
- 대상 값 SHA-256: `81237fad663b06d20784e1c1f6daf96715ad6be78b6a5c960cc39d7db1b2abd2`
- 범위 주석: 현재 교재의 설명·자체 교육 계약에서 추출한 개념 초안이다. 정식 용어·출제기준과의 동등성을 뜻하지 않는다.

### 사람이 확인할 구분

두 정의의 포함·제외 범위와 지원 본문이 이 맥락 연결을 뒷받침하는지 검토한다. 같은 ID·이름·표 구조가 의미 동일성이나 공식 과정 동등성을 입증하지 않는다. 판정은 기록하지 않았다.

## 맥락 후보 3

- 분류: `DIFFERENT_COURSE_CONTEXT` · 편집 predicate: `relatedEditorialContext`
- 제안 근거·한계: 업무 식별이라는 관점만 공유. 정규화 전체·공식 과정 범위·시험 동등성을 전용하지 않음.
- 상태: PROPOSED · 검토자 null · 판정 null · semanticEquivalenceApproved=false · 공개 HOLD

### 주어: 회차별 복합 식별

- ID: `editorial:concept:71ec356f-5861-57b7-a0f9-5f44b18dbdeb`
- 정의: 한 장비의 여러 회차와 같은 회차의 여러 장비를 두 열 조합으로 구분하는 이 사례의 학습 관점.
- 정의 판: `draft-1` (package revision이며 개별 개념 승인 판이 아님)
- 편집 독자: `cred:info_process_industrial_engineer` · EDITORIAL_AUDIENCE_ONLY
- 원형: [고정 package](https://github.com/namola78-svg/securitylearning/blob/0d28a9d4dfdc30f32fccedfe0ef538c962eb6556/content/drafts/info-process-industrial-engineer/tables-keys/learning-package.json) · `/concepts/2`
- 지원 본문·문제·카드·실습: block/B3, question/Q3, question/Q6, question/Q7, flashcard/FC4, practice/EX1
- 문맥 기술 참고: SQLite CREATE TABLE · Unversioned live documentation, read 2026-10-25; not pinned engine documentation · §3.5 PRIMARY KEY / §3.6 UNIQUE / §3.8 NOT NULL; SQLite Foreign Key Support · Unversioned live documentation, read 2026-10-25; not pinned engine documentation · §1 referential constraints; §2 connection-level enabling
- 위 참고는 개별 정의 전체·공식 출제 연결·권리의 직접 승인 근거가 아니다.

### 목적어: 데이터 모델링

- ID: `editorial:concept:ddc62999-2699-5113-9f79-4b0a4f748aca` · 검토 키: `handbook:editorial:concept:ddc62999-2699-5113-9f79-4b0a4f748aca`
- 정의: 업무 의미를 개체·관계·속성·제약으로 표현하고 설계 가정을 명시하는 활동.
- 정의 판: 개별 버전 없음 · 교재 version47 · 1.47-seven-track-domain-content-draft
- 편집 과정 배정: `cred:info_process_engineer`
- 원형 위치: `content/bridges/handbook-v47/source-values.json` · `/contentOntologyDraft/concepts/11`
- 대상 값 SHA-256: `e4831f9fb4c57a489e7c8d0f5fc2ed125acb3a7dbdebaa2e15c943d7068551e5`
- 범위 주석: 기존 단일 후보키의 함수 종속·정규형 분해 사례를 유지했다. CAP에서는 수강·문서·배정을 분리한 교육용 SQLite 모델과 제약 거절 6건을 대조했다. 실제 계정 원장·일반 정규형 전체·운영 DB·동시성·전체 출제범위의 검증은 아니다.

### 사람이 확인할 구분

두 정의의 포함·제외 범위와 지원 본문이 이 맥락 연결을 뒷받침하는지 검토한다. 같은 ID·이름·표 구조가 의미 동일성이나 공식 과정 동등성을 입증하지 않는다. 판정은 기록하지 않았다.

## 맥락 후보 4

- 분류: `SHARED_CORE_CANDIDATE` · 편집 predicate: `relatedEditorialContext`
- 제안 근거·한계: 참조 존재라는 공통 핵심. NOT NULL과 인가·의미 검증을 별도 유지.
- 상태: PROPOSED · 검토자 null · 판정 null · semanticEquivalenceApproved=false · 공개 HOLD

### 주어: 필수 값과 참조 제약

- ID: `editorial:concept:382279bb-9e33-515c-abc1-6aea5e7bc241`
- 정의: 값의 필수성·유일성·부모 키 존재를 서로 다른 제약의 책임으로 해석하는 학습 개념.
- 정의 판: `draft-1` (package revision이며 개별 개념 승인 판이 아님)
- 편집 독자: `cred:info_process_industrial_engineer` · EDITORIAL_AUDIENCE_ONLY
- 원형: [고정 package](https://github.com/namola78-svg/securitylearning/blob/0d28a9d4dfdc30f32fccedfe0ef538c962eb6556/content/drafts/info-process-industrial-engineer/tables-keys/learning-package.json) · `/concepts/3`
- 지원 본문·문제·카드·실습: block/B4, block/B5, question/Q4, question/Q5, question/Q6, question/Q8, flashcard/FC5, flashcard/FC6, practice/EX1
- 문맥 기술 참고: SQLite CREATE TABLE · Unversioned live documentation, read 2026-10-25; not pinned engine documentation · §3.5 PRIMARY KEY / §3.6 UNIQUE / §3.8 NOT NULL; SQLite Foreign Key Support · Unversioned live documentation, read 2026-10-25; not pinned engine documentation · §1 referential constraints; §2 connection-level enabling
- 위 참고는 개별 정의 전체·공식 출제 연결·권리의 직접 승인 근거가 아니다.

### 목적어: 외래 키 제약

- ID: `editorial:concept:c9ebcfe4-a0c7-535d-af78-a170e0f7715b` · 검토 키: `handbook:editorial:concept:c9ebcfe4-a0c7-535d-af78-a170e0f7715b`
- 정의: 다른 표의 참조 대상과의 대응을 제한하는 데이터베이스 참조 제약.
- 정의 판: 개별 버전 없음 · 교재 version47 · 1.47-seven-track-domain-content-draft
- 편집 과정 배정: `cred:info_process_engineer`, `cred:info_process_industrial_engineer`
- 원형 위치: `content/bridges/handbook-v47/source-values.json` · `/contentOntologyDraft/concepts/30`
- 대상 값 SHA-256: `ea33a9acb33bdff1812c6041c47cfc86b7429e964e1f2f1ac83ad5d20646860a`
- 범위 주석: 현재 교재의 설명·자체 교육 계약에서 추출한 개념 초안이다. 정식 용어·출제기준과의 동등성을 뜻하지 않는다.

### 사람이 확인할 구분

두 정의의 포함·제외 범위와 지원 본문이 이 맥락 연결을 뒷받침하는지 검토한다. 같은 ID·이름·표 구조가 의미 동일성이나 공식 과정 동등성을 입증하지 않는다. 판정은 기록하지 않았다.

## 보존할 경계

- `C10` / `NOT_IDENTITY`: 수학적 관계의 튜플 집합과 SQL 테이블/키 입문을 구분한다.
- `C11` / `NOT_OFFICIAL_EQUIVALENCE`: 한 행의 업무 의미는 공통 관점이나 정규화·설계 활동 전체와 동등하지 않다.
- `TD06` / `DIFFERENT_NULLABILITY_ASSUMPTIONS`: TD06은 nullable FK/UNIQUE NULL 비교. 신규 식별 열은 모두 NOT NULL이다.

정보처리산업기사 공식 기준 판·세부 항목은 미확정이다. 정보처리기사 매핑·배점·공식 동등성을 가져오지 않는다. canonicalId/canonicalRelationId=null, officialMappings=[], canonical/학습 evidence 쓰기0, 전문가/권리 확인/공식 매핑/공개 HOLD·rightsStatus=UNKNOWN·publishable=false.
