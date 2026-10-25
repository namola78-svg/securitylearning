# 기술 출처 원형과 캡처 ID의 결속

기준은 Draft #93 HEAD `e899da9f3d4ca7cc9434772ef1164923334a42fd`다. 기존 source_ref의 캡처/역할/해시/포인터/판 검사와 권리 스키마를 재사용한다. 원고·편집 ID·snapshot·색인·검토 대장은 바꾸지 않는다.

## 기존 검사와 실제 구조

현재 technicalSources는93행이다. 84행은 editorialEntityId,6행은 sourceEntityId를 사용하고3행은 식별자 없는 과거 기술 검토 메모다. 모듈 내부 로컬 id는 모두 고유하다. 86행은 로컬 snapshot 참조가 있고7행은 없다.

기존 source_ref는 원형의 sourceEntityId를 대조하지만 editorialEntityId는 대조하지 않았다. 그래서 유효한 캡처 ID/해시/포인터가 남아 있어도 원형 ID 변조·다른 유효 참조로 교체·참조 삭제·로컬 id 중복이 모두 기존 다섯 필수 검사에서 PASS였다. snapshotFile만 삭제하는 경우도 PASS였다. 임시 색인의 metadata blobSha를 맞춰 오래된 해시 실패와 구분한 전후 프로브를 보존했다.

반면 기술 출처의 rightsStatus=UNKNOWN·publicationDecision=HOLD 필수 조건은 기존 스키마가 이미 검사했다. UNKNOWN 누락 대조군은 변경 전부터 STRUCTURE_INVALID/FAIL이다. 이 권리 규칙을 다시 구현하지 않는다.

## 공통 규칙과 범위

- 모듈 내부 technicalSources.id는 비어 있지 않은 문자열이며 중복될 수 없다. 다른 모듈의 같은 로컬 id와 로컬 캡처가 있는 출처의 반복 인용은 허용한다. 미캡처 이력은 아래 고정7건 제약을 따른다. 기술 인용을 모듈 정의 ID로 등록하지 않는다.
- editorialEntityId/sourceEntityId와 직접 참조의 entityId가 선언되면 기술 참조 namespace의 ID여야 한다. 원형의 모든 선언과 sourceReference/currentSourceReference/sourceReferences의 ID가 같아야 한다. 원형 ID나 참조를 한쪽만 삭제해 결속을 없앨 수 없다.
- 잘못된 참조 객체/배열은 거부한다. 실제 캡처의 조회·역할·해시·포인터·버전 검사는 기존 source_ref를 호출해 수행하며 새 출처 엔진을 만들지 않는다.
- 로컬 snapshot이 없는 기록은 아래7개의 **기준 #93 원형과 동일한 의미 JSON 지문**일 때만 역사적 미캡처 기록으로 남긴다. 다른 출처의 snapshotFile 삭제, 새 미캡처 기록, 역사 원형의 의미 변경은 TECHNICAL_SOURCE_CAPTURE_REQUIRED다. 같은 PR에서 기준 코드까지 함께 바꾸는 공격을 독립 서명으로 막는 규칙은 아니다.

| 로컬 snapshot이 없는 원형 | 상태 |
| --- | --- |
| C02 N1/N2, C03 N3 | 기존 기술 검토 메모3건. ID를 발급하거나 새 캡처를 만들지 않음 |
| C04 T-NIST-1, C05 T-NIST-2, C06 T-NIST-3, C07 T-NIST-4 | Library 원본 pointer만 있는 역사적 인용4건. 선언 ID 결속은 확인하지만 로컬 snapshot/해시 검증 근거가 아님 |

7건은 technicalSourceCaptureHolds에 **HOLD·snapshotValidation=NOT_RUN·historicalBaselineMatch=true**로 보고한다. 정상 입력의 technicalSourcesChecked=93, technicalSourcesWithLocalSnapshot=86과 구분하며, 기술 출처93건 모두의 캡처가 검증됐다고 표시하지 않는다. 원형의 과거 BODY_READ 표기를 현재 재취득/검증으로 바꾸지 않는다. 기존 목표 차이 warning9건의 개수/의미는 바꾸지 않는다.

기존 권리 스키마와 보호 필드는 계속 적용된다. 미캡처 이력 지문 일치나 필수 편집 검사 PASS는 원본 진위·권리·교육 의미·전문가 승인·콘텐츠 공개 근거가 아니다. 이 기록들은 계속 UNKNOWN/HOLD다. 미캡처 이력을 새 캡처로 대체하려면 원고 변경과 그 근거를 별도로 검토해야 하며 이 검증기는 자료를 취득하거나 정정하지 않는다.

## 보존과 검증

전후 프로브와 원시 결과는 `evidence/technical-sources/`에 있다. 새 ID/참조 결함 다섯 종류는 기존 해시가 유효하고 정식 엔진71문서·입력 안정성도 PASS인 상태에서 전체 FAIL이다. 권리 누락 대조군은 기존 스키마 FAIL을 유지한다.

원고200파일·기존 ID·색인 JSON/Markdown·schema/catalog/lock·검토 자료·기존 회귀를 보존한다. 모듈 정의619·17모듈/843자산·공유1실습/11자산·학습 안내202원형과 정식71문서 범위는 그대로다. 원형을 새 DTO 형태로 변환하거나 승인하지 않는다.

사람 판단0·목표 차이9건·원천 실행 표기2건 등 HOLD, rights UNKNOWN·전문가/권리·정식 온톨로지/매핑/공개 HOLD·publishable=false와 기존 입력 안정성의 비원자적 한계를 유지한다. 앱/API/운영 DB·canonical/학습 evidence 쓰기·외부 원천 신규 취득·예제/제품/브라우저 실행·승인·공개/배포·병합·runner/결제 설정 변경은 없다.

원격 CI는 새 HEAD의 run/job/runner/steps로 별도 확인한다. 단계가 없으면 NOT_RUN이며 로컬 PASS를 원격/제품 PASS로 표시하지 않는다.
