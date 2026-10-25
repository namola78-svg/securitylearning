# 출처 ID 별칭의 모순 거부

기준은 Draft #92 HEAD `316af72508ad599753a71623313c481d7acb1c4d`다. 기존 `Checker.source_ref()`의 포인터·해시·캡처 ID·역할·판 검사를 재사용하고, 두 ID 필드가 함께 있을 때의 모순만 보완한다. 원고·편집 ID·snapshot·색인·검토 대장은 수정하지 않는다.

## 재현과 규칙

출처 참조는 `entityId` 또는 `sourceEntityId`를 읽는 기존 대체 경로를 갖는다. 이전 구현은 `r.get("entityId", r.get("sourceEntityId"))`에서 앞 필드가 있으면 뒤 필드의 값을 확인하지 않았다.

임시 복사본의 C12 문항·카드·기술 출처에서 entityId/포인터/entitySha256은 그대로 두고 sourceEntityId만 다른 개체 ID로 추가했다. 임시 색인의 해당 파일 blobSha도 맞춰 오래된 해시 실패와 구분했다. 세 경우 모두 기존 다섯 필수 검사에서 PASS였다.

새 규칙은 간단하다. **snapshotFile을 가진 출처 참조에 두 필드가 함께 선언돼 있으면 entityId == sourceEntityId여야 한다.** 다르면 SOURCE_ID_ALIAS_MISMATCH로 거부한다. 이어지는 기존 캡처 조회·부모 sourceEntityId·역할·해시·포인터·버전 검사는 그대로다. 어느 값으로 고쳐 쓰거나 선택해서 정상화하지 않는다.

| 입력 | 처리 |
| --- | --- |
| entityId만 있음 | 기존 조회·검사 유지 |
| sourceEntityId만 있음 | 기존 대체 조회·검사 유지 |
| 두 필드가 같은 ID | 기존 조회·검사 유지. 일치 자체가 권리/매핑/전문가 승인은 아님 |
| 두 필드가 다른 ID | SOURCE_ID_ALIAS_MISMATCH/전체 FAIL |
| 뒤 별칭이 null·빈 값·다른 타입 | 선언된 값으로 비교하며 없는 필드처럼 무시하지 않음 |
| 두 필드 모두 없음 | 기존 SOURCE_REFERENCE_INVALID 등 실패 유지. 캡처의 개체를 임의 선택하지 않음 |

sourceReference·currentSourceReference·sourceReferences 및 직접 참조의 공통 함수에 적용한다. 본문·목표·블록·문항·카드·실습·기술 참조의 일곱 캡처 역할에서 회귀로 확인한다. 직접 참조의 부모 ID 대조와 #92 본문 결속이 이미 잡는 경우도 있으며, 이번 전후 프로브의 세 경우는 그 검사까지 모두 PASS였던 중첩 참조다.

현재 단일 별칭·동일한 이중 별칭의 저수준 조회 동작을 보존하는 것이며, 새 런타임 DTO나 별칭 마이그레이션을 승인하는 변경이 아니다. 모듈 원형을 이중 별칭 형태로 변환하지 않는다. 과거/현재 캡처의 같은 ID 반복은 계속 허용하며 #92의 정의/참조 구분도 유지한다.

## 검증과 보존

전후 프로브와 원시 로컬 결과는 `evidence/source-aliases/`에 있다. 변조된 세 입력은 정식 엔진71문서 PASS와 입력 안정성 PASS여도 새 교차 필드 규칙으로 전체 FAIL이다. 구조 통과·안정된 입력이 모순된 출처 선언을 정당화하지 않는다.

기존 모듈 정의619개·17모듈/843자산·공유1실습/11자산·학습 안내202원형·정식71문서 범위를 유지한다. 원고200파일·원본 색인 JSON/Markdown·source snapshot·schema/catalog/lock·검토 대장과 기존 회귀를 바꾸지 않는다. workflow는 새 테스트 파일 경로 trigger만 추가하며 jobs/permissions·제품 workflow를 보존한다.

필드 일치를 원본 HTML/PDF의 진위·권리·교육 품질·의미 동등성·전문가 승인 근거로 전용하지 않는다. 사람 판단0, 목표 차이9건과 원천 실행 표기2건 등 HOLD, rights UNKNOWN·정식 온톨로지/매핑/전문가/권리/공개 HOLD·publishable=false다. 기존 입력 안정성의 비원자적 한계도 유지한다.

앱/API/운영 DB·canonical/학습 evidence 쓰기·외부 원천 신규 취득·예제/제품/브라우저 실행·승인·공개/배포·병합·runner/결제 설정 변경은 없다. 원격은 해당 HEAD의 run/job/runner/steps로 별도 관찰하며 단계가 없으면 NOT_RUN이다. 로컬 PASS를 원격/제품 PASS로 표시하지 않는다.
