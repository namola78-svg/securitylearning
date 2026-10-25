# 편집 자산 역할과 실제 파일 연결 — 2026-10-25

## 재현한 공백

기준은 Draft #97 `42ab9212a98aa315b3a24494c505946eabad9dc4`이다.
기존 검사는 파일 존재·앵커·source snapshot·개별 권리·색인을 검사했지만,
유효한 파일을 가리키는 자산 행과 해당 파일의 편집 역할이 일치하는지는 일부만 검사했다.

C12 임시 복제에서 본문·문제·실습·블록·카드 행을 다른 정상 답안 파일로 돌리거나,
블록 행을 같은 본문의 다른 정상 블록 앵커로 돌린 6종이 모두 필수 5개 PASS였다.
색인의 metadata Git blob hash도 갱신하여 기존 해시 검사 실패로 결과를 대신하지 않았다.
원고·캡처·source hash·권리·편집 ID는 변경하지 않았다.

## 공통 규칙

| 자산 역할 | 검사할 대상과 kind |
| --- | --- |
| `LESSON` | 모듈 `files.lesson`과 `learning_content` |
| 실제 `contentBlocks`의 ID | 블록의 명시된 file, 없으면 모듈 `files.lesson`; `learning_content` |
| 실제 문제·실습의 ID | 모듈 `files.practice`; 각각 `question` / `practical_exercise` |
| 위 항목의 `-EXPLANATION` | 모듈 `files.answers`; `explanation` |
| 기존 `FC숫자` 카드 ID | 현재 편집 구조의 `files.lesson`; `learning_content` |

대상 비교는 기존 `local()`이 경계·존재·앵커를 확인하고 반환한 resolved path를 사용한다.
같은 파일을 가리키는 `./`·percent encoding은 허용한다. 단순 문자열 비교로 정상 입력을 거부하지 않는다.
문제·실습의 pointer 필수 여부도 실제 편집 역할로 판정한다. 동등한 경로 표기로 바꾸어
pointer를 생략하거나 다른 문제를 가리키는 fragment를 사용하는 경우에도 기존 pointer 검사를 수행한다.
블록의 `lessonAnchor` 또는 `fragment`가 있으면 검토 자산의 유효 fragment와 같아야 한다.
레거시 블록의 null fragment는 보존한다. 문서에 없는 새 앵커나 편집 ID를 만들지 않는다.

역할/파일/kind 불일치는 `ASSET_ROLE_TARGET_MISMATCH`, 블록 앵커 불일치는
`CONTENT_BLOCK_ANCHOR_MISMATCH`로 거부한다. 기존 source·JSON pointer·답안 본문·권리·온톨로지 검사를 재사용한다.
특수 보조 자산·실행 기록·공유 사례·C01 조사 사례를 위의 핵심 ID 역할로 임의 분류하지 않는다.
현재 844행 중 본문17·블록231·문제166·실습34·해설200·카드100의 748행에 역할 연결을 적용한다.
나머지 보조 자산96행의 기존 경로·권리·출처 검사는 그대로 수행한다.

## 검증과 경계

원시 결과는 `evidence/asset-target-bindings/`에 둔다. before/after probes는 같은 6종 변조와
정식 엔진·입력 안정성 결과를 별도로 기록한다. 정식 스키마 통과만으로 파일 역할 정합성을 대신하지 않는다.
회귀는 기존 정상 콘텐츠, 변조, 누락, kind 변경, 다른 모듈 파일, 상대/인코딩 경로와 블록 URL fragment를 포함한다.
콘텐츠 예제·shell·SQL·제품·브라우저·앱/API/운영 DB는 실행하거나 연결하지 않는다.

기존 201개 draft 파일과 편집 ID를 보존한다. 권리 UNKNOWN·공개 HOLD·publishable=false와
전문가/권리 미승인 상태를 유지한다. 미캡처 출처 7행은 NOT_RUN/HOLD로 남는다.
이 규칙은 현행 편집 구조의 정합성 규칙이며 승인된 런타임 DTO나 권리·전문가 승인이 아니다.
원격 CI는 실제 run/job/runner/steps를 관찰한 결과만 기록하며 로컬 PASS를 원격 PASS로 바꾸지 않는다.
