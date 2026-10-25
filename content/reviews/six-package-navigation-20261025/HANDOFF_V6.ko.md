# V6 SW TA07 개념 재사용 검토 안내

고정 PR #121의 기존 세 개념을 찾는 안내다. 새 의미 후보3건이나 sameAs 관계를 만들지 않는다. 기존29건과4건 검토표도 승인 관계로 합산하지 않는다.

[V6 읽기 색인](../../bridges/handbook-v47/PACKAGES_V6.ko.md) · [기존 SW 후보 검토표](../../drafts/sw-weakness/object-authorization/ontology-candidates.ko.md) · [원형/ID](../../drafts/sw-weakness/object-authorization/source-scope.json)

## 소프트웨어 보안 설계 — C14

- 기존 편집 ID: `editorial:concept:d33736c2-1e2a-5097-809b-58ea1e93c06f`
- 정의(양쪽 값 동일): 자산·보안 요구·위험에 대응하는 구성과 데이터 흐름의 보호 방식을 결정하는 활동.
- 원형 포인터: `content/bridges/handbook-v47/source-values.json` → `/contentOntologyDraft/concepts/14`
- 값 SHA-256: `6b3f2a39a80d17f92b66a5e6c261e9b1a0c96a37275c78ba2c7c6ba37ccaba63`
- 원형 판: 교재 v47 선택 snapshot. 개별 개념의 승인 판 없음. 패키지 draft-1은 편집 구성 판이다.
- 원형 상태: NOT_REVIEWED / 패키지 연결: PROPOSED. 상태 승격이나 전문가 승인 아님.
- 원형 범위 주석: 기존 가상 인가 콜백 사례를 유지하고 CAP에서 SQLite 수강·배정 조회와 가상 본문 읽기를 연결했다. CAP의 요청 18회는 부분 실행 근거이며 실제 인증·정책 원천·HTTP·운영 DB·캐시·동시 철회 원자성·전체 보안 적합성은 검증하지 않았다.
- 지원 자료: block/TA07-B4, block/TA07-B2, block/TA07-B1, block/TA07-B3, explanation/TA07-Q2-A, explanation/TA07-Q3-A, explanation/TA07-Q1-A, practice/TA07-EX1, objective/TA07-O2, objective/TA07-O3, question/TA07-Q3, question/TA07-Q1, question/TA07-Q2, objective/TA07-O1
- 검토자/판정: null. semanticEquivalenceApproved=false·officialMappingApproved=false.

## 대상별 인가 — S-OBJECT-AUTHORIZATION

- 기존 편집 ID: `editorial:concept:896e3d6a-e30f-5e5c-80e3-8b9bd952b710`
- 정의(양쪽 값 동일): 신뢰된 주체가 특정 대상에 특정 행위를 할 수 있는지 현재 조건으로 판단하는 과정.
- 원형 포인터: `content/bridges/handbook-v47/source-values.json` → `/contentOntologyDraft/concepts/26`
- 값 SHA-256: `f5df09a7ed83df7ee6832542c3821984468a6c0e99ff6354d2148e4fef145ea5`
- 원형 판: 교재 v47 선택 snapshot. 개별 개념의 승인 판 없음. 패키지 draft-1은 편집 구성 판이다.
- 원형 상태: NOT_REVIEWED / 패키지 연결: PROPOSED. 상태 승격이나 전문가 승인 아님.
- 원형 범위 주석: 현재 교재의 설명·자체 교육 계약에서 추출한 개념 초안이다. 정식 용어·출제기준과의 동등성을 뜻하지 않는다.
- 지원 자료: block/TA07-B4, block/TA07-B2, block/TA07-B1, block/TA07-B3, explanation/TA07-XQ1-A, explanation/TA07-Q2-A, explanation/TA07-Q3-A, explanation/TA07-Q1-A, flashcard/TA07-F2, flashcard/TA07-F3, flashcard/TA07-F1, practice/TA07-EX1, question/TA07-XQ1, objective/TA07-O2, objective/TA07-O3, question/TA07-Q3, question/TA07-Q1, question/TA07-Q2, objective/TA07-O1
- 검토자/판정: null. semanticEquivalenceApproved=false·officialMappingApproved=false.

## 검증 근거의 범위 — S-EVIDENCE-SCOPE

- 기존 편집 ID: `editorial:concept:6ce5ba0e-9cbe-513f-a4ae-2ad40e13f4e2`
- 정의(양쪽 값 동일): 실행·관찰·계획의 상태와 적용 환경을 구분해 확인한 주장과 미검증 주장을 나누는 개념.
- 원형 포인터: `content/bridges/handbook-v47/source-values.json` → `/contentOntologyDraft/concepts/34`
- 값 SHA-256: `fe373a19874b340076bd9f1d3d5fab942e083c2b3ca71d077ed2e5cb5e44dc83`
- 원형 판: 교재 v47 선택 snapshot. 개별 개념의 승인 판 없음. 패키지 draft-1은 편집 구성 판이다.
- 원형 상태: NOT_REVIEWED / 패키지 연결: PROPOSED. 상태 승격이나 전문가 승인 아님.
- 원형 범위 주석: 현재 교재의 설명·자체 교육 계약에서 추출한 개념 초안이다. 정식 용어·출제기준과의 동등성을 뜻하지 않는다.
- 지원 자료: block/TA07-B4, block/TA07-B2, block/TA07-B1, block/TA07-B3, explanation/TA07-XQ1-A, explanation/TA07-Q2-A, explanation/TA07-Q3-A, explanation/TA07-Q1-A, flashcard/TA07-F4, practice/TA07-EX1, question/TA07-XQ1, objective/TA07-O2, objective/TA07-O3, question/TA07-Q3, question/TA07-Q1, question/TA07-Q2, objective/TA07-O1
- 검토자/판정: null. semanticEquivalenceApproved=false·officialMappingApproved=false.

## 사람이 확인할 경계

- 인증 fixture와 현재 주체·객체·행위·소유/배정 인가를 구분한다.
- G4는 소유권 없음 전제를 유지한다. 직렬 요청 철회 반영과 동시 철회·캐시 보장을 구분한다.
- 원본 NOT_RUN·과거 C14/CAP 근거·새 모델 관찰·실제 취약점 재현을 전용하지 않는다.
- TD07의 입력 계약을 TA07의 인가나 실제 파일 안전성 판정과 동등하게 취급하지 않는다.
- 정의/ID 일치는 편집 원형 재사용 확인이며 공식 용어·과정 기준·의미 적합성·권리의 승인이 아니다.

공식 매핑·canonical ID·전문가·권리 확인·공개 HOLD·권리 UNKNOWN·publishable=false. 이 문서는 사람의 판정을 대신 기록하지 않는다.
