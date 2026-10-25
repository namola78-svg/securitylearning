# 모듈 편집 정의 ID와 반복 참조의 구분

기준은 Draft #91 HEAD `c3113c951ce485c84fdca540ba4e86b749bce7ba`다. 모듈 ID와 목표·블록·문항·실습의 편집 ID 검사를 재사용하고 카드와 본문 정의가 빠진 지점을 보완한다. 원고·편집 ID·원본 색인·검토 대장은 수정하지 않는다.

## 확인한 공백

기존 `Checker.editorial_ids`는 목표·블록·문항·실습과 명시된 module.editorialEntityId를 등록했다. 카드 FCn의 출처 ID는 형식/역할/참조 해시를 확인했지만 정의 ID 집합에는 등록하지 않았다. 본문의 module.editorialEntityId도 자산/통합 캡처의 본문 ID와 결속하지 않았다.

임시 복사본에서 세 경우를 확인했다. 같은 모듈의 FC1/FC2에 동일한 ID·기존/현재 출처 참조를 지정하거나, C13 카드가 C12 카드의 ID와 유효한 캡처 참조를 재사용하거나, C12 본문 편집 ID만 다른 값으로 바꿔도 기존 다섯 필수 검사가 모두 PASS였다. 변조한 모듈의 **임시 색인 blobSha도 맞춰** 오래된 해시 때문에 실패하는 경우와 구분했다. snapshot이나 실제 원고는 바꾸지 않았다.

## 공통 규칙

| 대상 | 정의·참조 처리 |
| --- | --- |
| 목표/블록/문항/모듈 실습 | 기존 각 원형의 sourceEntityId를 한 번 등록. 공통 define_editorial_id 함수로 기존 중복 규칙 재사용 |
| 카드 | 모듈의 FCn 자산 원형의 sourceEntityId를 같은 정의 집합에 등록. 같은 모듈·다른 모듈의 중복 모두 DUPLICATE_EDITORIAL_ID |
| 본문 | module.editorialEntityId, LESSON 자산의 sourceEntityId, integratedSource의 entityId/sourceEntityId 및 본문 참조가 선언한 ID가 서로 같아야 함. 선택한 ID가 통합 snapshot 안의 Lesson으로 정확히 한 번 존재해야 함 |
| 역사적 C02/C03 형태 | 본문 ID 직접 선언이 없는 현재 원형은 통합 snapshot에 Lesson이 하나일 때만 그 ID를 검사상 소유자로 선택. 원형에 필드를 추가하거나 ID를 발급하지 않음. 없거나 둘 이상이면 LESSON_OWNER_UNRESOLVED |
| 문맥 Lesson 복수 캡처 | 명시된 본문 소유자가 있으면 해당 Lesson 하나를 선택할 수 있음. 선언된 소유자가 캡처에 없으면 LESSON_CAPTURE_IDENTITY_MISMATCH |
| 반복 참조·설명·버전 캡처 | 기존/현재 snapshot과 같은 개체의 sourceReference/currentSourceReference/sourceReferences, 문항/실습의 정답·해설 자산, 학습 안내·공유 사례의 참조는 그 자체로 새 정의가 아님. 같은 ID의 반복 참조를 중복 정의로 처리하지 않음 |
| 공유 실습 | 기존 sharedEditorialDefinitionIds와 모듈 정의 집합의 충돌 대조 유지. CAP-EX1은 기존처럼 공유 정의1개/11자산이며 모듈 실습으로 복제하지 않음 |

본문 선언이 서로 다르면 LESSON_IDENTITY_MISMATCH다. 캡처의 일치 여부는 LESSON_CAPTURE_IDENTITY_MISMATCH이며 기존 source_ref의 역할·해시·버전·포인터 검사는 계속 수행한다. 본문과 카드 정의도 모듈 간 중복 검사에 포함한다.

현재 모듈 정의는 **619개 = 본문17 + 목표71 + 블록231 + 문항166 + 모듈 실습34 + 카드100**다. 이전 집합517개에 빠져 있던 카드100개와 역사적 본문2개를 포함한 결과이며 새 콘텐츠102개를 만든 것이 아니다. `moduleEditorialDefinitionIdsChecked`와 통합 결과의 `moduleEditorialDefinitions`로 이 수를 보고한다. 하드코딩된 상한이나 승인 수가 아니다.

정식 Draft202012 엔진 대상은 기존71문서다. 구조/출처 해시가 유효해도 소유 정의가 중복되거나 본문 ID가 다르면 교차 파일 검사는 FAIL이고 통합 결과도 FAIL이다. 입력 안정성의 PASS가 이 결함을 덮지 못한다.

## 보존과 한계

모듈17/843자산·공유1실습/11자산·학습 안내202원형을 보존한다. 원고200파일·색인 JSON/Markdown·schema/catalog/lock·검토 대장과 source snapshot을 바꾸지 않는다. 반복 캡처에서 모든 ID가 전역 유일해야 한다고 요구하지 않으며, 정의/참조의 편집 배치에 관한 규칙이다. 텍스트의 의미 동등성·교육 품질·외부 원본의 진위를 판정하거나 원본 HTML/PDF를 새로 취득하지 않는다.

사람 판정0·목표 차이9건과 원천 실행 표기2건의 HOLD, rights UNKNOWN·전문가/권리·정식 온톨로지/매핑/공개 HOLD·publishable=false를 유지한다. 앱/API/운영 DB·canonical/학습 evidence 쓰기·예제/제품/브라우저 실행·승인·공개/배포·병합·runner/결제 설정 변경은 없다. 기존 비원자적 입력 안정성의 한계도 유지한다.

검사 결과와 전후 프로브는 `evidence/editorial-definitions/`에 보존한다. 원격 CI는 해당 HEAD의 실제 run/job/runner/steps로 별도 관찰하고 실행 단계가 없으면 NOT_RUN이다. 로컬 PASS를 원격/제품 PASS로 표시하지 않는다.
