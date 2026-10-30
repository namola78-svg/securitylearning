# V5-S14 — 역사적 입력 레인과 현대 Successor 레인의 독립 CI 증거 계약

2026-10-30 · **읽기 전용 재검증 / GitHub Actions 및 실제 테스트 자동 실행 없음 / main 병합 HOLD**

## 설계 목적

기존 `scheduling-navigation-integration.yml`, `seven-package-companions.yml`, `six-package-sql-integration.yml`은 모든 PR을 검사할 수 있고, 현대 체크아웃에서도 원래 역사적 `inputs.json`을 강제한다. 이때 이미 Windows/Docker에서 Seven 테스트 18개 중 2 ERROR, Six 테스트 21개 중 2 ERROR가 나왔다. PS27은 원본 입력을 별도 fixture로 복원해 18/18+21/21 PASS했고, PS30/31은 별도 현대 소스에서 63개 테스트 및 현대 통합 게이트를 PASS했다. **둘은 서로 다른 실행 계약**이므로 결과를 합쳐 기존 `validate()`의 PASS 또는 GitHub Actions CI 성공이라고 말할 수 없다.

S14는 신규 실행형 workflow를 추가하지 않는다. 사용자가 Windows에서 보유한 **기존 로컬 검증 증거를 각 레인별로 검증하고 결합하는 증거 게이트**만 추가한다.

## 세 독립 증거 보고서

| 레인 | 기존 실행 | 고정 HEAD | 증거 기준 |
|---|---|---|---|
| Historical input fixture | PS27 (Linux Docker) | PR #185 `1c6f84f51cd5cb8824fdec9338a34c4619191dfc` | Seven 18/18, Six 21/21, 원본 1,179 고유 입력 복원 |
| Modern Windows | PS30 | PR #189 `9d87e62d0fe34930c0831962e25e153299e2c835` | S7/S6/S4/S2/S1 63개 + 현대 생성물·권리 게이트 |
| Modern Linux Docker | PS31 | 같은 PR #189 | 63개 + 현대 게이트, 고정 Docker 이미지·네트워크 차단·원본 읽기 전용 |

**정확한 재현 한계:** PS27 fixture는 1,179개 고정 역사적 입력 바이트를 복원하지만, manifest에 포함되지 않은 테스트/검증기/보조 파일은 당시 #185 체크아웃을 사용한다. 따라서 “완전한 과거 커밋 전체를 빌드했다”고 주장하지 않는다. 현재 체크아웃에 역사적 해시를 강제하는 원형 Seven/Six validator의 실패 이력 2+2 ERROR도 HOLD로 보존한다.

## S14 새로운 증거 검사

`scripts/verify_v5_s14_dual_lane_evidence.py`는 다음을 검증한다.

1. 현재 PR이 #196 HEAD의 후손인지, 정확히 4개 신규 파일만 추가됐는지, 이전 콘텐츠·워크플로·원형 validator가 바뀌지 않았는지.
2. PS27 `host-summary.json` 원본을 읽어 PR #185 HEAD, 그룹 이름/개수/exit 0, Seven 18/Six 21, 실제 테스트 로그 바이트 SHA-256 및 `OK` 판정, 역사적 fixture 보고서의 SHA-256/1179·1080 항목과 `UNPINNED` 보조 파일 한계를 확인.
3. PS30 `summary.json`의 PR #189 HEAD와 5개 그룹의 63개 검사, 각 테스트 로그 해시, 현재 `v5-s7-modern-evaluation.json`의 정확한 현대 Successor 게이트 상태를 확인.
4. PS31 Docker 호스트 `host-summary.json`의 HEAD와 이미지 ID를 확인하고, 호스트 마운트의 `docker-evidence/summary.json`, 그룹 로그 SHA-256 5개와 게이트 로그·JSON, `networkDisabled=true`, `sourceReadOnly=true`를 확인.
5. 어느 하나라도 파일 누락, 인위적 PASS, 로그 변조, 잘못된 HEAD, 보조 파일의 권한 승격, 원본/현대 레인 혼합이면 **HOLD**, 출력 보고서는 Git Checkout 바깥의 새 파일 경로에만 저장.

로컬 `--ps27`, `--ps30`, `--ps31`은 별도 감사 JSON 파일 *경로*를 전달한다. 사용자 Windows PC에서 이전 PS27/PS30/PS31의 저장 폴더가 다르면 이 경로만 수정한다. 이 감사는 원래 시험을 재실행하거나 Docker 컨테이너를 실행하지 않는다.

## 왜 이 결과가 GitHub CI 합격이 아닌가

S14 결과 `PASS_SCOPED_V5_S14_TWO_INDEPENDENT_CI_LANES_EVIDENCE_VERIFIED_MERGE_HOLD`는 과거 실행의 로그·해시·고정 HEAD를 재검사한 결과다. 새로운 PR #197의 모든 기능에 대한 테스트가 아니며, 원격 GitHub Actions 자체가 성공했다는 뜻도 아니다. 고정 HEAD를 다른 시점에 재현한 로컬 증거를 일관되게 보존·검증하는 이행 단계다.

향후 별도로 (1) 역사적 fixture 실행을 **원래 manifest 바이트 + 명시한 harness 출처**에 대해 재현 가능한 스크립트로 만들고, (2) 현대 출처·스키마·Markdown·권리 게이트를 새로운 고정 HEAD에서 실행하며, (3) 두 상태와 플랫폼 구분을 GitHub CI에 적용하되 **workflow 비용·권한/트리거/공급망 검토 및 사용자 승인 후에만** 변경할 수 있다.

특히 기존 PR 경로 무필터 3개, `actions/checkout@v4` 두 곳의 SHA 미고정, GitHub Actions quota 소진, 콘텐츠 996개에 대한 권리 확인 미완료는 모두 HOLD 상태다. main merge/배포/공개, Canonical Authority/Evidence 쓰기는 별도 승인 전 금지.

## 변경 범위

이 문서, `v5-s14-dual-lane-evidence.json`의 엄격한 출처 계약, 읽기 전용 증거 감사기, 부정 회귀검사 18개만 추가. 기존 `content/`, `.github/workflows/`, 과거 pins, 현대 source/validator는 변경하지 않는다. 신규 HEAD의 Windows/Docker 실제 실행은 아직 `NOT_RUN`.
