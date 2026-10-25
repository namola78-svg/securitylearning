# PR #116 · #118 결합 호환성 추가 검토 후보

2026-10-25 Asia/Seoul · 새 검토 프로필 · 원래 PR #118 기준/결과 수정 없음

**결론: 편집 콘텐츠·검토표·정식 스키마는 별도 결합 프로필에서 함께 검사할 수 있다. 그러나 #116 후속 파일을 기존 경로에 덮어쓴 입력은 #118의 고정 해시 계약과 호환되지 않는다.** 이 후보는 그 실패를 유지하고, 원본 #118 검사와 새 결합 입력 검사를 다른 임시 디렉터리·프로세스·결과로 분리한다. 로컬 검토 PASS와 원격 `VALIDATION_HOLD`는 별개다.

## 고정한 입력과 시점 차이

| 입력 | 고정 commit | 의미 |
| --- | --- | --- |
| 공통 기준 B | `afa02a548ebee6d64a773979d2fe3d50bec6061b` | #118의 원래 고정 base |
| 요청 시점 #116 R | `6b812ebdbf06aae3fc9e3fce83417ef30d0893af` | B 대비 1커밋·13경로: 9추가/4수정 |
| 최초 #118 E | `e1a6205a4c2266878d983372c23e21c377aaa095` | B 대비 51추가·수정/삭제0 |
| 이번 #118 고정 H | `6d436e3ad66e4688994bd555a11539530c5c7296` | B 대비 73추가·수정/삭제0; 978개 blob |
| 이번 #116 고정 U | `4a318997ec755196e2559e8ae6bc1ed1195d39ee` | B 대비 2커밋·22경로; R 이후 원문 근거 연결 추가 |

[요청 시점 13경로 비교](https://github.com/namola78-svg/securitylearning/compare/afa02a548ebee6d64a773979d2fe3d50bec6061b...6b812ebdbf06aae3fc9e3fce83417ef30d0893af) · [현재 고정 #116 비교](https://github.com/namola78-svg/securitylearning/compare/afa02a548ebee6d64a773979d2fe3d50bec6061b...4a318997ec755196e2559e8ae6bc1ed1195d39ee) · [경로별 세 commit blob 대조](comparison.json).

최초 E의 51추가와 R의 13변경 경로 교집합은 0이다. 하지만 현재 H에는 R의 schema 검사기·schema 회귀·29건 handoff 3파일이 이미 같은 blob으로 들어와 있다. 이 작업을 다시 구현하지 않았다. U의 22변경 중 H와 같은 파일3개, 서로 다른 기존 파일4개, 없는 파일15개다. 4개 차이는 README·독립 workflow·온톨로지 검사기·그 회귀다. 정식 package schema와 6개 dependency wheel lock은 변하지 않았다.

## 실제 비호환 지점

R 또는 U를 H 위에 직접 겹치면 기존 #118의 두 manifest에서 **각각 같은 2개 입력**이 바뀐다.

1. `content/reviews/four-package-ontology-20261025/README.ko.md`
2. `scripts/four_package_ontology_review.py`

기존 118핀 확장 검사기는 `EXTENSION_INPUT_CHANGED`, 후속 126핀 검사기는 `FOLLOWUP_INPUT_CHANGED`로 실패했다. 첫 관측 오류는 README 경로다. [두 manifest의 전체 불일치 대조](transport-differences.json)에 검사기 차이도 기록했다. 해시를 재고정하거나 위 오류를 기존 PASS로 바꾸지 않는다. 이것은 콘텐츠 오류가 확인됐다는 뜻이 아니라 고정 검토 입력의 변경을 정상 차단한 결과다.

## 추가 후보의 구성

- H의 파일은 같은 경로·바이트로 유지한다. 기존 118/126핀, 과거 validation/receipt/README/workflow를 덮어쓰지 않는다.
- R의 13개 파일과 U의 22개 파일을 이 디렉터리의 `upstream/requested` 및 `upstream/current`에 각각 원형 blob으로 보관한다. 중첩 `.github` 파일은 원본 비교 자료이며 GitHub가 실행하는 workflow 경로가 아니다.
- [새 입력 manifest](inputs.json)는 기존 166개 검토 필요 파일과 두 원형 변경 집합의 Git blob SHA·SHA-256을 별도로 고정한다. 새 runner는 manifest 자체 digest도 고정하며 누락·교체·경로 탈출·symlink를 거부한다.
- [새 runner](../../../scripts/pr116_pr118_compatibility.py)는 원본 H 검사 후, 매번 별도 임시 복사본에 R 또는 U를 겹친다. 원본 입력을 수정하지 않는다. 두 결합 입력에서 기존 #118 전용 검사 실패를 확인한 다음 **새 프로필**로 5패키지 그래프·양쪽 검토표·정식 schema를 대조한다.
- [독립 workflow](../../../.github/workflows/pr116-pr118-compatibility.yml)를 추가한다. 기존 workflow 수정0; CPython3.12·기존 wheel hash lock·contents:read·5분 timeout·자격증명 비보존 checkout을 사용한다. 기존 필수 검사/runner/결제 설정을 바꾸지 않는다.

## 이번 실제 로컬 실행 — 과거 결과와 분리

[새 실행 summary](local-results/summary.json) 및 같은 폴더의 stdout/stderr는 이번 실행이다. 원래 #118과 #116 안의 과거 PASS/NOT_RUN 기록은 그대로다. 아래 세 행은 서로 다른 입력의 재현이며 테스트 횟수를 더해 고유 테스트 수나 콘텐츠 완성률로 표시하지 않는다.

| 새 실행 입력 | unittest | 정식 schema | 독립 오류 변형 | 구분 |
| --- | ---: | ---: | ---: | --- |
| 원본 H의 기존 검사 | 124/124 PASS, skip0 | 11문서 PASS | 32건 거부 | 기존 #118 프로필 재현 |
| H + 요청한 R 13파일 | 76/76 PASS, skip0 | 11문서 PASS | 32건 거부 | 새 결합 프로필; 기존 #118 고정 입력 검사 2개는 예상 실패 |
| H + 현재 U 22파일 | 98/98 PASS, skip0 | 11문서 PASS | 32건 거부 | 새 결합 프로필; 기존 #118 고정 입력 검사 2개는 예상 실패 |
| 추가 후보 입력 경계 회귀 | 8/8 PASS, skip0 | 해당 없음 | 해당 없음 | 원본 기록/후속 검사기 교체, 누락, source head 변경, symlink, 경로 탈출, 출력 중첩 차단 |

R 76개는 최신 four review49 + schema8 + 보존 ontology19다. U 98개는 여기에 source-chain22를 더한 동일 입력의 실행이다. H 124개는 기존 후속10 + schema8 + extension18 + four review47 + bridge22 + ontology19다. 각 원래 suite의 출력도 보존했다.

두 결합 프로필 모두 5패키지 **196엔티티·607내부 관계·16개념**과 7개 과정 탐색/14원고 연결을 확인했다. 검토표는 기존29건과 신규4맥락 후보를 각자의 원형 정의·판·범위·지원 학습 자료와 결정적으로 렌더링해 대조했다. 33개의 승인 관계로 합치지 않는다. #116의 강화된 render_handoff와 #118이 추출한 renderer도 같은 결과다.

정식 Draft202012 엔진은 네 package/practice8 + 신규 package/practice2 + V5현황1을 검사한다. 기존 lock의 6개 의존성을 `--only-binary=:all: --require-hashes`로 설치했으며 외부 schema retrieval을 차단한다. 승인/권리/canonical/공식 매핑 변형32건은 모두 거부됐다.

현재 U의 source-chain 검사는 교재20개 정의의 52참조→고유39근거, 추가 캡처11개, catalogue17개 정의/subject binding을 저장된 값으로 확인했다. 이번 실행에는 전체 HTML/과거 Git blob 원본 바이트를 새로 제공하지 않았다. 따라서 `rawSourceChecks=NOT_PROVIDED`를 유지하며 U의 과거 원본 대조 PASS를 이번 결과로 옮기지 않는다.

Workflow YAML9개(원본6·새1·원형 후속2)의 로컬 파싱/구조를 확인했다. [정적 결과](workflow-static.json)는 실제 Actions 실행이나 GitHub expression 검증 완료를 뜻하지 않는다.

재현:

```bash
python -m pip install --disable-pip-version-check --only-binary=:all: --require-hashes -r content/validation/schema-engine-linux-cp312.lock
python -m unittest discover -s tests -p 'test_pr116_pr118_compatibility.py' -v
python scripts/pr116_pr118_compatibility.py --output compatibility-results
```

## 원격 관찰과 유지할 경계

고정 H의 5run/10job, 고정 U의 3run/9job을 GitHub raw jobs 응답으로 다시 확인했다. 전부 서비스 결론 FAILURE지만 `runner_id=0`, `steps=[]`다. checkout/설치/검사가 실행되지 않아 **실제 검사 NOT_RUN, 원격 VALIDATION_HOLD**다. 구체적인 시작 차단 원인은 단정하지 않는다. [H 관찰](remote-observation/pr118.json) · [U 관찰](remote-observation/pr116.json). 이 문서 작성 시 새 후보의 원격 실행은 아직 NOT_RUN이며 PR 생성 후 상태는 PR 본문에 별도 관찰한다.

SQL/셸 교육 예제·실제 파일 권한 시험·브라우저/제품 E2E·전체 콘텐츠 회귀·SHACL/RDF·운영 DB/학습자 시험은 이번 새 실행에서 NOT_RUN이다. 과거 71문서나 282-triple 결과를 이번 재검증으로 표시하지 않는다.

원고·문항·정답·해설·편집 ID·607내부 관계·기존29후보/4맥락 후보·권리 정보는 그대로다. canonical 자동 승인/ID 부여0, canonical/학습 evidence 쓰기0, officialMappings=[], 사람 검토자/판정=null, 관계 PROPOSED, 권리 UNKNOWN·전문가/공식 매핑/권리 확인/공개 HOLD·publishable=false다. main/선행 Draft 병합, 운영 DB 반영, 배포/콘텐츠 공개, 수동 CI 재실행은 하지 않았다.
