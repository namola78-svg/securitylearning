# 정보처리산업기사 테이블·키 — 첫 과정 패키지 검토

2026-10-25 KST · PR #113 HEAD `6f63abd7a9d3eb783f3e75e023a3b7549752b785` 위의 별도 Draft

[본문](drafts/info-process-industrial-engineer/tables-keys/lesson.ko.md) · [문항/실습](drafts/info-process-industrial-engineer/tables-keys/practice.ko.json) · [해설](drafts/info-process-industrial-engineer/tables-keys/answers.ko.md) · [편집 그래프](drafts/info-process-industrial-engineer/tables-keys/learning-package.json) · [현황 V5](SEVEN_PROGRAMME_CONTENT_STATUS_20261025_V5.md)

## 중복을 피한 범위

기존 정보처리기사17모듈의 module·lesson·practice·answers 68파일을 검토했다. 관계형 원고 C10은 정의역·튜플 집합·관계 연산·SQL 중복/NULL 비교이고, C11은 업무 모델·함수 종속·정규화·개설반 식별이다. SQL 루틴/실행계획/성능 원고 C08·C09-A/B·C16과 다른 주제 원고의 기본 범위도 확인했다. 기존 사례·문항·배점·검증 기록을 신규 원고로 복제하지 않는다.

통합 교재 `SecurityLearning-Integrated-Handbook-24-Lessons-20261024.html`, Library `libfile_338e64b2139c8191918a1ccc58525ba9`, 현재47판, 수정시각 `2026-10-25T08:56:09.158350Z`를 확인했다. SQL 테이블·키 입문 본문·목표·6문항·4카드·실습, TD05·TD06·TA06, 관련 무결성 보충 원고와 개념 기록을 선택 검토했다. 교재에 이미 정보처리산업기사 TD06 원고가 있다는 사실과 저장소의 별도 과정 패키지 부재를 구분한다. 전체 교재 동기화나 저장소 밖 모든 원고의 부재 확인은 아니다.

[source-review.json](drafts/info-process-industrial-engineer/tables-keys/source-review.json)에 17모듈 읽기 경로·SHA-256과 중복 회피 결정을 기록했다. [선택 맥락 snapshot](drafts/info-process-industrial-engineer/tables-keys/source-context.snapshot.json)은 현재 교재 바이트 SHA-256·47판·28선택 값의 포인터·해시·원형을 보존한다. 관련 무결성 보충 컬렉션은 읽기 해시만 기록하며 전체를 복제하지 않는다. 이전 교재의 실행 receipt를 이번 실행으로 재사용하지 않는다.

## 새 원고와 온톨로지 후보

새 장비/회차 점검 사례는5목표·5본문 절·4합성 자료·8문항/24비교 기준·8해설·6카드·1실습이다. 44엔티티·142내부 관계·44권리 검토 기록을 연결했다. 형식·엔티티 locator·PROPOSED 관계·권리 envelope는 기존 과정 패키지와 호환하며 별도 additive schema를 사용한다. 기존 schema·runtime DTO·canonical 계약은 바꾸지 않는다.

후보키/기본키/대체키/슈퍼키를 구분하고, 장비·회차 복합 식별을 단일 열의 유일성과 혼동하지 않는다. 필수 값·중복·부모 부재를 다른 제약으로 분류한다. SQLite 일반 텍스트/복합 키의 예외에 의존하지 않도록 NOT NULL을 명시했다. SQL NULL과 빈 문자열·형식 검증도 구분했다. 장비 일련번호 유일성은 가상 규칙이며 실제 제조사·기관 일반 사실이 아니다.

공통 개념과 과정별 맥락의4후보 연결은 [concept-connections.json](drafts/info-process-industrial-engineer/tables-keys/concept-connections.json)에 PROPOSED로 기록했다. SQL 테이블/참조 제약의 공통 핵심과 C11 업무 식별의 다른 과정 맥락을 구분하고 C10 수학적 관계와 동일 개념으로 합치지 않는다. 관계 의미·동일성·정식 선수·학습 효과는 미승인이다.

정보처리산업기사의 공식 세부 출제 항목·적용 판은 미확정이다. 정보처리기사 M10/M11/M20/M21이나 공식 PDF 판·배점을 전용하지 않는다. officialCriterionVersion=null, officialMappings=[], canonicalId/canonicalRelationId=null, reviewer=null이다.

## 검증과 보존

현재 실행 원시 결과는 [QA 근거](validation/evidence/tables-keys-basics/README.md)와 새 실행 receipt로 구분한다. SQLite8사례는 각자 새 :memory: 연결을 사용하고 연결별 foreign_keys=1을 확인한다. 허용2/거절6·세부 제약 오류 이름·전체 before/after 자료·외래 키 검사 결과를 독립 기대값과 비교한다. 학습자 제출이나 실제 장비 점검을 실행한 것은 아니다.

기존 V1–V4 현황·4패키지 원고/schema/QA/receipt·17모듈·공식 매핑·검증기/lock/workflow·제품 코드는 수정하지 않는다. V5는 별도 파일이다. 신규 패키지를 기존17모듈/71문서에 합산하지 않는다. 내부7과정은6 credential/1 program이고 전체 완성 과정은0이다.

새 관계/스키마 QA와 기존 정합성·스키마 검사의 실제 실행 결과는 근거 README에 기록한다. 전체 제품/브라우저·PostgreSQL·운영 DB·동시성·실제 계정/장비·학습자 시험은 NOT_RUN이다. 새 로컬 QA를 원격 CI 통과로 표시하지 않는다. 제출 후 원격 run/job/runner/steps는 PR에 별도로 관찰한다.

## 출처·권리·공개

SQLite 공식 CREATE TABLE §3.5/3.6/3.8과 Foreign Key Support §1/2를2026-10-25에 한정 조회했다. live 문서 판·원문 바이트 SHA·재배포 권리는 미확인이다. 설명·가상 장비 데이터·문제·해설·실습은 새 독자 교육 자료이며 원문 예제를 복제하지 않는다. 독창성 진술이 권리 승인 완료를 뜻하지 않는다.

관계 PROPOSED · 권리 UNKNOWN/확인 HOLD · 전문가 HOLD · 공식 매핑 HOLD · 공개 HOLD · publishable=false. canonical/학습 evidence 쓰기0. 앱/UI/API·운영 DB·main/선행 Draft 병합·배포·원격 CI 재실행·runner/결제/필수 검사 설정 변경 없음.

+
+## 현재 로컬 실행 결과
+
+| 범위 | 결과 |
+| --- | --- |
+| 신규 포맷 | Draft202012 별도3문서 PASS |
+| 내부 연결 | 44엔티티/142관계/44권리/24답안 기준/30로컬 링크 PASS |
+| 선택 원천·맥락 | 교재28값의 포인터/해시·17모듈68파일·4맥락 후보 PASS |
+| 과정 경계 | 7과정·6 credential/1 program·5패키지196고유 엔티티 PASS |
+| SQLite 교육 실습 | Python3.12.14·SQLite3.53.1, 메모리 INSERT8개·허용2/거절6·전체 자료 상태 PASS |
+| 보존 프로필 | ISMS-P/V1·CPPG/V2·정보보안기사/V3·정보보안산업기사/V4 각각3문서/관계 QA PASS |
+| 임시 오류 변형 | 관계·권리·유형·문항 수·SQL 기대값·맥락 타깃6종 모두 거부, 원본 변경0 |
+| 기존 편집 검사 | 필수5개 PASS, 정식71문서 PASS |
+| 통합 입력 안정성 | 콘텐츠290파일/검증14파일/관측214파일, 변경·누락·해시 불일치0 |
+| 전체573/650회귀·제품·브라우저·실제 업무/학습자 시험 | 이번 변경에서 NOT_RUN |
+
+동일 부모에서 별도로 진행된 PR #114는 교재47판의 기존14원고 탐색/대조 연결이고, PR #115는 파일 권한 OS 대조 회귀다. 현재 상태를 확인했으며 두 형제 Draft를 이번 패키지에 병합하거나 그 검증을 이번 실행으로 계산하지 않는다. 새 장비/회차 사례는 기존14원고의 신규 집필 재집계가 아니다.
+