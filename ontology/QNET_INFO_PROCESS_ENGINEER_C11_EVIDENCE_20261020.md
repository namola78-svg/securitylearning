# C11 데이터 모델링: 기술 근거 보강과 미채택 범위

확인일: 2026-10-20 (Asia/Seoul). 지정 검토자: 이기영. 실제 작성자: Codex AI. `AI_DELEGATED_BY_NAMED_REVIEWER`. 개인 직접 전문가 확인이나 정식 승인이 아니다.

기준 커밋: [`ada734b07d22013e46e1fa976743b4397309b333`](https://github.com/namola78-svg/securitylearning/tree/ada734b07d22013e46e1fa976743b4397309b333). 기준 [개정 JSON](QNET_INFO_PROCESS_ENGINEER_REVISED_DRAFTS_20261020.json) blob: `995bd341227f8085f5abafc5e647b427ad34dc98`. 원래 [개념 JSON](QNET_INFO_PROCESS_ENGINEER_CONCEPT_DRAFTS_20261020.json) blob: `7dec2d2a4ea4c0e03d505befe46249994815b4e0`.

기존 C11·BR02·R04를 덮어쓰지 않고 모델 구성·구조 변환·규칙 검사에 관한 기술 근거를 보강했다. **용어 비동등성과 정규형 구분의 충돌을 확인해 전체 채택은 보류한다.** [짝인 검토 JSON](QNET_INFO_PROCESS_ENGINEER_C11_EVIDENCE_20261020.json)에 스냅샷·출처·판정·권리를 분리했다.

## 실제로 읽은 자료

| 로컬 참조 | 출처·판과 읽은 위치 | 읽기 상태 / 사용 범위 |
| --- | --- | --- |
| C11-REF01 | [Oracle SQL Developer Data Modeler 24.3 — Data Modeler Concepts and Usage](https://docs.oracle.com/en/database/oracle/sql-developer-data-modeler/24.3/dmdug/data-modeler-concepts-usage.html); 24.3; 1.3.4 Logical Model; 1.3.5 Relational Models; 1.4.1 Top-Down Modeling | `RELATED_BODY_PASSAGES_READ`; `PARTIAL_IMPLEMENTATION_EXAMPLE_ONLY` |
| C11-REF02 | [Oracle SQL Developer Data Modeler 24.3 — Data Modeler Dialog Boxes](https://docs.oracle.com/en/database/oracle/sql-developer-data-modeler/24.3/dmdug/data-modeler-dialogs.html); 24.3; 3.30 Design Rules; 3.30.1 Design Rules | `RELATED_BODY_PASSAGES_READ`; `PARTIAL_RULE_CHECKING_EXAMPLE_ONLY` |
| C11-REF03 | [Microsoft Learn — Description of the database normalization basics](https://learn.microsoft.com/en-us/previous-versions/troubleshoot/microsoft-365/microsoft-365-apps/access/database-normalization-description); Previous versions; applies to Access 2021/2019/2016/2013; Description of normalization; First normal form; Second normal form; Third normal form; Other normalization forms | `BODY_PASSAGES_READ_WITH_CONFLICT_FLAG`; `GENERAL_CONTEXT_ONLY_FORMAL_NORMAL_FORM_CLAIMS_NOT_ADOPTED` |
| C11-REF04 | [Ronald Fagin — Multivalued Dependencies and a New Normal Form for Relational Databases](https://research.ibm.com/publications/multivalued-dependencies-and-a-new-normal-form-for-relational-databases); ACM TODS; 1977-09-01; Abstract | `ABSTRACT_BODY_READ_FULL_PAPER_UNVERIFIED`; `DISTINCTION_BETWEEN_4NF_AND_BCNF_ONLY` |

C11-REF01~04는 이 보강 자료 안의 로컬 참조다. 기준 B01~B18을 재번호화하거나 합치지 않는다. 기준 개념 17개·연결 38개·관계 5개·기술 참고 18개·권리 입력표 20개를 수정하지 않았다. 보강 출처 4개와 권리 검토 4개는 별도다.

Oracle 자료는 읽은 제품판 24.3을 기록한 것이며 최신판·도구 채택을 의미하지 않는다. Microsoft 자료는 Access 대상 보관 페이지이고 수정일 표시는 2025-05-26이다. 본문은 읽혔으나 인증 안내 문구도 함께 관찰했다. 최초 회차에서는 Fagin 자료의 IBM Research 소개·초록만 읽었다. 후속 회차는 아래와 같이 저자 연결 PDF를 확보하고 정의 일부를 읽었으며 논문 전체는 여전히 미검증이다. 최초 회차의 웹 문헌 기록과 후속 파일 신원은 분리했다.

## 후속 확인: 저자 연결 원 논문의 정의 일부

확인일: 2026-10-20 (Asia/Seoul). 기준 C11 보강 commit: `8a55730295f5958eeb6bee51dd6a7c7cd79ce7ff`; JSON blob: `cbe6e7cf883a1629969562048af0bde9953a95bb`. 기록 ID: `C11-FAGIN-BODY-20261020-01`. 기존 참조4개·권리 기록4개와 최초 회차는 보존하고 C11-REF04의 추가 자원·부분 본문 읽기만 기록했다.

### 출처와 파일 신원

ACM PDF 경로에서는 본문을 가져오지 못했다. [저자의 논문 목록](https://ronfagin.com/papers/)에 있는 해당 항목을 따라 [저자 연결 PDF](https://s3.us.cloud-object-storage.appdomain.cloud/res-files/500-tods77.pdf)를 확보했다. 제목·저자·권호·쪽수를 첫 페이지 이미지와 대조했다.

| 식별 항목 | 이번 확보 기록 |
| --- | --- |
| 논문 | Ronald Fagin, ACM TODS 2(3), 1977-09, 인쇄 262~278쪽 |
| 파일 | 원격 경로의 500-tods77.pdf; 내부 보관명 fagin-tods77.pdf |
| 실제 파일 크기 / 쪽수 | 1,288,349 bytes / 17쪽 |
| SHA-256 | `95d888900d75c7b48428ad7836d5418e4c739e5c808a7d52245d1de969c95a70` |
| 확보 경로의 한계 | 저자 목록에서 연결한 파일이다. 발행기관 체크섬·서명·ACM 경로 파일과의 바이트 동일성은 미확인 |

### 읽은 범위와 정의의 구분

| 위치 | 확인한 내용 | 검증 한계 |
| --- | --- | --- |
| §2, 인쇄265 / 물리4쪽 | 다치 종속성 정의와 서로소 전제 | 다른 절의 일반화·특수 사례까지 검증하지 않음 |
| §3, 인쇄267 / 물리6쪽 | BCNF: 비자명한 함수 종속성의 결정자가 모든 속성을 함수적으로 결정해야 함 | 원 논문의 표기 아래 정의를 읽은 결과 |
| 같은 쪽 | 4NF: 비자명한 다치 종속성에 같은 결정 조건을 요구함 | 모든 정규형의 형식 이론을 검증한 것은 아님 |
| §3 Theorem2, 같은 쪽 | 4NF이면 BCNF라는 진술 | 증명을 독립 검증한 것으로 기록하지 않음 |
| 인쇄268 / 물리7쪽 | 이어지는 문맥을 텍스트로 확인 | 분해 알고리즘·성질 검증 또는 실행 아님 |

물리1·4·6쪽은 로컬 렌더링으로 시각 대조했다. 화살표 등 OCR의 오독을 그대로 기술 요약에 옮기지 않았다. **논문 전체를 읽거나 모든 증명을 검증한 상태는 아니다.** 이전의 BCNF·4NF 동일시 서술 미채택에 원문 위치 근거를 보강했으며, 새로운 공식 평가 범위나 매핑을 만들지 않는다.

### 권리·남은 범위

첫 페이지의 당시 비영리 재출판·고지 조건 문구를 관찰했다. 그 적용 가능성을 검토하거나 현재 이용행위를 허가한 것은 아니다. 기존 초록 참조의 권리 상태를 PDF 파일 이용 허락으로 확대하지 않도록 파일 용도의 별도 검토 필드를 두었다. 허용 행위는 미기입, 권리 UNKNOWN / 공개 HOLD다. 원문 PDF·렌더링 이미지는 Git에 추가하지 않는다.

1NF·2NF·3NF·5NF의 전체 정의, 종속성 보존·분해 증명, 일반 설계 절차·품질 기준, M11/M21의 공식 평가 깊이와 최종 대상·전문가 심사는 남는다. C11·BR02·R04 및 두 매핑은 기존 상태를 유지한다. 이 확인은 공식 출제기준 확인·의미 승인·재이용 승인과 별개의 기술 근거다.

이번 추가 기록의 구조·보존 검사 16개를 통과했다. 최초 회차의 18개 검사는 당시 스냅샷으로 그대로 남기며 합산하지 않는다.

## 보강된 부분과 남은 부분

| C11의 검토 범위 | 확인한 근거 | 확정하지 못한 범위 |
| --- | --- | --- |
| 개체·속성·관계 등의 표현과 모델 구성 활동 | C11-REF01: 구현 독립 표현과 SQL 구조를 구분하는 제품 사례가 있다. | C11의 모든 업무 제약 종류와 일반 개념/논리 단계의 경계 |
| 모델링 절차와 구조 변환 | C11-REF01: 선택 가능한 제품 절차에 모델 구성·규칙 검사·변환이 포함된다. | BR02의 두 단계가 모든 프로젝트의 필수·분리 절차라는 주장 |
| 모델 품질 검토 | C11-REF02: 선택한 규칙에 따른 위반 탐지 기능은 확인했다. | 업무 의미의 완전성·정확성·전체 품질검증 또는 Q-net 요구의 전 범위 |
| 정규화의 참고 근거 | C11-REF03, C11-REF04: 정규화의 일반적 동기를 설명하는 참고 자료와 고차 단계 구분의 초록 근거를 찾았다. | 1NF~5NF의 형식적 정의 전체·분해 성질·실제 평가 깊이 |

### 용어 대응을 자동 채택하지 않는 이유

Oracle의 logical model은 구현 독립적인 ER 표현을, relational model은 SQL 테이블·열 등을 다루는 제품 용어다. 따라서 Oracle의 logical이라는 이름을 기존 BR02-B 논리적 데이터 모델 설계와 바로 동일시하지 않는다. 이는 **정의와 범위를 비교해야 한다는 편집 판단**이며 모든 문헌의 개념/논리 단계가 같거나 다르다는 결론은 아니다.

### 정규형 구분의 충돌

Microsoft 보관 문서의 Other normalization forms는 BCNF와 제4정규형을 동일시한다. 반면 Fagin 논문의 IBM 공식 초록은 제4정규형을 BCNF보다 엄격한 단계로 설명한다. 이 충돌 때문에 전자의 동일시 서술을 형식적 정의의 근거로 **채택하지 않는다**.

정규화의 일반 동기와 고차 단계의 구분을 확인한 수준이다. 각 정규형의 완전한 정의·종속성 조건·무손실 분해·종속성 보존을 검증한 결과가 아니다. Microsoft 문서의 나머지 입문 설명도 형식 이론의 최종 근거로 승격하지 않는다. 공식 출처라는 사실과 개별 서술의 정확성을 별개로 검토했다. 원 발행처에 수정 요청을 보내거나 교정 완료를 확인하지 않았다.

## 공식 출제기준 연결과 관계

이번 단계에서 Q-net 본문을 새로 열지 않았다. 두 판 5쪽의 앞선 관찰과 기준 locator를 참조한다.

| 연결 | 판·위치 | 보존한 원문 식별 | 현재 상태 |
| --- | --- | --- | --- |
| M11 → C11 | qnet-info-process-engineer-2026; 필기 p.5; 2026-01-01~2026-12-31 양 끝 포함 | 1. 데이터모델링 및 설계; 형제 순서 2 | PROPOSED / UNRESOLVED |
| M21 → C11 | qnet-info-process-engineer-2027-2029; 필기 p.5; 2027-01-01~2029-12-31 양 끝 포함 | 2. 데이터모델링 및 설계; 형제 순서 2 | PROPOSED / UNRESOLVED |

구판 둘째 세부항목의 중복 번호 1.과 신판의 2.를 보존했다. 데이터모델 개념·E-R·논리 모델링·정규화·품질검증이라는 공식 항목 전체를 C11 하나나 특정 제품 절차와 동등하다고 확정하지 않는다. 새 문헌은 기술 참고이며 Q-net의 지정 문헌·도구·평가 깊이 확인이 아니다.

C11 정의는 그대로다: **업무의 데이터와 관계·제약을 식별하여 개념적 또는 논리적 표현으로 조직하고 설계를 검토하는 활동.** BR02-A/B는 미채택, R04(C10→C11 related)는 PROPOSED / 보류다. 정의 수정·새 개념·새 공식 매핑·상태 승격·canonical ID 할당은 없다.

## 권리와 공개

보강 출처 4개의 버전·URL·읽은 절·확보일을 별도 권리 기록과 연결했다. 허락 근거·권리자 확인·허용 행위·지역·기간·검토자·증빙은 미확립이며 모두 `UNKNOWN / HOLD`다. IBM 페이지의 ACM 저작권 고지도 관찰 사실일 뿐 재이용 허락이 아니다. 파생 편집 내용의 권리·공개 판단도 별도로 HOLD다.

기준 권리 입력표 20개는 보존한다. 출처 공개·본문 확인·사용자 위임은 재이용 승인이나 학습 콘텐츠 공개를 의미하지 않는다. 제품 설치·규칙 실행·DDL 생성·DB·프로덕션·배포·학습 콘텐츠·병합은 수행하지 않는다.

## 검증과 후속 검토

구조·스냅샷·상태 18개 검사를 통과했다. 참조 4개·범위 비교 4개·기존 연결 2개의 locator/기간/해시·C11/BR02/R04 스냅샷·충돌 근거·미검증 한계·독립 권리 4개를 검사했다. 기술 이론·문헌 전체·의미·전문가·권리 승인의 완료를 뜻하지 않는다.

다음에는 용어와 범위의 대응, 형식적 정규화 근거, 업무 의미·품질검증 기준을 보완해 C11 분리·수정 여부를 판단해야 한다. 현재 결론은 `PARTIAL_EVIDENCE_ADDED_DEFER_OVERALL_ADOPTION`이다.
