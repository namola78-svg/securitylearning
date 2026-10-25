# 출처 행 삭제와 명시된 참조 관계의 대조

기준은 Draft #94 HEAD `7b096df3d19ee7e0842b830b59966fe5f968f594`다. 기존 기술 출처 원형의 ID·캡처 검사를 재사용하고 행 자체를 삭제하면 그 검사를 건너뛰던 공백을 보완한다. 원고·편집 ID·snapshot·원본 색인·검토 대장은 수정하지 않는다.

## 실제 입력과 규칙 선택

기존 구현은 남아 있는 출처 행의 정합성을 확인했다. C12 필수 인용1행/전체 목록 삭제, 다른 유효 인용으로 행 수를 유지한 교체, C04 미캡처 이력 삭제, 명시된 블록 참조의 연결 단절, C04 미캡처 행만 남겨 로컬 캡처 행을 대신하는 여섯 경우가 모두 다섯 필수 검사 PASS였다. 임시 색인의 metadata blobSha도 맞춰 오래된 해시 실패와 구분했다.

전체 snapshot의 TechnicalReference를 모두 채택해야 한다는 규칙은 만들지 않는다. 실제 C03 snapshot에는 기술 출처5개가 있지만 본문 Lesson.referenceIds는 NASA3개다. 추가 OWASP2개는 문맥 캡처로 남아 있고 모듈 technicalSources에 강제로 추가하지 않는다. 일부 모듈의 보충 인용도 본문 목록 외에 존재하므로 출처 목록과 요구 집합이 정확히 같아야 한다고 요구하지 않는다.

공통 필수 관계는 다음 두 선언에서 읽는다.

1. 기존 본문 ID 검사를 통과한 통합 snapshot의 Lesson.referenceIds.
2. 실제 모듈/문제·실습 메타데이터가 명시한 referenceEntityIds. 전체 snapshot의 다른 개체나 sourcePayload에서 채택 관계를 추론하지 않는다.

배열/ID 형태가 잘못되면 TECHNICAL_REFERENCE_LIST_INVALID다. 같은 참조가 여러 번 나와도 정의 중복으로 취급하지 않고 모듈별 집합으로 대조한다.

기술 출처 행은 기존 ID·역할·해시·포인터·판 검사를 통과하고 로컬 snapshot 참조를 가질 때만 필수 관계를 충족한다. 원형의 ID 문자열이 남아 있거나 snapshot에 개체가 있다는 것만으로 목록의 누락을 보충하지 않는다. 필수 관계가 충족되지 않으면 TECHNICAL_SOURCE_COVERAGE_MISSING이다. 미캡처 HOLD 행은 이 검사에서 로컬 캡처의 대체물이 아니다.

기존 미캡처 이력7건은 #94의 UNCAPTURED_TECHNICAL_SOURCE_PINS를 재사용해 해당 모듈의 로컬 id가 목록에 남아 있어야 한다. 없으면 TECHNICAL_SOURCE_HISTORY_MISSING이다. 남은 행의 지문은 기존 검사로 확인하며, 삭제해서 NOT_RUN/HOLD 기록을 조용히 없앨 수 없다. 새 기준표나 권리 규칙을 만들지 않는다.

## 현재 범위와 보존

정상 입력은17모듈의 **모듈/출처 ID 관계69개**를 대조한다. technicalSourceCoverageModulesChecked와 technicalSourceRequirementPairsChecked로 보고한다. 69는 관계 수이며 인용 원형93행과 다른 집계다. 기존93행/로컬 snapshot86/미캡처7건 NOT_RUN·HOLD와 모듈 정의619개를 유지한다. 인용 순서·동일 출처의 서로 다른 로컬 인용·중복 참조 간선은 허용하며 새 소유 정의나 승인을 만들지 않는다.

이 규칙은 명시된 필수 관계와 고정 역사 이력을 검사한다. 모든 보충 인용이나 snapshot의 모든 문맥을 채택했다는 완전성/의미/교육 품질 판정이 아니다. 자료와 기준 코드를 같이 바꾸는 경우를 독립 서명으로 막지 않으며 기존 비원자적 입력 안정성의 한계도 유지한다.

전후 프로브와 원시 로컬 결과는 `evidence/c01-technical-coverage-integration/`에 있다. 여섯 변조는 정식 엔진71문서와 입력 안정성이 PASS이고 기존 해시 불일치가 없어도 전체 FAIL이다. 기존 스키마/권리/출처 검사를 교체하지 않으며 정식 엔진 대상은 기존71문서다.

원고200파일·기존 ID·문항/정답/배점·snapshot·실습 receipt·색인 JSON/Markdown·schema/catalog/lock·검토 자료·기존 회귀를 보존한다. 모듈17/843자산·공유1실습/11자산·학습 안내202원형을 유지한다.

사람 판단0·목표 차이9건·원천 실행 표기2건과 미캡처 등 HOLD, rights UNKNOWN·전문가/권리·정식 온톨로지/매핑/공개 HOLD·publishable=false다. 앱/API/운영 DB·canonical/학습 evidence 쓰기·외부 원천 신규 취득·예제/제품/브라우저 실행·승인·공개/배포·병합·runner/결제 설정 변경은 없다. 원격은 새 HEAD의 run/job/runner/steps로 별도 확인하고 단계가 없으면 NOT_RUN이며 로컬 PASS를 원격/제품 PASS로 표시하지 않는다.

이번 통합 제출은 [C01 사례 통합 범위](C01_TECHNICAL_COVERAGE_INTEGRATION_20261025.md)에 따라 #95의 원고와844자산 입력을 함께 사용한다. 위843자산은 출처 목록 규칙을 처음 대조한 #94 기반 입력이며 현재 통합 자산 수와 구분한다.
