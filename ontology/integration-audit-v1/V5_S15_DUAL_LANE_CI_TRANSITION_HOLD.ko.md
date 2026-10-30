# SecurityLearning V5-S15 — 두 검증 레인을 분리하는 CI 전환 계약 (실행·병합 HOLD)

작성 기준 2026-10-30 KST · **설계 전용 / 실제 Actions YAML 0개 변경 / 원격 CI·운영 변경 없음**

## 1. 검증된 전제

고정 기준은 PR #197 HEAD `e7968dc7630e6245a1c2db5222c4b201e7558222`. 사용자가 실행한 Windows PS38은 S14 18개 계약 테스트 및 **기존 PS27·PS30·PS31 증거 로그의 SHA-256/고정 HEAD/보고서 무결성**을 통과했다. 이 결과로 새로운 커밋의 레거시 검증기 또는 GitHub Actions 실행이 성공했다고 주장하지 않는다.

- 역사적 fixture 레인: PR #185 `1c6f84f51cd5cb8824fdec9338a34c4619191dfc`, PS27, Seven 18/18 + Six 21/21. 원본 manifest의 바이트를 격리 복원하지만 일부 실행 Harness가 PR #185이므로 **전체 과거 커밋 재생이 아님**.
- 현대 Successor 레인: PR #189 `9d87e62d0fe34930c0831962e25e153299e2c835`, PS30 Windows와 PS31 Docker Linux 각각 63건의 범위 제한 회귀 및 현대 생성 결과 검증 성공.
- 현재 현대 소스 트리에서 원본 레거시 Seven/Six 유효성 검사를 직접 실행했을 때의 2+2 오류는 별도 HOLD로 유지한다.

## 2. CI 레인별 실행 계약

| 구분 | 역사적 입력 격리 레인 | 현대 Successor 레인 |
|---|---|---|
| 실행 입력 | 고정 Seven 1,179 / Six 1,080개의 과거 원본 Blob과 명시된 Harness | 현재 후보 HEAD의 변경된 소스와 원본 계약, 스키마·마크다운·링크 |
| 격리 | 임시 작업 디렉터리, 원본 Git 바이트 불변, 외부 시스템 쓰기 금지 | 고정 후보 SHA 읽기 전용 체크아웃, 검증기 출력은 외부 임시 경로 |
| 실행 엔트리 | **아직 이식 가능한 CI 실행기 미구현**; 기존 PS27 재현 절차부터 코드화 필요 | `scripts/verify_v5_s6_successor_integrations.py --repo <checkout> --out <outside>` 후보 |
| 검증 그룹 | Seven 18, Six 21 (39건) | S7 14·S6 16·S4 14·S2 7·S1 12 (총 63건/플랫폼) |
| 출력 | 고정 입력 SHA, Harness 출처 HEAD, 테스트 로그 SHA-256, 종료 코드, 격리 선언 | 후보 HEAD, 테스트 로그 및 생성 결과 JSON SHA-256, 종료 코드 |
| 실패 시 | 레인 HOLD; 다른 레인 성공으로 대체 금지 | 레인 HOLD; 역사적 fixture 성공으로 대체 금지 |
| 공개·권한 | rights UNKNOWN, Canonical·Publication HOLD | 동일 |

역사적 레인의 **실행기 이식이 미완료**이므로 지금 이 문서만으로 새로운 CI workflow를 안전하게 구동할 수는 없다. 먼저 PS27의 임시 fixture 준비·원본 고정 검증·39개 테스트·증거 보존을 **최신 환경에서 결정론적으로 재현**해야 한다. 현대 레인도 실제 새 HEAD에서 테스트를 재실행해 과거 PS30/PS31 성공을 현재 실행 성공과 구분해야 한다.

## 3. 두 레인의 증거 조합

두 레인은 **서로 다른 목적의 검증**으로 유지한다. 과거 입력 소스 HEAD가 구형인 것은 허용하되 반드시 표시하며, 현대 실행의 후보 HEAD와 로그가 서로 정확히 일치해야 한다. 레인 누락, 실패, SHA mismatch, 보고서 상태 오염, 역사적 Harness 출처 누락 시 최종 상태는 HOLD다.

S15는 실제 증거를 실행하거나 새 CI를 동작시키는 게 아니라, 향후 집계기의 조건을 모사하는 `simulate_proposed_aggregation()`을 제공한다. 합성 입력의 모든 필드가 일치해도 결과는 **`DESIGN_SIMULATION_ONLY`**이며 절대 `CI_PASS` 또는 `MERGE_READY`로 승격하지 않는다. S14는 기존 로컬 증거 재검증이며, S15는 **미래 CI 전환 설계**이므로 둘의 성과도 별도로 취급한다.

## 4. 기존 무필터 Actions 워크플로 3개: 변경 보류

- `.github/workflows/scheduling-navigation-integration.yml` (Git Blob `0b80bd0c22d8adccd52c5aac334468dd0173c246`)
- `.github/workflows/seven-package-companions.yml` (Git Blob `4afb8408d6c267f39896cccb116ab68569f31500`)
- `.github/workflows/six-package-sql-integration.yml` (Git Blob `df5a9565a3ea2a26d24effeaa099161f461e8809`)

세 파일은 현재 `on: pull_request`에 `paths` 필터가 없고, 명시적 `permissions: contents: read`을 사용한다. **기존 SHA를 고정한 상태에서 관찰**만 수행한다. 여기서 경로 필터를 추가하면 역사적 입력 1,230개의 루트·웹·테스트·온톨로지 의존성 일부를 놓칠 수 있으며, 필터만 추가해도 현대 트리의 레거시 유효성 오류는 해결되지 않는다.

수정 승인 전에 반드시 (1) 역사적 격리 Runner 구현·검증, (2) 새 후보 HEAD에서 현대 검증, (3) 두 레인 결과 HOLD 집계, (4) 직접·전이 파일 경로 및 Actions 실행 비용/권한·태그 공급망 검토를 끝내야 한다. `actions/checkout@v4`의 공식 태그 관찰 SHA `11d5960a326750d5838078e36cf38b85af677262`는 여전히 **호환성 NOT_RUN**인 후보이며 자동으로 고정 변경하지 않는다.

## 5. 신규 검증 파일과 판정

신규 Draft에 한해 4개 파일을 추가한다. JSON 계약은 과거·현대 레인의 입력, 예상 출력 필드, 미승인 권한을 고정한다. 읽기 전용 `verify_v5_s15_ci_lane_transition.py`는 PR #197의 원본 증거 기준 파일과 Actions YAML Git Blob을 검사하고, 원본 YAML/콘텐츠 변경 및 결과 승격을 차단한다. `test_v5_s15_ci_lane_transition.py`에는 계약·부정 회귀와 합성 레인 21개 테스트를 작성했다.

**S15 신규 HEAD의 Windows/Docker 실제 실행: NOT_RUN.** 기대 판정 `PASS_SCOPED_V5_S15_DUAL_LANE_CI_DESIGN_CONTRACT_MERGE_HOLD`는 CI 전환 계약의 무결성일 뿐 실제 CI를 실행하거나 통합/배포 승인하는 의미가 없다.

**최종 결정: 원본 콘텐츠 권리 UNKNOWN, Canonical·Publication HOLD, GitHub Actions 사용 한도 소진, 세 기존 워크플로 변경·main 병합·Vercel/Supabase 배포 HOLD.** 과거 출처·권한/Evidence·DB를 수정하지 않는다.
