# 학습 콘텐츠 편집 초안

[기존 교재 v47의 7개 과정 연결 원고](bridges/handbook-v47/README.md): 과정별2개씩 총14개 원고·35문항을 원본 ID로 재사용한다. 기존166문항의 문구 차이12개를 보존하며, 공식 매핑·공개 승인은 HOLD다.

현재 편집 검증 진입점: [통합 필수 검사 안내](validation/COMBINED_EDITORIAL_GATES_20261025.md) · [후보 모듈 색인 정합성](validation/CANDIDATE_INDEX_INTEGRITY_20261025.md) · [편집 정의 ID 검사](validation/EDITORIAL_DEFINITION_IDS_20261025.md) · [출처 ID 별칭 일치](validation/SOURCE_ID_ALIASES_20261025.md) · [기술 출처 결속·미캡처 HOLD](validation/TECHNICAL_SOURCE_BINDINGS_20261025.md) · [출처 목록 필수 관계](validation/TECHNICAL_SOURCE_COVERAGE_20261025.md) · [C01 사례와 출처 검사 통합](validation/C01_TECHNICAL_COVERAGE_INTEGRATION_20261025.md) · [입력 안정성·읽기 해시 대조](validation/INPUT_STABILITY_20261025.md). 기존 hash lock으로 설치한 Python 환경에서 `python scripts/editorial_validation.py`를 실행하면 기존 네 내용 검사와 입력 안정성을 확인한다. 기존 원고와 개별 QA를 재사용하며 전문가·권리·공개 HOLD, rights UNKNOWN·publishable=false를 유지한다.

[C14/C15 기존 원고 검토 인계](SECURITY_MODULE_HANDOFF_20261025.md) · [목표 차이 대장](validation/review/OBJECTIVE_VARIANT_REVIEW_20261025.md) · [보안 분류/과거 실습 근거 대장](validation/review/security-annotations.md). 로컬 PASS와 원격 NOT_RUN은 구분한다.

[정보처리기사 17개 개념 후보 모듈 색인](CANDIDATE_MODULE_INDEX.md) · [동기화 차이·기계 판독 메타데이터](CANDIDATE_MODULE_INDEX.json). 후보마다 원고 경로가 있다는 뜻이며 최신 반영·교재 완성·공식 범위/공개 승인을 뜻하지 않는다.

이 디렉터리는 실제 교재 집필을 위한 편집 원고다. 앱용 SYNTHETIC fixture나 canonical 온톨로지를 대체하지 않는다. 현재 main에는 별도 집필 파일 규약이 없어, 기존 `CANONICAL_DATA_MODEL.md`의 learning_content/question/explanation/practical_exercise 구분과 `CONTENT_RIGHTS_GATE.md`의 개별 권리 메타데이터를 따르는 추가 구조를 제안한다.

- [C02 모듈 메타데이터](drafts/info-process-engineer/c02/module.json)
- [C02 학습 본문](drafts/info-process-engineer/c02/lesson.ko.md)
- [C02 11문항·2실습](drafts/info-process-engineer/c02/practice.ko.json)
- [C02 정답·해설·실습 평가](drafts/info-process-engineer/c02/answers.ko.md)
- [기존 원고 재사용 및 검토 인계](drafts/info-process-engineer/c02/AUTHORING_REVIEW.md)

- [C03 모듈 메타데이터](drafts/info-process-engineer/c03/module.json)
- [C03 학습 본문](drafts/info-process-engineer/c03/lesson.ko.md)
- [C03 11문항·2모듈 실습·공유 실습 참조](drafts/info-process-engineer/c03/practice.ko.json)
- [C03 정답·해설·실습 평가](drafts/info-process-engineer/c03/answers.ko.md)
- [C03 기존 원고 재사용 및 검토 인계](drafts/info-process-engineer/c03/AUTHORING_REVIEW.md)

읽기 순서는 C02 요구사항 검토 → C03 분석모델 검토를 권한다. 편집상의 학습 순서이며 승인된 온톨로지 선행 관계나 공식 출제범위의 동등성을 뜻하지 않는다. 두 모듈은 기존 원고를 이어서 구성했으며 신규 단원으로 중복 집계하지 않는다.

자료구조 묶음은 기존 통합 교재의 편집 ID와 보완 문항을 재사용했다. C04 다음에 C05·C06·C07을 골라 읽을 수 있으며 정식 선수 관계를 생성하지 않는다.

| 후보 | 본문 | 문제·실습 | 정답·해설 | 메타데이터·검토 |
| --- | --- | --- | --- | --- |
| C04 자료구조 | [읽기](drafts/info-process-engineer/c04/lesson.ko.md) | [4문항·실습](drafts/info-process-engineer/c04/practice.ko.json) | [답안](drafts/info-process-engineer/c04/answers.ko.md) | [정보](drafts/info-process-engineer/c04/module.json) · [검토](drafts/info-process-engineer/c04/AUTHORING_REVIEW.md) |
| C05 스택 | [읽기](drafts/info-process-engineer/c05/lesson.ko.md) | [7문항·2실습](drafts/info-process-engineer/c05/practice.ko.json) | [답안](drafts/info-process-engineer/c05/answers.ko.md) | [정보](drafts/info-process-engineer/c05/module.json) · [검토](drafts/info-process-engineer/c05/AUTHORING_REVIEW.md) |
| C06 큐 | [읽기](drafts/info-process-engineer/c06/lesson.ko.md) | [7문항·2실습](drafts/info-process-engineer/c06/practice.ko.json) | [답안](drafts/info-process-engineer/c06/answers.ko.md) | [정보](drafts/info-process-engineer/c06/module.json) · [검토](drafts/info-process-engineer/c06/AUTHORING_REVIEW.md) |
| C07 리스트 | [읽기](drafts/info-process-engineer/c07/lesson.ko.md) | [7문항·2실습](drafts/info-process-engineer/c07/practice.ko.json) | [답안](drafts/info-process-engineer/c07/answers.ko.md) | [정보](drafts/info-process-engineer/c07/module.json) · [검토](drafts/info-process-engineer/c07/AUTHORING_REVIEW.md) |

[자료구조 묶음의 재사용·검토 기록](DATA_STRUCTURES_AUTHORING_REVIEW.md)

DB 루틴 두 모듈은 PostgreSQL 18의 개별 예제를 통해 정의·호출·반환·데이터 상태를 구분한다. SQL은 독립 학습 자료이며 앱 migration이나 자동 실행에 연결하지 않았다.

| 후보 | 본문 | 문제·실습 | 정답·해설 | SQL·원본 고정 | 메타데이터·검토 |
| --- | --- | --- | --- | --- | --- |
| C08 저장 프로시저 | [읽기](drafts/info-process-engineer/c08/lesson.ko.md) | [10문항·2실습](drafts/info-process-engineer/c08/practice.ko.json) | [답안](drafts/info-process-engineer/c08/answers.ko.md) | [초기 SQL](drafts/info-process-engineer/c08/example.sql) · [초기 출처](drafts/info-process-engineer/c08/source.snapshot.json) · [현재 출처](drafts/info-process-engineer/c08/source.snapshot.v10.json) | [정보](drafts/info-process-engineer/c08/module.json) · [검토](drafts/info-process-engineer/c08/AUTHORING_REVIEW.md) |
| C16 스칼라 사용자 정의 DB 함수 | [읽기](drafts/info-process-engineer/c16/lesson.ko.md) | [10문항·2실습](drafts/info-process-engineer/c16/practice.ko.json) | [답안](drafts/info-process-engineer/c16/answers.ko.md) | [초기 SQL](drafts/info-process-engineer/c16/example.sql) · [초기 출처](drafts/info-process-engineer/c16/source.snapshot.json) · [현재 출처](drafts/info-process-engineer/c16/source.snapshot.v10.json) | [정보](drafts/info-process-engineer/c16/module.json) · [검토](drafts/info-process-engineer/c16/AUTHORING_REVIEW.md) |

[DB 루틴 묶음의 재사용·검토 기록](DB_ROUTINES_AUTHORING_REVIEW.md)

쿼리 두 모듈은 추정 계획 해석과 실제 실행 통계 관찰을 구분한다. C09-A에는 공식 연결 후보가 없으며, M09를 C09-A로 옮기지 않는다.

| 후보 | 본문 | 문제·실습 | 정답·해설 | 예제·출처 | 메타데이터·검토 |
| --- | --- | --- | --- | --- | --- |
| C09-A 실행계획 분석 | [읽기](drafts/info-process-engineer/c09-a/lesson.ko.md) | [11문항·2실습](drafts/info-process-engineer/c09-a/practice.ko.json) | [답안](drafts/info-process-engineer/c09-a/answers.ko.md) | [합성 계획](drafts/info-process-engineer/c09-a/synthetic-plan.txt) · [초기 출처](drafts/info-process-engineer/c09-a/source.snapshot.json) · [현재 출처](drafts/info-process-engineer/c09-a/source.snapshot.v11.json) | [정보](drafts/info-process-engineer/c09-a/module.json) · [검토](drafts/info-process-engineer/c09-a/AUTHORING_REVIEW.md) |
| C09-B 실행 성능 측정 | [읽기](drafts/info-process-engineer/c09-b/lesson.ko.md) | [10문항·2실습](drafts/info-process-engineer/c09-b/practice.ko.json) | [답안](drafts/info-process-engineer/c09-b/answers.ko.md) | [SQL](drafts/info-process-engineer/c09-b/example.sql) · [빈 관찰 대장](drafts/info-process-engineer/c09-b/observation-template.json) · [초기 출처](drafts/info-process-engineer/c09-b/source.snapshot.json) · [현재 출처](drafts/info-process-engineer/c09-b/source.snapshot.v11.json) | [정보](drafts/info-process-engineer/c09-b/module.json) · [검토](drafts/info-process-engineer/c09-b/AUTHORING_REVIEW.md) |

[쿼리 묶음의 재사용·검토 기록](QUERY_ANALYSIS_AUTHORING_REVIEW.md)

관계 모델과 데이터 모델링 묶음은 수학적 관계의 정의와 업무를 모델로 표현하는 활동을 구분한다. 기존 원고와 C11 정규화 보강 사례를 재사용했고, 로컬 교육용 실행 결과는 제품·공식 매핑 검증과 분리했다.

| 후보 | 본문 | 문제·실습 | 정답·해설 | 예제·관찰 | 메타데이터·출처 |
| --- | --- | --- | --- | --- | --- |
| C10 관계형 데이터 모델 | [읽기](drafts/info-process-engineer/c10/lesson.ko.md) | [15문항·3실습](drafts/info-process-engineer/c10/practice.ko.json) | [답안](drafts/info-process-engineer/c10/answers.ko.md) | [Python 집합](drafts/info-process-engineer/c10/relation_example.py) · [현재 관찰](drafts/info-process-engineer/c10/execution.receipt.json) | [정보](drafts/info-process-engineer/c10/module.json) · [초기 출처](drafts/info-process-engineer/c10/source.snapshot.json) · [현재 출처](drafts/info-process-engineer/c10/source.snapshot.v12.json) · [검토](drafts/info-process-engineer/c10/AUTHORING_REVIEW.md) |
| C11 데이터 모델링 | [읽기](drafts/info-process-engineer/c11/lesson.ko.md) | [11문항·2실습](drafts/info-process-engineer/c11/practice.ko.json) | [답안](drafts/info-process-engineer/c11/answers.ko.md) | [SQLite 조각](drafts/info-process-engineer/c11/schema.fragment.sql) · [표본](drafts/info-process-engineer/c11/sample-data.json) · [실행기](drafts/info-process-engineer/c11/verify_worked_examples.py) · [현재 관찰](drafts/info-process-engineer/c11/execution.receipt.json) | [정보](drafts/info-process-engineer/c11/module.json) · [초기 출처](drafts/info-process-engineer/c11/source.snapshot.json) · [현재 출처](drafts/info-process-engineer/c11/source.snapshot.v12.json) · [검토](drafts/info-process-engineer/c11/AUTHORING_REVIEW.md) |

[관계 모델·모델링 묶음의 재사용·검토 기록](RELATIONAL_MODELING_AUTHORING_REVIEW.md)

셸과 OSI 모듈은 독립 학습 주제다. 셸의 파일·해석기·인자 관찰과 OSI의 개념적 계층·서비스·프로토콜 분류를 구분한다.

| 후보 | 본문 | 문제·실습 | 정답·해설 | 예제·검토 범위 | 메타데이터·출처 |
| --- | --- | --- | --- | --- | --- |
| C12 셸 스크립트 | [읽기](drafts/info-process-engineer/c12/lesson.ko.md) | [10문항·2실습](drafts/info-process-engineer/c12/practice.ko.json) | [답안](drafts/info-process-engineer/c12/answers.ko.md) | [스크립트](drafts/info-process-engineer/c12/lesson.sh) · [7사례](drafts/info-process-engineer/c12/shell-cases.json) · [실행기](drafts/info-process-engineer/c12/verify_shell_example.py) · [현재 관찰](drafts/info-process-engineer/c12/execution.receipt.json) | [정보](drafts/info-process-engineer/c12/module.json) · [초기 출처](drafts/info-process-engineer/c12/source.snapshot.json) · [현재 출처](drafts/info-process-engineer/c12/source.snapshot.v13.json) · [검토](drafts/info-process-engineer/c12/AUTHORING_REVIEW.md) |
| C13 OSI 기본참조모델 | [읽기](drafts/info-process-engineer/c13/lesson.ko.md) | [10문항·2실습](drafts/info-process-engineer/c13/practice.ko.json) | [답안](drafts/info-process-engineer/c13/answers.ko.md) | [독자 도식](drafts/info-process-engineer/c13/diagram.svg) · [미수행 범위](drafts/info-process-engineer/c13/verification.scope.json) | [정보](drafts/info-process-engineer/c13/module.json) · [초기 출처](drafts/info-process-engineer/c13/source.snapshot.json) · [현재 출처](drafts/info-process-engineer/c13/source.snapshot.v13.json) · [검토](drafts/info-process-engineer/c13/AUTHORING_REVIEW.md) |

[셸·OSI 묶음의 재사용·검토 기록](SHELL_OSI_AUTHORING_REVIEW.md)

보안 설계·입력 검증 묶음은 설계 근거, 입력 계약, 대상별 인가와 본문 접근의 경계를 구분한다. 같은 문서 읽기 실행은 C15에 한 번 저장하고 C14가 참조한다.

| 후보 | 본문 | 문제·실습 | 정답·해설 | 예제·검토 범위 | 메타데이터·출처 |
| --- | --- | --- | --- | --- | --- |
| C14 소프트웨어 보안 설계 | [읽기](drafts/info-process-engineer/c14/lesson.ko.md) | [11문항·2실습](drafts/info-process-engineer/c14/practice.ko.json) | [답안](drafts/info-process-engineer/c14/answers.ko.md) | [공유 예제](drafts/info-process-engineer/c15/secure_read_example.py) · [미수행 범위](drafts/info-process-engineer/c14/verification.scope.json) | [정보](drafts/info-process-engineer/c14/module.json) · [초기 출처](drafts/info-process-engineer/c14/source.snapshot.json) · [현재 출처](drafts/info-process-engineer/c14/source.snapshot.v13.json) · [검토](drafts/info-process-engineer/c14/AUTHORING_REVIEW.md) |
| C15 입력값 검증 | [읽기](drafts/info-process-engineer/c15/lesson.ko.md) | [11문항·2실습](drafts/info-process-engineer/c15/practice.ko.json) | [답안](drafts/info-process-engineer/c15/answers.ko.md) | [예약 검증](drafts/info-process-engineer/c15/booking_example.py) · [16사례](drafts/info-process-engineer/c15/booking-cases.json) · [문서 읽기](drafts/info-process-engineer/c15/secure_read_example.py) · [재구성 fixture](drafts/info-process-engineer/c15/flow-scenarios.json) · [실행기](drafts/info-process-engineer/c15/verify_security_examples.py) · [현재 관찰](drafts/info-process-engineer/c15/execution.receipt.json) | [정보](drafts/info-process-engineer/c15/module.json) · [초기 출처](drafts/info-process-engineer/c15/source.snapshot.json) · [현재 출처](drafts/info-process-engineer/c15/source.snapshot.v13.json) · [검토](drafts/info-process-engineer/c15/AUTHORING_REVIEW.md) |

[보안 설계·입력 검증 묶음의 재사용·검토 기록](SECURITY_DESIGN_VALIDATION_AUTHORING_REVIEW.md)

C01은 현행의 관찰 근거·가설·목표 요구를 나누어 기록하는 입문 원고다. 가상 통계 계산과 실제 시스템 계측을 구분한다.

- [C01 학습 본문](drafts/info-process-engineer/c01/lesson.ko.md)
- [C01 10문항·2실습](drafts/info-process-engineer/c01/practice.ko.json)
- [C01 정답·해설](drafts/info-process-engineer/c01/answers.ko.md)
- [C01 모듈 정보](drafts/info-process-engineer/c01/module.json) · [원본 고정](drafts/info-process-engineer/c01/source.snapshot.json) · [검토 인계](drafts/info-process-engineer/c01/AUTHORING_REVIEW.md)
- [가상 수치](drafts/info-process-engineer/c01/synthetic-data.json) · [산술 실행기](drafts/info-process-engineer/c01/verify_synthetic_statistics.py) · [현재 계산 결과](drafts/info-process-engineer/c01/execution.receipt.json)

[C01 집필·17후보 연결 점검 기록](AS_IS_ANALYSIS_AUTHORING_REVIEW.md)

본문과 문항은 독자 집필한 교육 자료이며, 가상 사례만 SYNTHETIC이다. 공식 문항·기출문제·공식 교재가 아니다. `ORIGINAL_EDITORIAL_DRAFT`는 집필 성격만 표현하며 기존 DTO의 dataset lane이나 승인 enum에 새 값을 추가하지 않는다.

모든 파일은 편집 검토 전용이다. 앱/API/검색/학습 evidence/RDF/운영 DB가 이 디렉터리를 읽도록 연결하지 않았다. `publishable=false`, 권리 UNKNOWN, 전문가·canonical·공식 매핑 승인 및 공개 HOLD를 유지한다. 작성자의 독창성 진술도 재이용 허가 증거를 대신하지 않는다.

후속 트랙은 독립 programmeId·버전·원천 위치·매핑 검토를 갖춰 추가한다. 동일 제목이나 이 모듈의 존재만으로 다른 6개 트랙과 연결하지 않는다.


## C02·C03 원고 추가 반영 — draft-3

[동기화·보존·검토 기록](REQUIREMENTS_MODEL_SYNC_AUTHORING_REVIEW.md). 두 모듈은 각각 10문항·6카드·2실습·4목표다. 기존 문항·답안·실습의 표현과 배점을 보존하고 추가분을 반영했다. 표현 차이는 전문가 검토 전이며 공유 사례의 검증 계획 6개는 미실행이다.

- [C02 원고 고정](drafts/info-process-engineer/c02/source.snapshot.json) · [표현 차이](drafts/info-process-engineer/c02/source.reconciliation.json)
- [C03 원고 고정](drafts/info-process-engineer/c03/source.snapshot.json) · [표현 차이](drafts/info-process-engineer/c03/source.reconciliation.json)
- [신청 업무 공유 사례와 미실행 계획](drafts/info-process-engineer/review-case-enrollment-v1.json)

## C04–C07 자료구조 원고 추가 반영 — draft-3

[보존·추가·실행 검토 기록](DATA_STRUCTURES_SOURCE_SYNC_REVIEW.md). C04는 4문항·2카드·1실습, C05–C07은 각각 7문항·4카드·2실습이다. 기존 문제·실습·루브릭을 보존하고 스택 취소 기록·접수 큐·위치 리스트 사례를 추가했다.

[공유 코드](drafts/info-process-engineer/c04/structure_examples.py) · [추적 37단계](drafts/info-process-engineer/c04/trace-cases.json) · [실행기](drafts/info-process-engineer/c04/verify_structure_examples.py) · [현재 실행 결과](drafts/info-process-engineer/c04/execution.receipt.json). 41개 비교 PASS는 새 단일 스레드 가상 예제의 결과이며 이전 EX1·제품 검증·공식 출제범위·공개 승인이 아니다.

## C08·C16 DB 루틴 원고 추가 반영 — draft-3

[보존·추가·미실행 범위 검토](DB_ROUTINES_SOURCE_SYNC_REVIEW.md). 각 모듈을 10문항·6카드·2실습·4목표로 보완했다. 기존 SQL과 초기 snapshot은 그대로 보존하고 새 출처·공유 비교 SQL을 별도로 구성했다.

[비교 SQL](drafts/info-process-engineer/c08/routine-comparison-lab.sql) · [미실행 관찰 계획](drafts/info-process-engineer/c08/observation-plan.json) · [검증 범위](drafts/info-process-engineer/c08/verification.scope.json). 모든 DB 호출·SQL 파서·오류·롤백·권한·성능 실행은 NOT_RUN이며 전문가·권리·정식 온톨로지·공개 HOLD다.

## C09-A·C09-B 원고 추가 반영 — draft-3

[보존·추가·산술 검증 범위](QUERY_SOURCE_SYNC_REVIEW.md). C09-A는 11문항·6카드·2실습, C09-B는 10문항·6카드·2실습이다. 기존 원고·계획·SQL·출처·관찰 대장을 보존하고 중첩 루프·포함 집계·합성 반복 자료를 추가했다.

[합성 수치](drafts/info-process-engineer/c09-b/synthetic-nodes.json) · [산술 실행기](drafts/info-process-engineer/c09-b/verify_synthetic_query.py) · [현재 산술 결과](drafts/info-process-engineer/c09-b/execution.receipt.json) · [빈 실측 대장](drafts/info-process-engineer/c09-b/comparison-observations.json) · [검증 범위](drafts/info-process-engineer/c09-b/verification.scope.json). 13개 PASS는 합성 산술이며 실제 DB·계획·성능 개선 검증이 아니다. 모든 전문가·권리·정식 온톨로지/매핑·운영 공개 HOLD.


## C10·C11 원고 추가 반영 — draft-2

[보존·추가·실행 범위 검토](RELATIONAL_SOURCE_SYNC_REVIEW.md). C10은 15문항·9카드·3실습·5목표, C11은 11문항·7카드·2실습·6목표다. 기존 집합·정규화 예제와 실행 결과를 보존하고 집합/SQL의 중복·NULL·결합 비교를 추가했다.

[비교 SQL](drafts/info-process-engineer/c10/relation-comparison.sql) · [새 실행 결과](drafts/info-process-engineer/c10/relation-sql.receipt.json). 집합 8개·SQLite SELECT 12개의 비교가 통과했다. PostgreSQL 실행 결과가 아니다.

[공유 자료 열람 사례](drafts/info-process-engineer/document-read-case/lesson.ko.md) · [실습 1개](drafts/info-process-engineer/document-read-case/practice.ko.json) · [정답·해설](drafts/info-process-engineer/document-read-case/answers.ko.md) · [메타데이터](drafts/info-process-engineer/document-read-case/metadata.json) · [현재 실행 결과](drafts/info-process-engineer/document-read-case/execution.receipt.json). 요청 18회·제약 거절 6건을 별도 메모리 DB에서 확인했다. 이 공유 실습은 17모듈 합계와 중복 집계하지 않는다. C02/C03/C14/C15의 추가 반영, 인증·HTTP·동시 철회·운영 DB 검증은 남아 있다. 모든 전문가·권리·정식 온톨로지/매핑·운영 공개 HOLD.


## C12·C13 원고 추가 반영 — draft-2

[보존·추가·실행 범위](SHELL_OSI_SOURCE_SYNC_REVIEW.md). 각 모듈은 10문항·6카드·2실습·4목표다. 기존 셸 예제·실행 결과와 OSI 도식·미실행 범위를 보존했다.

C12 [파일 읽기 코드](drafts/info-process-engineer/c12/read_one_file.sh) · [재구성 입력](drafts/info-process-engineer/c12/file-read-cases.json) · [실행기](drafts/info-process-engineer/c12/verify_file_read.py) · [새 관찰](drafts/info-process-engineer/c12/file-read.receipt.json). 읽기 20회·구문 2회·기본 파이프라인 관찰 2회가 통과했다. 실제 권한/디스크 장애·직접 실행·POSIX 적합성 검증은 아니다.

C13 [독립 가상 관측 5개](drafts/info-process-engineer/c13/network-observations.json) · [현재 미실행 범위](drafts/info-process-engineer/c13/network-verification.scope.json). DNS·TCP·TLS·HTTP·패킷 캡처·장비 검사는 NOT_RUN이며 원고의 과거 실행 라벨과 구분한다.

독립 PR69가 보고한 C02/C03 포인터 오류 12개는 해결로 표시하지 않았다. 전문가·권리·정식 온톨로지/매핑·공개 HOLD.


동시 진행된 [Draft PR70](https://github.com/namola78-svg/securitylearning/pull/70)은 PR69 위에서 포인터 12개를 정정한 별도 후보(HEAD 90a09d697b2f5b6e33c378be600d094c7fa3d708)다. PR68 기반의 이번 브랜치에는 그 정정·검증기·workflow를 합치지 않았다. PR70의 700자산 통과를 이번 803자산 입력의 통과로 전용하지 않는다.


## C14·C15 공유 열람 사례 추가 반영 — draft-2

[통합·보존·검증 범위](CONTENT_SYNC_INTEGRATION_REVIEW.md). 각 모듈은 11문항·7카드·2실습·4목표다. 기존 문항·실습·배점·코드·실행기·receipt를 보존하고 추가 본문·문항 1개·카드 1개씩을 연결했다.

[공유 실습](drafts/info-process-engineer/document-read-case/practice.ko.json) · [공유 해설](drafts/info-process-engineer/document-read-case/answers.ko.md) · [기존 실행 근거](drafts/info-process-engineer/document-read-case/execution.receipt.json). C10/C11/C14/C15에 추가 원고를 연결했고 C02/C03은 남아 있다. 공유 실습·기존 24개 비교는 한 번만 집계하며 이번 신규 실행 0회다. 실제 인증·HTTP·동시 철회·운영 DB 검증으로 확대하지 않는다.

[현재 편집 정합성](CONTENT_SYNC_INTEGRATION_INTEGRITY.json): 전체 FAIL, C02/C03 기존 포인터 오류 12개. 독립 PR70의 정정은 아직 이 브랜치에 포함하지 않았다. 전문가·권리·정식 온톨로지/매핑·공개 HOLD.


이번 C14/C15 원고는 동시 제출된 PR72의 파일을 그대로 재사용했다. [PR72 원래 검토 기록](SECURITY_SOURCE_SYNC_REVIEW.md)·[현재 통합 기록](CONTENT_SYNC_INTEGRATION_REVIEW.md)을 구분한다. PR71/72 원본 브랜치는 수정하지 않았으며 통합 후보는 별도 Draft다.


## C02·C03 공유 사례 추가 반영 — draft-4

[원고 보존·포인터 정정·실습 연결 검토](REQUIREMENTS_CAPSTONE_REVIEW.md). 각 11문항·7카드·2모듈 실습이며 목표는 C02 4개, C03 5개다. 기존 문항·배점·초기 snapshot·표현 차이 대장을 보존했다. PR75에 포함된 PR70의 Q1~Q6 포인터 정정을 승계했다.

[공유 CAP-EX1](drafts/info-process-engineer/document-read-case/practice.ko.json) · [정답·10점 루브릭](drafts/info-process-engineer/document-read-case/answers.ko.md). C03은 이 실습을 참조하며 EX3/모듈 점수로 복제하지 않는다. 여섯 단계의 추가 원고 연결은 갖췄고 기존 표현·별도 개념/목표/맥락 컬렉션·교육 정확성 검토는 남아 있다. 새 runtime 0회이며 기존 실행 근거를 반복 합산하지 않는다.

이전 PR73 및 SHELL_OSI/CONTENT_SYNC_INTEGRATION의 FAIL 기록은 당시 입력의 역사다. 현재 입력은 [새 검사 결과](REQUIREMENTS_CAPSTONE_INTEGRITY.json)를 따른다. 전문가·권리·정식 온톨로지/매핑·운영 공개 HOLD.


## C02 목표별 학습 안내 — draft-5

[학습 안내·독자 가상 사례4개](drafts/info-process-engineer/c02/learning-guide.ko.md) · [연결 메타데이터](drafts/info-process-engineer/c02/learning-guide.json) · [선택 원본·위치·해시](drafts/info-process-engineer/c02/learning-guide.source.json) · [검토 기록](C02_LEARNING_GUIDE_REVIEW.md). 기존 본문·11문항·7카드·2실습·배점과 목표 표현은 유지했다. 목표4개·문제11개(범위 확인1개 포함)·카드/실습9개의 편집 연결 제안을 제공하며 성취·오개념 진단·공식 매핑 승인이 아니다. 새 사례는 점수 없는 설명으로 문항/실습 합계에 더하지 않았다. 전문가·권리·정식 온톨로지·공개 HOLD.


## C03 목표별 학습 안내 — draft-5

[설명·독자 사례5개](drafts/info-process-engineer/c03/learning-guide.ko.md) · [연결 메타데이터](drafts/info-process-engineer/c03/learning-guide.json) · [선택 원본](drafts/info-process-engineer/c03/learning-guide.source.json) · [검토 기록](C03_LEARNING_GUIDE_REVIEW.md). 기존5목표·11문항·7카드·모듈 실습2개와 공유 CAP-EX1을 연결한다. 범위 확인 Q6과 표현 차이의 검토 HOLD를 유지하며 새 사례는 문항/실습 수에 합산하지 않는다. 전문가·권리·정식 온톨로지/매핑·운영 공개 HOLD.


## C01 현황 조사 사례 — draft-2

[독자 사례·빈 조사표·5개 자율 확인과 해설](drafts/info-process-engineer/c01/investigation-case.ko.md) · [편집 연결/권리 메타데이터](drafts/info-process-engineer/c01/module.json#/investigationCase) · [검토 기록](C01_INVESTIGATION_CASE_REVIEW.md). 기존 원고·문항·실습·통계 실행 영수증을 보존한다. 가상 자료와 실제 확인을 구분하며 C01 근거 한계·M01/M27/M33 미승인·전문가/권리/공개 HOLD를 유지한다.


[본문 선언·정의 누락 검사](validation/LESSON_DEFINITION_COVERAGE_20261025.md) — 캡처된 본문 정의와 실제 소유 정의를 대조한다. C03 공유 실습의 별도 소유·점수와 기존 HOLD를 유지한다.


[본문 정의·자산 대상 통합 검토](validation/PR99_PR100_INTEGRATION_20261025.md). #98의 기존 출처 재사용 핀은 별도 고정 검토로 보존하며 자동 갱신하지 않는다.


[코드 예시와 문서 구조 구분](validation/MARKDOWN_FENCE_STRUCTURE_20261025.md) — 실제 앵커·답안 경계와 fenced code 예시를 구분한다. 원고·권리·기존 HOLD를 유지한다.


## C04 값·항목·위치 보충 사례 — draft-4

[독자 사례·15행 종이 추적·자율 확인6개와 해설](drafts/info-process-engineer/c04/item-identity-case.ko.md) · [검토·보존 범위](C04_ITEM_IDENTITY_CASE_REVIEW.md). 값이 같은 서로 다른 항목, 삽입·삭제 뒤의 위치 변화, 호출 성공과 선택 의도를 구분한다. 기존 문항·카드·실습·배점·실행 영수증과 온톨로지 후보/매핑을 보존한다. 새 원고1개·권리 HOLD 자산1개이며 새 실행·성취·공식 매핑 승인은 없다.


## C05 괄호 중첩 보충 사례 — draft-4

[독자 사례·15행 종이 추적·자율 확인6개와 해설](drafts/info-process-engineer/c05/bracket-nesting-case.ko.md) · [검토·보존 범위](C05_BRACKET_NESTING_CASE_REVIEW.md). LIFO로 미완료 중첩을 추적하고 top 확인·pop·첫 오류·입력 끝 검사를 구분한다. 기존 문항·배점·실행 영수증·온톨로지/매핑을 보존하며 새 원고1개·UNKNOWN/HOLD 자산1개를 추가한다. 새 실행·성취·공식 매핑 승인은 없다.


## C06 대기·처리 중·완료 보충 사례 — draft-4

[독자 사례·가상13사건·집계표·자율 확인6개와 해설](drafts/info-process-engineer/c06/work-completion-case.ko.md) · [검토·보존 범위](C06_WORK_COMPLETION_CASE_REVIEW.md). FIFO로 꺼낸 순서와 완료 순서, 빈 대기열과 남은 처리, 대기 용량과 전체 항목 수를 구분한다. 기존 문항·배점·코드·실행 영수증·온톨로지/매핑을 보존하며 새 원고1개·UNKNOWN/HOLD 자산1개를 추가한다. 새 실행·성취·공식 매핑 승인은 없다.


## C07 연속 삭제·위치 보충 사례 — draft-4

[독자 사례·세 방법10단계·자율 확인6개와 해설](drafts/info-process-engineer/c07/multi-delete-case.ko.md) · [검토·보존 범위](C07_MULTI_DELETE_CASE_REVIEW.md). 오래된 위치 재사용의 오삭제와 두 대안을 비교하고 남은 순서·정렬·중복·구현을 구분한다. 기존 문항·배점·코드·실행 영수증·온톨로지/매핑을 보존하며 새 원고1개·UNKNOWN/HOLD 자산1개를 추가한다. 새 실행·성취·공식 매핑 승인은 없다.


## 7개 과정 집필 확장 — ISMS-P 통제 근거 검토

[7개 과정의 현재 범위와 다음 집필](SEVEN_PROGRAMME_CONTENT_STATUS_20261025.md) · [ISMS-P 본문](drafts/isms-p-auditor/control-evidence/lesson.ko.md) · [검토 기록](ISMSP_CONTROL_EVIDENCE_REVIEW_20261025.md). 신규6문제·4카드·1실습·4목표와 편집 개념3개를 기존 정보처리기사17모듈과 별도 패키지로 연결했다. 공식 출제범위·canonical/전문가/권리·공개 승인 없이 합계를 섞지 않는다.


## CPPG 과정 집필 확장 — 목적·항목·보유기간

[현재7개 과정 현황 V2](SEVEN_PROGRAMME_CONTENT_STATUS_20261025_V2.md) · [CPPG 본문](drafts/cppg/purpose-retention/lesson.ko.md) · [검토 기록](CPPG_PURPOSE_RETENTION_REVIEW_20261025.md). 신규6문제·4카드·1실습·4목표와 편집 개념3개를 연결했다. ISMS-P 원고와 V1 검토는 고정 보존하고 새 CPPG/V2를 별도로 확인한다. 공식 출제범위·법률 적용·권리/전문가·공개 승인은 HOLD다.


## 정보보안기사 집필 확장 — 로그 근거 분석

[현재7개 과정 현황 V3](SEVEN_PROGRAMME_CONTENT_STATUS_20261025_V3.md) · [신규 본문](drafts/info-sec-engineer/log-evidence/lesson.ko.md) · [검토 기록](SECURITY_LOG_EVIDENCE_REVIEW_20261025.md). 로그 의미·시각 품질·요청 연결·수집 공백을6문제·4카드·1실습과 연결했다. 기존 ISMS-P/V1·CPPG/V2 입력과 QA는 보존한다. 공식 매핑·전문가·권리·공개는 HOLD다.


## 정보보안산업기사 집필 확장 — 파일 권한 판독

[현재7개 과정 현황 V4](SEVEN_PROGRAMME_CONTENT_STATUS_20261025_V4.md) · [신규 본문](drafts/info-sec-industrial-engineer/file-access/lesson.ko.md) · [검토 기록](FILE_ACCESS_BASICS_REVIEW_20261025.md). 기본 권한 비트·적용 범주·경로 탐색을6문제·4카드·1실습과 연결했다. 기존3패키지/V1–V3의 원고·QA·고정 입력은 보존한다. 공식 매핑·전문가·권리·공개는 HOLD다.
