# 결합 입력의 전체 원문 바이트 대조 — 별도 후속 기록

2026-10-25 Asia/Seoul · parent PR #120 `9bffb93e01da87d8b03f3b8214a326d32afa092a`

**기존 결합 검토에서 NOT_PROVIDED였던 전체 HTML·과거 Git 원본 바이트를 이번 실행에 직접 제공해 대조했다.** [새 결과](raw-result.json) · [입력 해시/보존 영수증](receipt.json). 최초 [summary](../local-results/summary.json)와 원래 검토서의 당시 NOT_PROVIDED/NOT_RUN 기록은 수정하지 않는다.

## 고정 입력과 실제 결과

| 입력 | 동일성 확인 | 이번 직접 대조 |
| --- | --- | --- |
| 통합 교재 HTML v47 | 10,827,948바이트; SHA-256 `dee7c40b6e467103de6152ad33a4e63eeb55e21eb625fb0199dddf990bc79c47` | 기존224 + 추가 캡처11 = 선택 값235개 모두 같은 JSON pointer/값 |
| 과거 catalogue 정의 원형 | Git blob `39991e71476f53247f6335194806c80c72c50789` | 17개 정의 원형·판·범위 PASS |
| 과거 검토표 원형 | Git blob `c6ac9e7f41e684b295d310ed105862ddc4ad788b` | 17개 subject/humanReview/canonicalApproval/worksheetStatus PASS |

교재는 원래 파일의 현재 version47을 가져와 기존 고정 SHA-256과 먼저 비교했다. 과거 두 JSON은 catalogue에 기록된 정확한 Git blob SHA로 조회했다. 다른 최신 원고를 같은 원본으로 대체하지 않았다. HTML/script·SQL·셸 예제를 실행하지 않았으며, JSON script 요소의 텍스트를 데이터로만 파싱했다. 원본 바이트를 새로 저장소에 복제하거나 현재 ontology 경로로 복원하지 않았다.

## 결합 입력에서의 실행

기존 compatibility 검사기의 `inspect_inputs`/`verify_record`로 원본 #118의 검토 필요166파일과 두 후속 원형 집합을 검증했다. 별도 임시 디렉터리에 그166파일을 복사한 뒤, 고정 #116 `4a318997ec755196e2559e8ae6bc1ed1195d39ee`의 후속22파일을 겹쳤다. #118 고정 H는 `6d436e3ad66e4688994bd555a11539530c5c7296`이다.

이 결합 view에서 원형 `scripts/four_package_source_chain.py`를 실행하고 `--handbook`, `--catalog-drafts`, `--catalog-worksheet` 세 옵션으로 위 원본을 모두 제공했다. CLI는 먼저 네 패키지 구조 검토를 수행하고 원문 체인을 검증한다. 원래 5패키지 자료를 포함한 같은 결합 view이며, 새 콘텐츠를 작성하거나 기존 입력 핀을 갱신하지 않았다.

실제 출력은 `handbook=PASS_235_SELECTED_VALUES`, `catalogDrafts=PASS_17_RECORDS`, `catalogWorksheet=PASS_17_RECORDS`다. 교재20정의의52참조→고유39근거, 추가 캡처11개, catalogue17정의/subject binding도 PASS다. 추가11개는 근거 엔티티의 원래 캡처이며 5패키지 엔티티196개에 새로 합산하지 않는다.

검사 후 원본 HTML/JSON 세 파일의 SHA-256이 실행 전과 같음을 확인했고, `inspect_inputs`도 다시 PASS했다. 이 후속은 검사기·schema·원고·관계·권리·118/126핀·기존 결과/Workflow를 변경하지 않는다. 기존 124/76/98/8회귀와11문서·32변형 결과를 이번 원문 실행 횟수와 더해 세지 않으며, 전체 회귀/제품/브라우저/SHACL/RDF를 재실행한 것으로 표시하지 않는다.

## 원격 검사 및 승인 경계

부모 HEAD의10개 check run에는 주석이 등록돼 있다. [이번 관찰](check-run-observation.json)에 check run/주석 수를 기록했다. 주석 본문 endpoint가 현재 연결에서 지원되지 않아 구체적인 시작 차단 원인은 UNDETERMINED다. 기존 runner_id=0·steps=[] 관찰을 권한·결제 문제라고 추정하지 않는다. 새 후속 HEAD의 run/job/실제 단계는 PR 본문에서 별도 관찰한다. 수동 CI 재실행·runner/결제/필수 검사 설정 변경은 없다.

원본의 바이트 동일성과 선택 값 일치를 확인한 결과이며, 정의의 의미 충분성·최신 공식 기준·권리·사람 심사를 승인한 결과가 아니다. canonical/학습 evidence 쓰기0·semanticApprovals0·rightsStatus=UNKNOWN·expertApproval/publicationDecision=HOLD·publishable=false다. main/선행 Draft 병합·운영 DB 반영·배포/공개 없이 원격 VALIDATION_HOLD를 유지한다.
