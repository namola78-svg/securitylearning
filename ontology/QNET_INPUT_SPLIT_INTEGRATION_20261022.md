# Q-net 과거·현재 입력 분리 통합 후보

설계·구현일: 2026-10-22 (Asia/Seoul). 작성자 Codex AI. 사람 직접 전문가 승인 기록이 아니다.

## 문제와 통합 기준

PR #3의 현재 자료와 검증기 계열 PR #5 → #7 → #12 → #14는 네 경로의 서로 다른 snapshot을 보존한다. 네 경로를 한쪽 내용으로만 선택하면 최신 자료가 사라지거나 과거 검증 기준이 덮어써진다.

- 현재 자료 기준: PR #3 `55bcbeb9c6c790c9059344828e9d11d50d6020a6`.
- 보존 검증기 기준: PR #14 `e98264af192b398498ade9a240e0232414847e5a`.
- 과거 C12 Markdown 기준: `c56250b7d45c949d9a0194cbc68cb834a7f13c5f`, blob `a957097bdd5a34662a5dfd828ac77f2bcf29a5ab`.

후보는 PR #3의 현재 자료를 원래 경로에 유지하고 PR #14 검증기 계열을 함께 담는다. 기존 PR들은 재작성·재지정하지 않는다. 후보 commit은 두 기준 commit을 부모로 기록하며 실제 기존 PR 병합은 수행하지 않는다.

## 저장 위치와 실행 역할

| 입력 | 저장 위치 | 실행 역할 |
| --- | --- | --- |
| PR #3 현재 검토 자료 16개 | 기존 `ontology/` 경로 | 현재 자료의 실제 blob·참조·C01/C12 범위 검사 |
| 충돌한 과거 파일 4개 | `ontology/history/pr14/ontology/` | 원래 경로와 basename을 보존한 과거 입력 |
| 과거 Markdown 1개 | 고정 commit의 별도 checkout | C12 구조화 기록의 전사·이력 비교 |
| 검증 계약·fixture·기존 코드/테스트 | PR #14와 동일 바이트 | 과거와 현재 각각의 검증 기준 |

네 과거 파일은 C12 근거 JSON/Markdown과 개정안 JSON/Markdown이다. JSON 두 개의 과거 blob은 각각 `4a5cf9224c8d1d2b2b268473d04efefab700f8fd`, `995bd341227f8085f5abafc5e647b427ad34dc98`이다. 현재 JSON은 `b8c25f379a0b6613ab6421d3752db201ac7b206c`, `39991e71476f53247f6335194806c80c72c50789`이다. 전체 16+4 경로와 blob은 `qnet-input-layout-v1.json`에 고정한다. 검사 실행 중 후보 데이터로 예상 지문을 재생성하지 않는다.

## 기존 검증기를 수정하지 않는 실행 방식

`scripts/run_qnet_input_split.py`가 전체 입력 신원을 먼저 검사하고 임시 디렉터리에 세 작업공간을 만든다.

1. **historical**: 현재 검증 코드·계약·fixture·기존 테스트의 복사본에 네 과거 입력만 덮어씌운다. 덮어쓰기는 새 임시 복사본 안에서만 일어난다. 기존 CLI 기본 경로와 과거 snapshot 검사를 그대로 사용한다.
2. **current**: 검증한 현재 자료 16개만 복사한다. Python 코드는 들어가지 않으며 이 폴더에서 코드를 실행하지 않는다.
3. **prior**: 고정된 과거 Markdown 한 개만 복사한다.

과거 CLI 7개는 historical에서 실행한다. 같은 보존 코드의 현재 C11/C12 및 신규 C01/C12 gate 3개에는 current/prior를 명시적으로 전달한다. 기존 테스트 291개와 신규 기록·출력 보호 테스트 48개도 historical에서 별도로 실행한다. 검사기를 현재 값에 맞춰 완화하거나 승인 필드를 삭제한 뒤 과거 판으로 투영하지 않는다.

기존 CLI를 통합 checkout의 현재 JSON에 직접 실행하는 것은 과거 계약의 검증 경로가 아니다. 과거 전용 CLI 기본 경로를 바꾸지 않았으므로 최신 revision-3을 역사 revision-2로 묵인하지 않는다. 통합 후보에서는 아래 전용 진입점을 사용한다.

## 실행과 결과

Python 표준 라이브러리만 사용한다. 과거 Markdown checkout에는 위 c56250b commit의 `ontology/QNET_INFO_PROCESS_ENGINEER_REVISED_DRAFTS_20261020.md`가 필요하다.

```sh
python -m unittest discover -s tests_input_split -v
python scripts/run_qnet_input_split.py --prior-root /path/to/pinned-prior-checkout --report-dir /path/to/new-report-directory
```

보고서 디렉터리는 존재하지 않는 새 경로여야 한다. 입력·코드 보호 경로, 기존 파일, 심볼릭 링크, 기존 증거 덮어쓰기를 거부한다. 각 단계의 로그와 실제 현재 입력 결과, 전체 `input-split-result.json`을 기록한다. gate 실패나 테스트 수가 291/48과 다른 경우 전체 PASS를 기록하지 않는다. 원본 16+4+1 입력은 실행 전후 같은 blob이어야 한다.

로컬 Python 3.12.14에서 과거 CLI 7개·현재 gate 3개·기존 291개·신규 기록 48개가 모두 통과했다. 분리 전용 16개 회귀도 통과했다. 355는 기존/합성/실패 회귀를 포함한 전체 테스트 메서드 합계이며 의미 검증 수가 아니다. 원격 CI 결과는 후보 PR 설명에 실제 실행 링크와 함께 별도로 기록한다.

분리 전용 회귀는 현재/과거 치환, 모든 현재 JSON/Markdown 바이트 변조, 누락·중복·namespace 혼용, 잘못된 과거 Markdown, 입력 링크·경로 이탈, 보고서 보존, 선언된 승인 권한, 검사 실패의 후속 실행 중단, 성공 exit와 잘못된 테스트 수의 불일치를 탐지한다. subprocess를 모사한 테스트는 실행 순서·실패 처리를 확인하며 실제 기존 339개 실행과 구분한다.

## 코드·원본 보존과 범위

PR #14의 기존 Python 검증기·291개 테스트·신규 기록 48개 테스트·계약·fixture는 같은 바이트로 유지한다. PR #3의 현재 자료도 원래 경로에서 같은 바이트를 유지한다. PR #3 대비 공통 검증 코드 `integration_contract_validation.py`와 `ontology_validation.py` 두 개는 이미 PR #14에서 검증한 확장을 가져온다. 앱·DTO 스키마·의존성·lockfile·DB·운영 데이터·배포는 변경하지 않는다.

이 후보는 검증 실행의 입력 역할과 통합 충돌을 해결한다. 공식 출제범위의 의미 확정, 원문 열람 사실·사람 신원·권리 허락을 독립 검증하지 않는다. C01 부분 근거와 C12 구조화/과거 열람 구분, 미승인·`UNKNOWN/HOLD`, 개인 승인·canonical 승인·공식 매핑·재이용 허가 생성 0을 유지한다. PR 병합·학습 콘텐츠 공개·운영 변경은 수행하지 않는다.
