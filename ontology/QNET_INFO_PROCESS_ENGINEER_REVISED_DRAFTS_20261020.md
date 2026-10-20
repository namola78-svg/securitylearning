# 정보처리기사 개념 검토 개정 초안 2차

작성일: 2026-10-20 (Asia/Seoul). 지정 검토자: 이기영. 실제 작성자: Codex AI. 방법: `AI_DELEGATED_BY_NAMED_REVIEWER`.

이 문서는 이전 위임 판단에서 권고한 수정·분리를 후속 검토가 가능한 정의와 연결 후보로 구체화한다. **개념 후보 17개, 원문 위치 연결 후보 38개, 관계 후보 5개, 기술 참고자료 18개**다. 출제기준 전체를 덮는 목록이 아니다. 원래 16개 개념 초안, 62개 의미·20개 권리 위임 판단과 원문 확인 기록은 보존한다.

짝인 [검토용 JSON](QNET_INFO_PROCESS_ENGINEER_REVISED_DRAFTS_20261020.json)이 정의·포함/제외 범위·원문 locator·기간·이력·판정 근거를 담는다. 정식 DTO·fixture·DB import 또는 런타임 입력 형식이 아니다.

## 기준과 승인 경계

기준 커밋은 [`17d7a52efa6f9be28141d24c6d9fd102466868e2`](https://github.com/namola78-svg/securitylearning/tree/17d7a52efa6f9be28141d24c6d9fd102466868e2)이다.

| 기준 자료 | 고정 blob |
| --- | --- |
| [기존 개념 초안](QNET_INFO_PROCESS_ENGINEER_CONCEPT_DRAFTS_20261020.json) | `7dec2d2a4ea4c0e03d505befe46249994815b4e0` |
| [위임 판단 입력표](QNET_INFO_PROCESS_ENGINEER_REVIEW_WORKSHEET_20261020.json) | `3b11ac1c6e9b99b4a8349caf85059ae950ac3968` |
| [C12 별도 보강](QNET_INFO_PROCESS_ENGINEER_C12_EVIDENCE_20261020.json) | `4a5cf9224c8d1d2b2b268473d04efefab700f8fd` |

사용자가 “검토자명은 이기영, 나머지는 니가 판단해”라고 위임한 범위에서 작성했다. 이기영이 모든 항목을 직접 심사했다는 개인 전문가 확인은 기록하지 않는다. 새 후보에 대한 최종 심사가 완료됐다고 주장하지 않는다.

- 모든 개념 정의는 `PROPOSED`, 모든 출제기준 연결은 `PROPOSED / UNRESOLVED`다.
- canonical Concept/ExamItem ID와 전문가 승인 필드는 모두 비어 있다. 공식 매핑 생성·상태 승격·개인 전문가 확인·재이용 승인 완료는 각각 0건이다.
- `C*`, `M*`, `R*`는 묶음 안의 로컬 식별자다. 이전 판과 비교할 때 판 번호와 기준 commit/blob을 함께 사용한다.
- 이전 위임 판단은 `priorDelegatedAssessment`에 보존한다. 그 판단을 바뀐 정의의 승인으로 승계하지 않는다.
- 원문 확인, 개념 의미 판단, 실제 전문가 승인, 저작권·재이용 허락과 공개 결정은 독립이다. **권리 UNKNOWN / 공개 HOLD**를 유지한다.
- 원문을 새로 확보하거나 재해시하지 않았다. 원문 PDF·전체 추출문이나 참고문헌 본문을 이 변경에 추가하지 않는다.

## 이번 판의 변경

| 기존 후보 | 개정 후보 | 구체화한 내용 | 영향 연결 |
| --- | --- | --- | --- |
| C03 | C03 | 정의 문장과 포함·제외 범위를 모델 검토 활동으로 좁힘 | M03, M18, M29, M35 |
| C08 | C08 | BR03-A의 DBMS 저장 프로시저 명칭·정의·범위 반영; 별도 중복 노드 없음 | M08, M30, M36 |
| C09 | C09-A, C09-B | split-draft-2를 두 로컬 후보로 구체화; M09 로컬 비교 대상만 C09-B로 이동 | M09 |
| C10 | C10 | B16의 정의역·튜플·관계 집합을 핵심 정의로 좁힘; 관계 연산·정규화 전체 검증 주장은 제외 | M10, M20 |
| C12 | C12 | 정의는 그대로 두고 별도 B18 메타데이터를 정규화해 참조 추가; B10 미검증 보존 | M12, M22 |

C09는 이번 판에서 C09-A/B 두 로컬 초안으로 표현한다. 기존 C09와 원래 정의·범위안은 기준 자료에 그대로 남는다. 이 편집상의 분리는 공식 `supersedes` 관계나 canonical 채택이 아니다. C08은 같은 로컬 후보의 명칭·범위를 좁혔으며 중복 노드를 만들지 않았다. C11의 BR02 전체 분리와 BR03-B의 애플리케이션 데이터 접근 루틴은 구체화하지 않았다.

개정 초안 작성 시 C03·C08·C09·C10과 연결된 **10개** 항목을 재대조 필요로 표시했다. 후속 공식 뷰어 확인으로 이 10개의 대상 본문 대조는 완료했지만 의미 판단은 부분 겹침 권고 4개·미해결 6개다. 실제 연결 상태는 바꾸지 않는다. 나머지 28개는 과거 편집 비교 메모를 승계하며 이번 본문 재확인의 대상이 아니다.

## 공식 원문과 적용기간

문서 신원과 확인 범위는 [공식 원천 레지스트리](official-source-registry.md)와 [원문 대조 기록](QNET_INFO_PROCESS_ENGINEER_REVIEW_20261020.md)을 따른다.

| 판 / source ID | 공식 보고서 | 확보 PDF / 적용기간 | SHA-256 |
| --- | --- | --- | --- |
| 2026 / `qnet-info-process-engineer-2026` | [jmCd=1320, mcrtrNo=991](https://www.q-net.or.kr/pageLink.do?link=cst/cstReport&jmCd=1320&mcrtrNo=991) | 24쪽; 2026-01-01~2026-12-31 양 끝 포함; 종료일 제외 변환안 2027-01-01 | `b101e42b1736790ef9df54b10f2900bf933c3d68348675a5e1ef37843291c91b` |
| 2027-2029 / `qnet-info-process-engineer-2027-2029` | [jmCd=1320, mcrtrNo=1453](https://www.q-net.or.kr/pageLink.do?link=cst/cstReport&jmCd=1320&mcrtrNo=1453) | 23쪽; 2027-01-01~2029-12-31 양 끝 포함; 종료일 제외 변환안 2030-01-01 | `1fe8466be9b169a68cf87fdc27df66c931b8b84b041acab4a34b07bec1eccf4f` |

두 문서의 상태는 `SOURCE_DOCUMENT_VERIFIED`다. 확보 바이트의 PDF 해시는 발행기관의 안정된 체크섬·서명 확인이 아니다. 적용기간은 연결 대상 출처에 속하며 재사용 개념의 수명으로 복사하지 않는다.

## 개념 후보 17개

모든 별칭은 검토 후보이며 공식 용어의 의미 동등성을 선언하지 않는다. 다음 정의는 독립 편집 초안이다.

### C01 · 현행 시스템 분석

영문 후보: As-is system analysis. 정의 판: `draft-1`. 편집 처리: `DEFERRED_FOR_MORE_EVIDENCE`.

**정의:** 변경 대상 시스템의 기능·구성·운영 환경과 제약을 조사하여 현재 상태와 변경 시 고려사항을 기술하는 활동.

- 포함: 기능과 구성 파악; 운영 환경·성능 제약 조사; 목표 시스템 검토에 필요한 현황 정리.
- 제외: 목표 시스템 설계 전체; 성능 튜닝 자체; 보안 진단 전부.
- 별칭 후보: 현행 시스템 분석하기.
- 정의 참고: 미확보. 문헌의 부분 지지가 정의·공식 범위 전체 확인을 뜻하지 않는다.
- 검토 쟁점: 현황 조사와 목표 시스템 기술을 하나의 개념으로 둘지, 별도 개념으로 나눌지? Q-net의 비즈니스 융합 분석 범위를 모두 포함하는가?
- 근거 한계: B15는 기존 시스템·외부 인터페이스 제약 일부만 뒷받침한다. 플랫폼·성능·DBMS·비즈니스 융합 분석 전체의 경계는 확인이 더 필요하다.

### C02 · 소프트웨어 요구사항 검토

영문 후보: Software requirements review. 정의 판: `draft-1`. 편집 처리: `DEFINITION_CARRIED_FORWARD`.

**정의:** 소프트웨어 요구사항의 명확성·일관성·검증 가능성과 개발 영향을 정해진 기준으로 살피고 문제점을 기록하는 활동.

- 포함: 요구사항 품질 검토; 기준·절차에 따른 확인; 개발 영향 검토.
- 제외: 완성 소프트웨어의 동작 시험; 요구 도출·협상 전부; 형식 증명.
- 별칭 후보: 요구사항 확인, 요구사항 확인하기.
- 정의 참고: B05. 문헌의 부분 지지가 정의·공식 범위 전체 확인을 뜻하지 않는다.
- 검토 쟁점: Q-net 필기 세부항목의 요구분석기법·UML·애자일은 이 정의보다 넓다. 해당 항목을 분할해야 하는가?

### C03 · 분석모델 검토

영문 후보: Analysis model review. 정의 판: `draft-2`. 편집 처리: `REVISION_PREPARED_PENDING_REVIEW`.

**정의:** 요구와 업무를 표현한 분석모델의 적절성·일관성과 개발 영향을 검토하고 보완 의견을 기록하는 활동.

- 포함: 모델과 요구의 대응 검토; 모델의 적절성·일관성 및 개발 영향 검토; 보완 의견 기록.
- 제외: 모델 작성 활동 전체; 모델링·요구사항 도구 숙련 전체; UML·모든 모델링 기법 전체; 모델의 수학적 형식 검증 전체.
- 별칭 후보: 분석모델 확인, 분석모델 확인하기.
- 정의 참고: B05. 문헌의 부분 지지가 정의·공식 범위 전체 확인을 뜻하지 않는다.
- 검토 쟁점: NASA B05의 관련 절을 바탕으로 좁힌 편집 정의다. 분석모델의 모든 적절성·일관성 기준을 검증한 것은 아니므로 M03/M18/M29/M35의 범위를 새 정의와 다시 비교해야 한다.

### C04 · 자료구조

영문 후보: Data structure. 정의 판: `draft-1`. 편집 처리: `DEFINITION_CARRIED_FORWARD`.

**정의:** 데이터를 저장·접근·갱신하는 연산과 함께 데이터 요소를 조직하는 방식.

- 포함: 구조와 연산의 관계; 추상적 동작과 구현의 구분; 스택·큐·리스트 등 구조의 분류.
- 제외: 개별 언어 문법 전체; 알고리즘 전체; 데이터베이스 스키마 전체.
- 별칭 후보: 데이터 구조.
- 정의 참고: B01. 문헌의 부분 지지가 정의·공식 범위 전체 확인을 뜻하지 않는다.
- 검토 쟁점: 신판의 단일 자료구조 세세항목이 구판 스택·큐·리스트와 어느 정도 겹치는가? 포함 관계를 공식 범위로 추론하지 않는다.

### C05 · 스택

영문 후보: Stack. 정의 판: `draft-1`. 편집 처리: `DEFINITION_CARRIED_FORWARD`.

**정의:** 가장 나중에 추가한 요소를 먼저 제거하는 LIFO 규칙의 자료구조.

- 포함: push·pop의 추상 동작; 최상단 요소 접근.
- 제외: 프로세스 호출 스택의 구체 구현 전체; FIFO 큐; 스레드 안전성 자동 보장.
- 별칭 후보: stack.
- 정의 참고: B02. 문헌의 부분 지지가 정의·공식 범위 전체 확인을 뜻하지 않는다.
- 검토 쟁점: 추상 자료형과 배열·연결 구조 구현을 어느 깊이까지 포함할지? 신판에 스택 명시가 없다는 점을 유지한다.

### C06 · 큐

영문 후보: Queue. 정의 판: `draft-1`. 편집 처리: `DEFINITION_CARRIED_FORWARD`.

**정의:** 먼저 추가한 요소를 먼저 제거하는 FIFO 규칙의 자료구조.

- 포함: 추가·제거 연산; 선입선출 순서.
- 제외: 우선순위 큐의 우선순위 규칙; 분산 메시지 브로커 전체; LIFO 스택.
- 별칭 후보: queue.
- 정의 참고: B03. 문헌의 부분 지지가 정의·공식 범위 전체 확인을 뜻하지 않는다.
- 검토 쟁점: 단순 FIFO 큐와 원형 큐·덱·우선순위 큐를 별도 개념으로 둘지? 신판의 상위 표현만으로 연결하지 않는다.

### C07 · 리스트

영문 후보: List. 정의 판: `draft-1`. 편집 처리: `DEFINITION_CARRIED_FORWARD`.

**정의:** 요소를 순서 있는 열로 다루며 위치와 순서에 따라 접근·삽입·삭제를 정의하는 자료구조.

- 포함: 순서 있는 요소 열; 배열 기반·연결 기반 구현 가능성.
- 제외: 연결 리스트만으로 범위 한정; 집합의 무순서 의미; 프로그래밍 언어별 list API 전체.
- 별칭 후보: list.
- 정의 참고: B04. 문헌의 부분 지지가 정의·공식 범위 전체 확인을 뜻하지 않는다.
- 검토 쟁점: 구판의 리스트 등에서 등으로 열린 범위와 이 개념의 차이는 무엇인가? 리스트와 연결 리스트를 분리할지?

### C08 · DBMS 저장 프로시저

영문 후보: DBMS stored procedure. 정의 판: `draft-2`. 편집 처리: `REVISION_PREPARED_PENDING_REVIEW`.

**정의:** DBMS에 정의하고 호출하여 데이터베이스 작업의 절차를 수행하는 이름 있는 루틴.

- 포함: DBMS 내부 정의·호출; 매개변수와 본문.
- 제외: 애플리케이션의 모든 데이터 접근 코드; 모든 DBMS 호출·트랜잭션 규칙 일반화.
- 별칭 후보: 저장 프로시저, stored procedure.
- 정의 참고: B06. 문헌의 부분 지지가 정의·공식 범위 전체 확인을 뜻하지 않는다.
- 검토 쟁점: BR03-A의 DBMS 저장 프로시저 범위를 편집 판에 반영했다. 필기 프로시저의 실행 주체·저장 위치와 실기의 전체 평가 범위는 미판정이다. 별도 중복 개념이나 BR03-B를 만들지 않는다.

### C09-A · 쿼리 실행계획 분석

영문 후보: Query plan analysis. 정의 판: `draft-2`. 편집 처리: `SPLIT_DRAFT_PREPARED`.

**정의:** 쿼리의 실행계획 노드와 추정 비용·예상 행 수를 해석하여 처리 방식과 예상 비용 특성을 설명하는 활동.

- 포함: 계획 노드와 처리 경로 해석; 추정 비용·예상 행 수의 의미 구분.
- 제외: 추정 비용을 실제 밀리초로 취급; 실제 실행 성능 측정 전체; 쿼리 변경 자체와 성능 개선 보장.
- 별칭 후보: 없음.
- 정의 참고: B07. 문헌의 부분 지지가 정의·공식 범위 전체 확인을 뜻하지 않는다.
- 검토 쟁점: PostgreSQL 18의 구현별 문헌이다. 구판 Q-net 성능 측정 항목이 이 활동을 포함하는지는 미판정이다.

### C09-B · 쿼리 실행 성능 측정

영문 후보: Query execution performance measurement. 정의 판: `draft-2`. 편집 처리: `SPLIT_DRAFT_PREPARED`.

**정의:** 정해진 데이터·환경·실행 조건에서 쿼리를 실행하여 실행 시간과 계획 노드별 실제 행 수를 관찰하고 조건과 함께 기록하는 활동.

- 포함: 실행 조건과 관찰값 기록; 추정치와 실제 시간·행 수 구분; 행 수와 반복 횟수 등 도구 값의 의미 확인.
- 제외: 처리량·부하 시험 방법 전체; 반복 측정의 통계 설계; 추정 비용만을 실측으로 보고; 측정만으로 최적화 성공 단정.
- 별칭 후보: 없음.
- 정의 참고: B07. 문헌의 부분 지지가 정의·공식 범위 전체 확인을 뜻하지 않는다.
- 검토 쟁점: 현재 문헌으로 읽은 시간·실제 행 수의 사례로 범위를 좁혔다. 일반 벤치마크·QPS/TPS 측정은 별도 근거와 검토가 필요하다.

### C10 · 관계형 데이터 모델

영문 후보: Relational data model. 정의 판: `draft-2`. 편집 처리: `REVISION_PREPARED_PENDING_REVIEW`.

**정의:** 데이터를 정의역에서 취한 값으로 이루어진 튜플의 집합인 관계들을 통해 표현하는 데이터 모델.

- 포함: 정의역에서 취한 값; 튜플과 관계의 집합적 표현.
- 제외: SQL 테이블과 수학적 관계의 완전 동일시; 중복 행·NULL·행 순서 등 SQL 동작의 일반화; 키·무결성 제약·관계 연산·정규화의 전체 이론; 데이터 모델링 활동 전체.
- 별칭 후보: 관계 데이터 모델, relational model.
- 정의 참고: B16, B08. 문헌의 부분 지지가 정의·공식 범위 전체 확인을 뜻하지 않는다.
- 검토 쟁점: B16 §1.3의 관계·튜플·정의역을 핵심 범위로 삼았다. B08은 구현 입문 배경이며 정의 전체를 독립 검증하지 않는다. M10/M20의 공식 평가 범위를 재비교해야 한다.

### C11 · 데이터 모델링

영문 후보: Data modeling. 정의 판: `draft-1`. 편집 처리: `DEFERRED_PENDING_SCOPE_REVISION_AND_EVIDENCE`.

**정의:** 업무의 데이터와 관계·제약을 식별하여 개념적 또는 논리적 표현으로 조직하고 설계를 검토하는 활동.

- 포함: 개체·관계·제약 식별; 개념·논리 수준 표현; 모델 품질 검토.
- 제외: 관계형 모델 자체와의 동일시; 물리 저장공간 구현 전체; 정규화 한 기법만으로 한정.
- 별칭 후보: 데이터 모델링 및 설계, data modelling.
- 정의 참고: B09. 문헌의 부분 지지가 정의·공식 범위 전체 확인을 뜻하지 않는다.
- 검토 쟁점: 개념 모델링·논리 모델링·정규화·품질 검증을 각각 나눌지? 원문 세부항목은 이 초안보다 여러 기법을 포괄한다.
- 근거 한계: 개념적 모델링과 논리 설계의 경계를 나누되 BR02 전체의 즉시 채택은 보류한다. 특히 논리 설계 절차·정규화·품질 검증의 기술 근거를 보강해야 한다.

### C12 · 셸 스크립트

영문 후보: Shell script. 정의 판: `draft-1`. 편집 처리: `DEFINITION_CARRIED_FORWARD`.

**정의:** 셸이 해석하는 명령을 텍스트 파일에 기록하여 실행할 수 있게 한 프로그램.

- 포함: 셸 명령의 파일화; 해석할 셸과 실행 환경의 구분.
- 제외: 모든 스크립트 언어; Bash 문법을 모든 셸에 일반화; 운영체제 전체.
- 별칭 후보: shell script, 쉘 스크립트.
- 정의 참고: B18, B10. 문헌의 부분 지지가 정의·공식 범위 전체 확인을 뜻하지 않는다.
- 검토 쟁점: 표준 셸과 Bash 등 구현별 범위를 나눌지? 기술 출처 본문 확보가 필요하며 원문 쉘 표기를 편집 명칭 셸로 덮어쓰지 않는다.
- 근거 한계: B18 배포 manpage에서 핵심 설명을 대조했다. B10은 본문 미확보 상태를 보존하며 모든 셸·POSIX나 공식 평가 동등성을 검증한 것이 아니다.

### C13 · OSI 기본참조모델

영문 후보: OSI basic reference model. 정의 판: `draft-1`. 편집 처리: `DEFINITION_CARRIED_FORWARD`.

**정의:** 개방형 시스템 간 통신 기능을 일곱 계층으로 나누고 계층 간 관계를 설명하는 개념적 참조 체계.

- 포함: 일곱 계층의 역할; 서비스·인터페이스·프로토콜 구분.
- 제외: 인터넷 프로토콜 스택과의 일대일 동일시; 특정 구현의 적합성 보장; 구판 네트워크 7계층이 OSI라는 자동 판정.
- 별칭 후보: OSI 계층형 모델, OSI 7계층 모델.
- 정의 참고: B11. 문헌의 부분 지지가 정의·공식 범위 전체 확인을 뜻하지 않는다.
- 검토 쟁점: 구판 네트워크 7 계층을 OSI 별칭으로 승인할 근거가 있는가? 원문 표기 차이와 동등성 판정을 구분한다.

### C14 · 소프트웨어 보안 설계

영문 후보: Software security design. 정의 판: `draft-1`. 편집 처리: `DEFINITION_CARRIED_FORWARD`.

**정의:** 소프트웨어의 보안 요구와 위험을 분석하여 구조·구성요소·데이터 흐름의 보호 방식을 결정하고 근거를 기록하는 활동.

- 포함: 보안 요구와 설계 결정 연결; 위협·위험을 고려한 설계; 설계 근거 기록.
- 제외: 보안 코딩·시험 전체; 인프라 보안 설계 전체; 시스템 인증·법적 적합성 보장.
- 별칭 후보: SW개발 보안 설계.
- 정의 참고: B12. 문헌의 부분 지지가 정의·공식 범위 전체 확인을 뜻하지 않는다.
- 검토 쟁점: Q-net 실기 세부항목의 구현 환경·일정 계획까지 포함할지, 분리할지? 일반 보안 설계 데모와 소프트웨어 범위를 비교해야 한다.

### C15 · 입력값 검증

영문 후보: Input validation. 정의 판: `draft-1`. 편집 처리: `DEFINITION_CARRIED_FORWARD`.

**정의:** 입력 데이터를 사용하기 전에 기대한 형식·자료형과 업무 의미상의 제약을 만족하는지 확인하여 부적합 입력을 처리하는 통제.

- 포함: 구문·의미 제약 확인; 허용 값·범위 규칙; 부적합 입력 처리.
- 제외: 출력 인코딩 자체; 인가 판단; SQL 매개변수화 자체; 입력 정제와의 자동 동일시.
- 별칭 후보: 입력 데이터 검증.
- 정의 참고: B13. 문헌의 부분 지지가 정의·공식 범위 전체 확인을 뜻하지 않는다.
- 검토 쟁점: Q-net 입력데이터 검증 및 표현의 표현 범위를 별도 개념으로 나눌지? 검증보다 넓은 원문 범위를 축소 매핑하지 않는다.

### C16 · 스칼라 사용자 정의 DB 함수

영문 후보: Scalar user-defined database function. 정의 판: `draft-1`. 편집 처리: `DEFINITION_CARRIED_FORWARD`.

**정의:** 사용자가 DBMS에 정의하고 인자에 대한 연산 결과를 단일 값으로 반환하도록 한 함수.

- 포함: 함수 정의·인자·반환 형식; 쿼리에서 함수 호출.
- 제외: 집합·테이블 반환 함수 전체; 프로시저와의 동일시; 입력에 대한 출력의 불변성·무부작용 자동 보장.
- 별칭 후보: 스칼라 사용자 정의 함수.
- 정의 참고: B14. 문헌의 부분 지지가 정의·공식 범위 전체 확인을 뜻하지 않는다.
- 검토 쟁점: 필기의 사용자 정의 함수는 더 넓을 수 있다. 실기의 단일 값 반환 문맥과 분리해 검토하고 작성ㄴ할 표기의 교정 의도는 미검증으로 둔다.

## 원문 위치 연결 후보 38개

모든 실제 연결의 `mappingStage / matchKind`는 `PROPOSED / UNRESOLVED`다. 표의 ‘이전 권고’는 기준 판에 대한 AI 위임 편집 판단(부분 겹침 26개·미해결 12개)이며 이번 수정 정의의 매핑 판정이 아니다. JSON에는 이전 판단과 적용 대상, 새 판의 재대조 필요 여부를 분리했다.

M09의 로컬 대상만 C09-B로 옮겼다. Q-net의 “쿼리(Query) 성능 측정” 전체가 시간·실제 행 수 측정과 일치한다는 판단은 보류한다. C09-A에는 공식 연결 후보를 만들지 않았다. 신판 튜닝·최적화 항목으로 동일성을 확장하지 않는다.

| 연결 | 개정 대상 | 원문 판·모드·물리 쪽 | 원문 항목 표기 | 이전 권고 | 본문 대조·검토 상태 |
| --- | --- | --- | --- | --- | --- |
| M01 | C01 | 2026 / WRITTEN / 1 | 1. 현행 시스템 분석 | UNRESOLVED | 기준 메모 승계 |
| M02 | C02 | 2026 / WRITTEN / 1 | 2. 요구사항 확인 | UNRESOLVED | 기준 메모 승계 |
| M03 | C03 | 2026 / WRITTEN / 1 | 3. 분석모델 확인 | UNRESOLVED | 본문 대조 완료·의미 미해결 |
| M04 | C04 | 2026 / WRITTEN / 2, 3 | 1. 자료구조 | OVERLAPPING_SCOPE | 기준 메모 승계 |
| M05 | C05 | 2026 / WRITTEN / 2 | 1. 스택 | OVERLAPPING_SCOPE | 기준 메모 승계 |
| M06 | C06 | 2026 / WRITTEN / 2 | 2. 큐 | OVERLAPPING_SCOPE | 기준 메모 승계 |
| M07 | C07 | 2026 / WRITTEN / 3 | 3. 리스트 등 | OVERLAPPING_SCOPE | 기준 메모 승계 |
| M08 | C08 | 2026 / WRITTEN / 3 | 1. 프로시저 | UNRESOLVED | 본문 대조 완료·의미 미해결 |
| M09 | C09-B | 2026 / WRITTEN / 3 | 1. 쿼리(Query) 성능 측정 | UNRESOLVED | 본문 대조 완료·의미 미해결 |
| M10 | C10 | 2026 / WRITTEN / 5 | 1. 관계 데이터 모델 | OVERLAPPING_SCOPE | 본문 대조 완료·의미 미해결 |
| M11 | C11 | 2026 / WRITTEN / 5 | 1. 데이터모델링 및 설계 | UNRESOLVED | 기준 메모 승계 |
| M12 | C12 | 2026 / WRITTEN / 8 | 5. shell script | OVERLAPPING_SCOPE | 기준 메모 승계 |
| M13 | C13 | 2026 / WRITTEN / 8 | 2. 네트워크 7 계층 | UNRESOLVED | 기준 메모 승계 |
| M14 | C14 | 2026 / WRITTEN / 9 | 1. SW개발 보안 설계 | OVERLAPPING_SCOPE | 기준 메모 승계 |
| M15 | C15 | 2026 / WRITTEN / 9 | 2. 입력데이터 검증 및 표현 | OVERLAPPING_SCOPE | 기준 메모 승계 |
| M16 | C16 | 2026 / WRITTEN / 4 | 3. 사용자 정의 함수 | UNRESOLVED | 기준 메모 승계 |
| M17 | C02 | 2027-2029 / WRITTEN / 1 | 1. 요구사항 확인 | UNRESOLVED | 기준 메모 승계 |
| M18 | C03 | 2027-2029 / WRITTEN / 1 | 2. 분석모델 확인 | UNRESOLVED | 본문 대조 완료·의미 미해결 |
| M19 | C04 | 2027-2029 / WRITTEN / 7 | 2. 자료구조 | OVERLAPPING_SCOPE | 기준 메모 승계 |
| M20 | C10 | 2027-2029 / WRITTEN / 5 | 1. 관계 데이터 모델 | OVERLAPPING_SCOPE | 본문 대조 완료·의미 미해결 |
| M21 | C11 | 2027-2029 / WRITTEN / 5 | 2. 데이터모델링 및 설계 | UNRESOLVED | 기준 메모 승계 |
| M22 | C12 | 2027-2029 / WRITTEN / 7 | 5. 쉘 스크립트 | OVERLAPPING_SCOPE | 기준 메모 승계 |
| M23 | C13 | 2027-2029 / WRITTEN / 8 | 2. OSI 계층형 모델 | OVERLAPPING_SCOPE | 기준 메모 승계 |
| M24 | C14 | 2027-2029 / WRITTEN / 8, 9 | 1. SW개발 보안 설계 | OVERLAPPING_SCOPE | 기준 메모 승계 |
| M25 | C15 | 2027-2029 / WRITTEN / 8 | 2. 입력데이터 검증 및 표현 | OVERLAPPING_SCOPE | 기준 메모 승계 |
| M26 | C16 | 2027-2029 / WRITTEN / 4 | 3. 사용자 정의 함수 | UNRESOLVED | 기준 메모 승계 |
| M27 | C01 | 2026 / PRACTICAL / 11, 12 | 1. 현행 시스템 분석하기 | OVERLAPPING_SCOPE | 기준 메모 승계 |
| M28 | C02 | 2026 / PRACTICAL / 12 | 2. 요구사항 확인하기 | OVERLAPPING_SCOPE | 기준 메모 승계 |
| M29 | C03 | 2026 / PRACTICAL / 12 | 3. 분석모델 확인하기 | OVERLAPPING_SCOPE | 본문 대조 완료·부분 겹침 권고 |
| M30 | C08 | 2026 / PRACTICAL / 20 | 1. 절차형 SQL 작성하기 | OVERLAPPING_SCOPE | 본문 대조 완료·부분 겹침 권고 |
| M31 | C14 | 2026 / PRACTICAL / 21 | 1. SW개발 보안 설계하기 | OVERLAPPING_SCOPE | 기준 메모 승계 |
| M32 | C16 | 2026 / PRACTICAL / 20 | 1. 절차형 SQL 작성하기 | OVERLAPPING_SCOPE | 기준 메모 승계 |
| M33 | C01 | 2027-2029 / PRACTICAL / 10, 11 | 1. 현행 시스템 분석하기 | OVERLAPPING_SCOPE | 기준 메모 승계 |
| M34 | C02 | 2027-2029 / PRACTICAL / 11 | 2. 요구사항 확인하기 | OVERLAPPING_SCOPE | 기준 메모 승계 |
| M35 | C03 | 2027-2029 / PRACTICAL / 11 | 3. 분석모델 확인하기 | OVERLAPPING_SCOPE | 본문 대조 완료·부분 겹침 권고 |
| M36 | C08 | 2027-2029 / PRACTICAL / 19 | 1. 절차형 SQL 작성하기 | OVERLAPPING_SCOPE | 본문 대조 완료·부분 겹침 권고 |
| M37 | C14 | 2027-2029 / PRACTICAL / 20 | 1. SW개발 보안 설계하기 | OVERLAPPING_SCOPE | 기준 메모 승계 |
| M38 | C16 | 2027-2029 / PRACTICAL / 19 | 1. 절차형 SQL 작성하기 | OVERLAPPING_SCOPE | 기준 메모 승계 |

전체 과목·주요항목·세부항목·세세항목 원문, 인쇄 번호와 형제 위치, 표 추출 행, source ID와 날짜는 JSON에 보존한다. 구판 DB 세부항목 번호 충돌은 임의로 교정하지 않는다. 원문 locator 38개·두 출처의 날짜/해시는 기준과 동일하다.

## 개념 간 관계 후보 5개

| 관계 | 방향 | 유형 | 개정 판의 처리 |
| --- | --- | --- | --- |
| R01 | C05 → C04 | `broader` | 기준 편집 권고 승계; PROPOSED |
| R02 | C06 → C04 | `broader` | 기준 편집 권고 승계; PROPOSED |
| R03 | C07 → C04 | `broader` | 기준 편집 권고 승계; PROPOSED |
| R04 | C10 → C11 | `related` | C11 범위 수정 후 재검토 |
| R05 | C14 → C15 | `related` | 기준 편집 권고 승계; PROPOSED |

`broader`는 구체 개념에서 일반 개념으로 향한다. 세 계층 연결은 순환이 없다. `related`는 조회 시 대칭으로 해석하되 후보 쌍은 한 방향만 기록한다. 위 관계에서 동일성·선수학습 의존성을 추론하지 않는다.

## 보류와 근거 한계

| 항목 | 상태 | 이유 |
| --- | --- | --- |
| C01 | `NEEDS_MORE_EVIDENCE` | B15는 기존 시스템·외부 인터페이스 제약 일부만 뒷받침한다. |
| C03 | `DRAFT_REVISION_REQUIRES_REVIEW` | B05 관련 문헌이 수정 정의 전체와 공식 평가 범위를 확립하지 않는다. |
| C08 | `DRAFT_REVISION_REQUIRES_REVIEW` | DBMS 저장 프로시저로 좁혔지만 원문의 실행 주체·전체 범위는 미판정이다. |
| C09-A | `NO_OFFICIAL_MAPPING_PROPOSED` | 기술 정의 초안만 구체화했다. Q-net 성능 측정 항목의 포함 범위로 추론하지 않는다. |
| M09 | `UNRESOLVED` | C09-B로 비교 대상을 좁혀도 공식 평가의 전체 측정 방법·깊이 확인은 남아 있다. |
| C10 | `DRAFT_REVISION_REQUIRES_REVIEW` | 수학적 관계 핵심 정의와 Q-net 상세 평가 범위를 재비교해야 한다. |
| C11 | `SCOPE_REVISION_AND_EVIDENCE_REQUIRED` | BR02 전체 분리와 논리 설계·정규화·품질 검증은 보류한다. |
| R04 | `DEFERRED` | C11 범위 수정이 선행돼야 한다. |
| B10 | `SEARCH_SNIPPET_ONLY_BODY_UNVERIFIED` | B18은 GNU B10·POSIX 본문 미확보를 해소하지 않는다. |
| BR03-B | `NOT_MATERIALIZED` | 애플리케이션 데이터 접근 루틴의 독립 기술 근거가 부족하다. 원래 범위안은 기준 JSON에 보존한다. |

BR01 두 옵션은 `split-draft-2`에서 정의한 내용 그대로 사용한다. 일반 처리량·QPS/TPS·부하 시험·반복 측정의 통계 방법론을 포함하지 않는다. BR02와 BR03-B의 원래 범위안은 기준 개념 JSON에 남아 있다.

## 기술 참고자료 18개

기존 B01~B17의 메타데이터는 그대로 보존했다. B18은 별도 C12 보강의 메타데이터·권리·실패 이력을 원형과 함께 승계했다. 아래 확인 상태는 기존 읽기 기록을 뜻하며 이번 단계의 재확인을 뜻하지 않는다.

| ID | 참고자료 | 기존 확인 상태 | 범위 한계 |
| --- | --- | --- | --- |
| B01 | [NIST DADS: data structure](https://xlinux.nist.gov/dads/HTML/dataStructure.html) | `BODY_READ` | 정보를 조직하는 기술 개념의 참고다. Q-net의 평가 범위나 출제비중을 정하지 않는다. |
| B02 | [NIST DADS: stack](https://xlinux.nist.gov/dads/HTML/stack.html) | `BODY_READ` | LIFO 동작의 참고다. 구현 언어와 용량을 한정하지 않는다. |
| B03 | [NIST DADS: queue](https://xlinux.nist.gov/dads/HTML/queue.html) | `BODY_READ` | FIFO 동작의 참고다. 우선순위 큐까지 같은 제거 규칙으로 취급하지 않는다. |
| B04 | [NIST DADS: list](https://xlinux.nist.gov/dads/HTML/list.html) | `BODY_READ` | 순서 있는 열이며 연결 리스트만을 뜻하지 않는다. |
| B05 | [NASA SWE Handbook: 8.54 Software Requirements Analysis](https://swehb.nasa.gov/pages/viewpage.action?pageId=207291050) | `BODY_READ` | NASA의 요구사항 분석 지침이다. Q-net 용어와의 동등성이나 C03 정의 전체를 확립하지 않는다. |
| B06 | [PostgreSQL 18: CREATE PROCEDURE](https://www.postgresql.org/docs/18/sql-createprocedure.html) | `BODY_READ` | 제품별 구현 사례다. 모든 DBMS의 사양이나 Q-net 프로시저의 범위를 확정하지 않는다. |
| B07 | [PostgreSQL 18: Using EXPLAIN](https://www.postgresql.org/docs/18/using-explain.html) | `BODY_READ` | 실행계획과 추정 비용의 사례다. 추정 비용을 실측 시간으로 취급하지 않는다. |
| B08 | [PostgreSQL 18: Concepts](https://www.postgresql.org/docs/18/tutorial-concepts.html) | `BODY_READ` | 관계·테이블·행·열의 입문 설명이다. 관계 모델의 형식 정의나 SQL 전체 사양을 확립하지 않는다. |
| B09 | [Microsoft ADO.NET: Entity Data Model](https://learn.microsoft.com/en-us/dotnet/framework/data/adonet/entity-data-model) | `BODY_READ` | EDM의 개체와 관계 표현을 참고한다. 제품별 모델을 일반 데이터 모델링 전체와 동일시하지 않는다. |
| B10 | [GNU Bash manual: Shell Scripts](https://www.gnu.org/s/bash/manual/html_node/Shell-Scripts.html) | `SEARCH_SNIPPET_ONLY_BODY_UNVERIFIED` | 검색 결과의 파일·셸 명령 설명만 확인했다. 본문은 timeout으로 확보하지 못했고 절 본문·판·실행 방법은 미검증이다. |
| B11 | [ITU-T X.200 (07/1994)](https://www.itu.int/rec/T-REC-X.200-199407-I/en) | `BODY_READ` | OSI 개념 체계의 참고다. 구현·적합성 증명이나 구판 Q-net 표기의 OSI 동등성 증거가 아니다. |
| B12 | [NIST SP 800-218, SSDF v1.1 (2022-02)](https://csrc.nist.gov/pubs/sp/800/218/final) | `BODY_READ` | 보안 요구와 위험을 반영하는 설계 실무다. Q-net 평가 대상 전체와 같다는 근거가 아니다. |
| B13 | [OWASP Input Validation Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html) | `BODY_READ` | 입력의 구문·의미 제약을 참고한다. 출력 인코딩·인가·SQL 매개변수화와 구분한다. 변동 웹 문서의 판 고정·전체 보존은 미완료다. |
| B14 | [PostgreSQL 18: CREATE FUNCTION](https://www.postgresql.org/docs/18/sql-createfunction.html) | `BODY_READ` | 반환 형식의 제품별 사례다. 스칼라를 집합·테이블 반환까지 확대하지 않는다. Q-net의 PostgreSQL 지정을 의미하지 않는다. |
| B15 | [NASA Systems Engineering Handbook: 4.1 Stakeholder Expectations Definition](https://www.nasa.gov/reference/4-1-stakeholder-expectations-definition/) | `BODY_EXCERPT_READ` | 기존 시스템과 외부 인터페이스를 제약으로 고려하는 부분만 뒷받침한다. 현행 시스템 분석 전체나 Q-net의 플랫폼·DBMS·비즈니스 융합 분석 전체의 정의가 아니다. |
| B16 | [E. F. Codd (1970), A Relational Model of Data for Large Shared Data Banks](https://www.seas.upenn.edu/~zives/03f/cis550/codd.pdf) | `BODY_EXCERPT_READ` | 원 연구논문을 대학 호스팅 사본으로 읽었다. 관계의 튜플 집합 의미·행 순서·표현과 모델의 구분을 대조했다. 현대 SQL의 중복·NULL 의미나 무결성 제약 전체까지 검증하지 않았다. |
| B17 | [Peter Pin-Shan Chen (1976), The Entity-Relationship Model—Toward a Unified View of Data (first 5 pages)](https://bit.csc.lsu.edu/~chen/pdf/erd-5-pages.pdf) | `PARTIAL_DOCUMENT_BODY_EXCERPT_READ` | 저자 공개 목록이 제공한 앞 5쪽(인쇄 pp.9–13)만 접근했다. 전체 논문은 pp.9–36이다. 개체·관계·속성과 표현 수준의 구분에 한해 참고하며 전체 설계 방법·정규화·품질 검증은 미검증이다. |
| B18 | [Ubuntu Noble bash(1): GNU Bourne-Again SHell](https://manpages.ubuntu.com/manpages/noble/man1/bash.1.html) | `BODY_EXCERPT_READ` | Bash 구현의 배포 문헌이다. 모든 셸·POSIX 전체 사양의 본문 확인이 아니다. 페이지의 패키지 버전은 관찰한 배포판 버전이다. Q-net이 지정한 버전이나 최신판으로 채택한 것은 아니다. GNU 웹 매뉴얼 B10 본문 미확보 기록을 대체하거나 검증 완료로 변경하지 않는다. 웹 본문을 읽었고 독립 파일 바이트의 해시·발행기관 서명·페이지 불변성은 확인하지 않았다. |

B18은 Ubuntu 24.04 LTS(noble)의 bash 5.2.21-2ubuntu4 배포 manpage에서 DESCRIPTION·ARGUMENTS·COMMAND EXECUTION을 읽은 기록이다. 웹 본문 확보로 독립 파일 해시는 없다. B10 GNU 매뉴얼 본문과 POSIX 본문은 미검증으로 유지한다. 저작권 고지 관찰은 이용 허락 검토가 아니다.

## 권리와 공개

출처별 권리 입력표 20개(공식 출처 2개 + B01~B18)와 위임 판단을 JSON에 그대로 보존한다. 허용 행위·허락 근거·권리자 확인·검토 증빙의 빈칸을 권한으로 해석하지 않는다. 모든 항목은 `UNKNOWN / HOLD`다. 이 개정 편집 내용 자체의 권리/공개 검토도 독립 항목으로 `UNKNOWN / HOLD`다.

공식 원문 확인이나 AI 위임 판단으로 `EXPERT_APPROVED`, `PUBLISHABLE`, 재이용 허락을 부여하지 않는다. 학습 콘텐츠 공개·프로덕션·DB·배포·런타임 변경과 병합은 수행하지 않는다.

## 공식 뷰어 본문 재확인과 현재 판단

확인일: 2026-10-20 (Asia/Seoul). 기준 커밋: `20e5bddd787b70f14d7673076400ab1c32ba5d1a`. 기록: `official-viewer-recomparison-20261020-01`. 지정 검토자 이기영 / 실제 작성자 Codex AI / `AI_DELEGATED_BY_NAMED_REVIEWER`.

**두 판의 공식 뷰어에서 10개 연결의 대상 본문 9쪽을 직접 읽었다.** 이전 회차에서 본문을 가져오지 못한 사실은 이력으로 보존한다. 이번에 해소한 것은 지정 위치의 원문 재확인이다. 두 문서 전체 47쪽의 재검사, 새 PDF 파일 확보·재해시, 의미 해결·전문가·권리 승인을 뜻하지 않는다.

| 출처 | 뷰어에서 재확인한 신원·기간 | 직접 읽은 뷰어 쪽 |
| --- | --- | --- |
| [qnet-info-process-engineer-2026](https://www.q-net.or.kr/pageLink.do?link=cst/cstReport&jmCd=1320&mcrtrNo=991) / mcrtrNo=991 | 정보처리기사; 2026-01-01~2026-12-31 양 끝 포함; 총 24쪽 | 1, 3, 5, 12, 20 |
| [qnet-info-process-engineer-2027-2029](https://www.q-net.or.kr/pageLink.do?link=cst/cstReport&jmCd=1320&mcrtrNo=1453) / mcrtrNo=1453 | 정보처리기사; 2027-01-01~2029-12-31 양 끝 포함; 총 23쪽 | 1, 5, 11, 19 |

현재 뷰어 쪽 위치와 기준 PDF locator의 대상 계층을 대조했다. 두 문서 모두 저장 메뉴의 PDF 다운로드는 실패했으므로 새 파일 크기·해시·원본 바이트 동일성은 확인하지 못했다. 기존 해시는 과거 확보 파일의 식별정보로만 보존하며 이번 뷰어 관찰을 그 해시에 새로 결속하지 않는다.

### 실제 문구를 확인한 결과

| 연결 | 대상 | 직접 확인한 범위 | 편집 판단 |
| --- | --- | --- | --- |
| M03 | C03 | 공식 뷰어에서 분석모델 확인 아래 모델링 기법·분석자동화 도구·요구사항 관리 도구 세 항목을 직접 확인했다. | UNRESOLVED |
| M08 | C08 | 공식 뷰어에서 데이터 조작 프로시저 작성 아래 프로시저 항목을 확인했다. 이 세세항목은 프로시저라는 제목으로 제시된다. | UNRESOLVED |
| M09 | C09-B | 공식 뷰어의 해당 세세항목에서 쿼리 성능 측정이라는 제목을 직접 확인했다. 측정량·도구·조건은 그 제목에 없다. | UNRESOLVED |
| M10 | C10 | 공식 뷰어에서 관계 데이터 모델 세세항목을 직접 확인했다. 두 판의 해당 페이지에는 정의역·튜플이라는 용어가 명시되지 않는다. | UNRESOLVED |
| M18 | C03 | 공식 뷰어에서 분석모델 확인 아래 모델링 기법·분석자동화 도구·요구사항 관리 도구 세 항목을 직접 확인했다. | UNRESOLVED |
| M20 | C10 | 공식 뷰어에서 관계 데이터 모델 세세항목을 직접 확인했다. 두 판의 해당 페이지에는 정의역·튜플이라는 용어가 명시되지 않는다. | UNRESOLVED |
| M29 | C03 | 세 수행기준은 요구 도출 기법을 이용한 모델 확인, 개발 영향과 기술 타당성 조사, 개발에 필요한 추가 의견 제시를 요구한다. | OVERLAPPING_SCOPE |
| M30 | C08 | 첫 수행기준은 반복 사용 기능을 위해 여러 SQL 명령을 담은 프로시저를 만들고 호출문을 작성하는 능력을 요구한다. | OVERLAPPING_SCOPE |
| M35 | C03 | 세 수행기준은 요구 도출 기법을 이용한 모델 확인, 개발 영향과 기술 타당성 조사, 개발에 필요한 추가 의견 제시를 요구한다. | OVERLAPPING_SCOPE |
| M36 | C08 | 첫 수행기준은 반복 사용 기능을 위해 여러 SQL 명령을 담은 프로시저를 만들고 호출문을 작성하는 능력을 요구한다. | OVERLAPPING_SCOPE |

- C03 실기에서는 모델 확인·개발 영향·기술 타당성 조사·추가 의견 제시가 확인됐다. 초안의 일관성 검토와 의견 기록은 읽은 세 수행기준에 명시되지 않는다. 제시를 기록 의무로 바꾸지 않는다.
- C08 실기에서는 여러 SQL 명령을 담은 프로시저 작성·호출이 확인됐다. 첫 수행기준에 DBMS라는 실행 주체나 저장 위치가 명시되지는 않는다. 제품별 예시로 공식 원문의 빈칸을 채우지 않는다.
- C03 필기의 기법·도구, C08 필기의 일반 프로시저, C09-B의 측정 지표·방법과 C10의 형식적 관계 정의는 여전히 의미 범위를 확정할 근거가 부족하다.
- M10/M20의 관계대수·관계해석 문맥은 별도 형제 항목이다. 이를 관계 데이터 모델 세세항목에 합쳐 공식 평가 깊이를 승인하지 않는다. M08/M09도 인접 디버깅·테스트·인스펙션 항목을 흡수하지 않는다.

단어 부재는 **위에서 읽은 해당 위치·수행기준**에 한정한 관찰이다. 문서 전체에서 그 개념이 배제됐다거나 발행기관의 의도가 그렇다고 해석하지 않는다.

### 판 사이의 제한된 문구 대조

분석모델 확인하기의 수행기준 1~3(구판 12쪽 / 신판 11쪽)과 절차형 SQL의 첫 프로시저 수행기준(구판 20쪽 / 신판 19쪽)은 뷰어의 해당 본문 블록에서 공백·줄바꿈을 제외하면 일치했다. DOM 텍스트 블록의 비교이며 표 배치·전체 실기·개념 의미 동등성 판정이 아니다. 같은 신판 SQL 페이지의 기존 `작성ㄴ할` 표기도 다시 보였으며 교정 의도는 미검증으로 남긴다.

### 현재 상태와 남은 확인

직전 제한 대조의 **부분 겹침 권고 4개(M29/M30/M35/M36), 미해결 6개(M03/M08/M09/M10/M18/M20)**를 유지한다. 새로 확인한 문구는 권고 이유를 보강하며 공식 매핑·동일 범위를 승인하지 않는다.

JSON에서 이 10개 현재 항목의 `revisedScopeComparisonCompleted=true`는 공식 뷰어 본문과 개정 정의를 AI가 대조했다는 뜻이다. `CURRENT_SOURCE_COMPARED_PARTIAL_SCOPE_RECOMMENDED` 4개와 `CURRENT_SOURCE_COMPARED_PENDING_SEMANTIC_RESOLUTION` 6개로 편집 처리를 구분한다. 이전 `false` 상태는 해당 회차 이력에 그대로 남긴다.

- 실제 연결 38개는 모두 `PROPOSED / UNRESOLVED`다. canonical ID·개인 전문가 확인·정식 승인·상태 승격은 0건이다.
- 개념 17개·관계 5개·참고자료 18개·출처별 권리 20개·기존 원문 locator/기간/해시·이전 판단을 보존했다.
- 의미 범위와 평가 깊이, 최종 canonical 대상, 전문가 심사 및 별도 권리 검토는 남는다. 모든 권리 `UNKNOWN` / 공개 `HOLD`다.
- 이번 구조·이력 검사 **24개**를 통과했다. 앞선 검사 기록과 합산하지 않는다. 새 원문 PDF·전체 본문·스크린샷은 Git에 추가하지 않는다.

## 이전 회차: 개정 정의 관련 연결 10개의 제한 대조

아래는 기준 커밋 `20e5bddd787b70f14d7673076400ab1c32ba5d1a`에 남긴 이전 단계 기록이다. 당시 본문 접근 실패와 `false` 상태를 설명한다. 현재 원문 재확인·현재 항목 상태는 바로 위 공식 뷰어 확인 절을 따른다.

대조일: 2026-10-20 (Asia/Seoul). 기준 개정 JSON blob: `931d44d2679d738a52ab5201fcbef599a0246068`. 지정 검토자 이기영, 실제 판단 작성자 Codex AI, 방법 `AI_DELEGATED_BY_NAMED_REVIEWER`. 기록 ID: `scope-recomparison-20261020-01`.

**기존 원문 위치·관찰 기록을 이용한 제한 편집 대조다.** 보존된 증거 ZIP의 메타데이터는 찾았지만 PDF 바이트를 열지 못했고, 공식 보고서 두 경로도 이번 조회에서 본문을 확보하지 못했다. 출처 원문을 새로 읽거나 재해시했다고 기록하지 않는다. 이 접근 실패로 앞선 원문 확인 기록을 삭제하거나 두 문서의 기존 검증 상태를 변경하지 않는다.

정의·범위가 바뀐 후보에 연결된 10개를 현재 개정 정의와 비교했다. **실기 4개는 부분 겹침 권고, 필기 6개는 미해결**이다. M10/M20은 이전 편집 권고의 부분 겹침을 새 형식적 정의에 승계하지 않고 미해결로 판단했다. 기존 위임 판단은 과거 기록으로 보존한다. 나머지 28개는 이번 재대조의 대상이 아니다.

| 연결 | 개정 대상 | 판·모드·물리 쪽 | 이전 판 권고 | 이번 제한 편집 권고 | 남은 확인 |
| --- | --- | --- | --- | --- | --- |
| M03 | C03 / draft-2 | 2026 / WRITTEN / 1 | UNRESOLVED | UNRESOLVED | 필기의 기법·도구 지식과 모델 검토 활동 사이의 공식 평가 범위를 확인하지 못했다. |
| M08 | C08 / draft-2 | 2026 / WRITTEN / 3 | UNRESOLVED | UNRESOLVED | 원문 프로시저가 저장 프로시저만을 뜻하는지 미판정이다. |
| M09 | C09-B / draft-2 | 2026 / WRITTEN / 3 | UNRESOLVED | UNRESOLVED | 공식 측정 대상·방법·평가 깊이와 이 좁은 개념의 포함 관계가 미확인이다. |
| M10 | C10 / draft-2 | 2026 / WRITTEN / 5 | OVERLAPPING_SCOPE | UNRESOLVED | 형식적 관계 정의와 공식 평가 범위 사이의 구체 대응이 필요하다. |
| M18 | C03 / draft-2 | 2027-2029 / WRITTEN / 1 | UNRESOLVED | UNRESOLVED | 필기의 기법·도구 지식과 모델 검토 활동 사이의 공식 평가 범위를 확인하지 못했다. |
| M20 | C10 / draft-2 | 2027-2029 / WRITTEN / 5 | OVERLAPPING_SCOPE | UNRESOLVED | 형식적 관계 정의와 공식 평가 범위 사이의 구체 대응이 필요하다. |
| M29 | C03 / draft-2 | 2026 / PRACTICAL / 12 | OVERLAPPING_SCOPE | OVERLAPPING_SCOPE | 전체 수행기준과 정의 각 절의 대응·평가 깊이 및 최종 canonical 대상이 미확정이다. |
| M30 | C08 / draft-2 | 2026 / PRACTICAL / 20 | OVERLAPPING_SCOPE | OVERLAPPING_SCOPE | DBMS 한정의 전체 적용 가능성과 원문 수행기준별 평가 범위를 재확인해야 한다. |
| M35 | C03 / draft-2 | 2027-2029 / PRACTICAL / 11 | OVERLAPPING_SCOPE | OVERLAPPING_SCOPE | 전체 수행기준과 정의 각 절의 대응·평가 깊이 및 최종 canonical 대상이 미확정이다. |
| M36 | C08 / draft-2 | 2027-2029 / PRACTICAL / 19 | OVERLAPPING_SCOPE | OVERLAPPING_SCOPE | DBMS 한정의 전체 적용 가능성과 원문 수행기준별 평가 범위를 재확인해야 한다. |

이 표의 권고는 실제 `matchKind`가 아니다. 실제 연결 38개는 모두 `PROPOSED / UNRESOLVED`다. 원문을 다시 읽어야 하는 조건과 `revisedScopeComparisonCompleted=false`는 유지한다. JSON의 `trackedEvidenceComparisonCompleted=true`는 저장소의 관찰 기록과 수정 정의 사이의 제한 대조 완료만 뜻한다. `sourceBodyRecomparisonCompleted=false`와 혼동하지 않는다.

### 영역별 판단 이유

- C03 필기 M03/M18: 기준 관찰의 기법·분석자동화·요구사항 관리 도구 범위가 좁힌 모델 검토 활동과 어떻게 겹치는지 불분명하다. 수정 문장만으로 도구·기법의 전체 범위 차이를 해소하지 못하므로 보류한다.
- C03 실기 M29/M35: 기준 관찰에 기록된 적절성·영향·보완 의견 활동은 수정 정의와 부분 대응한다. 수행기준 전체와 일관성 등 정의 각 절의 대응은 원문 재확인 후 판단해야 한다.
- C08 필기 M08: 프로시저라는 제목에서 DBMS 저장 위치와 실행 주체를 확인하지 못한다. 저장 프로시저로 초안을 좁혔다는 이유로 원문 의미를 확정하지 않는다.
- C08 실기 M30/M36: 기준 관찰의 SQL 프로시저 작성·호출은 초안과 부분 대응한다. 특정 DBMS·제품 문법이나 실기 P.2의 데이터 접근 루틴 전체로 범위를 확장하지 않는다.
- C09-B의 M09: 시간·계획 노드별 실제 행 수로 초안 범위를 좁혔지만 공식 제목에는 측정량·도구·실행 조건이 명시되지 않는다. C09-A 실행계획 분석이나 신판 튜닝으로 연결을 추가하지 않는다.
- C10의 M10/M20: 관계 데이터 모델이라는 제목만으로 정의역·튜플 집합이라는 형식적 범위가 공식 평가에 포함되는지 판정할 수 없다. B16 기술 정의와 공식 출제범위를 구분해 이번 권고를 미해결로 둔다.

### 기술 참고문헌 재확인

이번 단계에서 새로 확인한 것은 아래 기술 문헌의 관련 본문이다. 기존 B05/B06/B07/B16의 메타데이터를 수정하지 않고 별도 재확인 기록으로 추가했다. 공식 원문 재확인이나 신규 권리 허락으로 해석하지 않는다.

| 참고 | 실제 읽은 위치 | 범위 한계 |
| --- | --- | --- |
| [B05](https://swehb.nasa.gov/pages/viewpage.action?pageId=207291050) | 2.2 Peer Reviews or Formal Inspections; 2.6 Models and Diagrams | 요구사항의 정확성·일관성을 검토하는 방법과 모델·다이어그램의 분석 활용을 설명한다. Q-net 분석모델 확인의 공식 범위나 C03의 전체 적절성 기준을 확립하지 않는다. |
| [B06](https://www.postgresql.org/docs/18/sql-createprocedure.html) | Description; Parameters: sql_body; Notes: CALL | 스키마에 이름 있는 프로시저를 정의하고 본문과 매개변수를 지정하며 CALL로 실행하는 구현 사례다. 일반 프로시저 용어의 실행 주체나 Q-net의 제품 선택은 정하지 않는다. |
| [B07](https://www.postgresql.org/docs/18/using-explain.html) | 14.1.1 EXPLAIN Basics; 14.1.2 EXPLAIN ANALYZE | 계획 추정 비용은 임의 단위이고 ANALYZE의 실제 시간·행 수와 구분된다. 반복 노드의 시간·행 수는 실행당 평균이므로 loops와 함께 해석한다. 제품별 사례이며 일반 벤치마크 방법 전체가 아니다. |
| [B16](https://www.seas.upenn.edu/~zives/03f/cis550/codd.pdf) | 1.3 A Relational View of Data; printed p.379 / physical PDF p.3 | 정의역에서 값을 취한 n-튜플 집합으로 관계를 설명하고 표 표현의 행 순서·중복을 구별한다. C10의 핵심 정의 참고이며 Q-net 항목의 수학적 평가 깊이를 확립하지 않는다. |

JSON의 각 기록에는 개정 정의 스냅샷, 기존 source locator·기간·해시, 관찰 출처, 겹침·원문 측 잔여 범위·개념 측 잔여 범위·미해결 사항, 권고 이유와 다음에 필요한 증거를 분리했다. source-only/concept-only 설명은 미해결 가능성을 포함하는 편집 분석이며 배타적 집합이나 출제범위 전체를 확정한 결과가 아니다.

원문 수행기준 재확인, 형식적 정의와 공식 평가 깊이의 대응, 최종 canonical 대상과 전문가 심사, 출처·파생 편집 내용의 권리 검토가 남는다. 이기영의 개인 직접 심사를 대신 기록하지 않는다. 권리 `UNKNOWN`, 공개 `HOLD`, 정식 승인·공식 매핑 생성·상태 승격 0건을 유지한다.

이번 제한 대조의 구조·보존 검사 18개를 통과했다. 이전 개정 구조 검사 27개의 기록도 보존하며 이번 검사와 합산하지 않는다.

## 검증

프로그램으로 구조와 기준 자료 보존 **27개 검사**를 수행했다. 후보·참고자료 ID의 유일성, 정의 근거 참조, 38개 연결 대상, 5개 관계 양 끝, 날짜·해시·원문 locator 보존, 분리 대상과 M09의 단일 변경, 계층 방향·순환 부재, 관련 관계의 중복 쌍 부재, 지정 검토자와 AI 작성자 구분, 권리 필드 보존, 미승인·HOLD를 포함한다.

이 검사는 의미·개인 전문가·재이용 승인이나 원문 신규 확인을 대신하지 않는다. 기준 핵심 JSON·위임 판단 입력표·C12 보강 파일을 수정하지 않는다. 앱 동작을 바꾸지 않아 앱 테스트는 수행하지 않는다.
