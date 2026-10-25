# 본문 선언과 모듈 정의의 누락 대조

기반은 Draft #97 HEAD `42ab9212a98aa315b3a24494c505946eabad9dc4`다. 기존 정의 ID 중복·역할·출처·권리 검사와 후보 색인 검사를 유지한다. 원고·snapshot·문항·정답·배점·기존 색인·기존 회귀·schema·lock을 바꾸지 않는다.

## 재현한 공백

C12의 카드1개/모든 카드 행 삭제, 카드 로컬 ID를 일반 보충 자료로 변경, 본문 블록과 권리 행 동시 삭제, 문항/실습의 정의와 문제·해설 자산 쌍 삭제를 대조했다. 임시 입력의 색인 blobSha·개수와 문항/실습 점수를 실제 남은 자료에 맞췄다. 여섯 경우 모두 #97의 필수5개와 정식71문서 검사가 통과했다. 본문 캡처의 정의 목록은 그대로 남아 있었다.

이는 원래 색인·권리 스키마가 없거나 고장 났다는 뜻이 아니다. 남아 있는 행의 정합성과 개수·해시는 기존 검사가 확인했지만, 본문이 선언한 정의가 모두 존재하는지 확인하지 않았다.

## 새 교차 파일 규칙

기존 lesson_identity가 선택한 단일 Lesson의 objectiveIds/contentBlockIds/questionIds/practiceIds/flashcardIds만 사용한다. 각 값은 해당 역할의 ID를 담은 배열이며 중복을 허용하지 않는다. 잘못된 선언은 LESSON_DEFINITION_LIST_INVALID다.

이미 해당 모듈/실습에서 SOURCE_ROLE_KIND_MISMATCH가 검출되면 기존 역할 오류를 우선 보존하고 새 정의 범위 검사는 수행하지 않는다. 그 모듈의 정의 범위를 PASS로 기록하지 않는다. 기존 역할 변조 회귀의 오류 집합을 완화하거나 수정하지 않는다.

선언 집합은 실제 learningObjectives/contentBlocks/practice.questions/practice.exercises 및 FC숫자 카드 소유 정의와 일치해야 한다. 누락·추가 정의·일반 자료로 재표기해서 소유 정의에서 빠뜨린 경우는 LESSON_DEFINITION_COVERAGE_MISMATCH다. 이 규칙은 권리/소유 행을 자동 생성하거나 삭제한 자료를 복구하지 않는다. 새 원고에서 정의를 추가·제거하려면 본문 선언과 관련 근거를 일관되게 개정하여 별도로 검토해야 한다.

전체 snapshot에 존재하는 모든 개체나 문맥을 강제로 모듈에 채택하지 않는다. 정의 순서·기존 표현 차이·목표 매핑의 의미를 새로 승인하지 않는다. sourcePayload나 원고 텍스트에서 정의를 추론하지 않는다.

## C03 공유 실습의 소유 경계

C03 본문의 실습 선언3개 중2개는 모듈 실습이고1개는 기존 CAP-EX1 공유 실습이다. linkedSharedExercises의 명시 링크는 다음 범위에서 확인한다.

- 기존 source_ref로 sourceEntityId의 PracticalExercise 역할·캡처·포인터·해시·판을 확인한다.
- 로컬 file/jsonPointer/targetId가 실제 공유 실습을 가리키고, metadata.json의 PRACTICE 파일·형식·caseId와 일치하는지 확인한다.
- includedInModuleExerciseCount/includedInModulePoints는 정확히 false, countsAsSingleStandaloneSharedExercise는 정확히 true여야 한다. 숫자0/1은 불리언을 대신하지 않는다.
- 같은 공유 ID의 링크 중복과 모듈 소유/공유 소유 겹침을 거부하고, 전체 검사에서 기존 shared checker가 집계한 공유 소유 ID인지 확인한다.

이는 새 공유 실습 계약이나 학습 완료/점수 부여 정책이 아니다. 기존 공유 schema/실행 영수증 검사와 별도 소유·별도 점수 구조를 재사용한다. 링크는 모듈 소유 정의로 등록하지 않는다.

## 정상 범위와 근거

17모듈의 선언 관계603개=모듈 소유 관계602개+공유 링크1개다. 기존 모듈 정의619개에는 본문17개가 포함되며, 공유 실습1개는 별도다. 정의619·17모듈/844자산·공유11자산·71목표·166문항·100카드·34모듈 실습과 출처 관계69개·인용93행/로컬 캡처86행/미캡처7행을 유지한다.

definitionCoverageModulesChecked/lessonDefinitionRequirementsChecked/linkedSharedDefinitionsChecked는 이 교차 파일 검사 범위이며 정식 엔진의 새 문서 수가 아니다. 정식 대상은 기존71문서다.

전후 프로브·완료 영수증·원시 검사 결과·보존 대조는 `evidence/lesson-definition-coverage/`에 기록한다. 과거 실행 근거는 덮어쓰거나 이번 실행으로 전용하지 않는다. 전체 회귀는 정렬한 test ID를4분할하고 각 selectedTestIds와 completedTestIds가 정확히 일치하는 완료 JSON, 실패·오류·skip 및 종료 코드를 대조한다.

기존 목표 표현 차이9건·C14/C15 원천 실행 표기2건·미캡처7건 NOT_RUN/HOLD·사람 판단0을 보존한다. 전문가/권리·정식 온톨로지/공식 매핑·공개 HOLD, rights UNKNOWN, publishable=false다. 이 검사는 교육 정확성·독립 서명·원자적 snapshot·저작권/재이용 승인 근거가 아니다. 앱/API/운영 DB 연결·canonical/학습 evidence 쓰기·예제/제품/브라우저 실행·원천 신규 취득·승인·공개·배포·main/선행 Draft 병합·runner/결제/필수 검사 설정 변경은 없다. 새 HEAD 원격 실행은 run/job/runner/steps로 별도 확인한다.
