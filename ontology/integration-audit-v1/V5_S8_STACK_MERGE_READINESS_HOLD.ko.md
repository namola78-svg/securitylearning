# V5-S8 — PR #180~#189 누적 통합 준비도 감사

2026-10-30 · **읽기 전용 / Draft / main 병합 HOLD**

## 실제 GitHub 검증 결과

2026-10-30 KST에 `namola78-svg/securitylearning`의 실제 Draft PR metadata와 `compare_commits`를 독립 조회했다. 상위 소스 보존 기준은 #179 HEAD `067d2767183327c0be248a319a5adb6dbe5bd658`, 종단은 검증된 #189 HEAD `9d87e62d0fe34930c0831962e25e153299e2c835`다.

| 단계 | PR / HEAD | 앞선 부모를 기준으로 한 커밋 | 실제 변경 파일 |
|---|---|---:|---:|
| S1 | #180 / `a652e41e` | 6 | 6 |
| S2 | #181 / `81eea4a7` | 8 | 8 |
| S3 | #182 / `de0e2b83` | 9 | 9 |
| S4 | #185 / `1c6f84f5` | 4 | 4 |
| S6 | #187 / `cb18053e` | 4 | 4 |
| S7 | #189 / `9d87e62d` | 4 | 4 |

여섯 연속 부모-HEAD 관계가 각각 `ahead`, `behind=0`으로 관찰되었으며 **35개 커밋, 34개 고유 변경 경로**다. 단계별 총 변경 경로 발생 횟수는 35회지만 S6의 `scripts/verify_v5_s6_successor_integrations.py`를 S7에서 재수정하므로 고유 파일은 34개다.

이 #179→#189 구간의 `content/` 변경은 0개다. 1,179/1,080 역사적 manifest를 재고정하거나 이전 S1/S2/S3/S4/S6/S7 근거 manifest를 덮어쓰는 파일도 없다. 9개 원래 #170 포터빌리티 소스와 3개 비-V5 분기 계보는 이전에 분리 감사했다. **35개 커밋 전체를 한 HEAD에서 모든 회귀검사로 다시 검증했다고 주장하지 않는다.**

## 정확한 검증 증거 경계

- **S2 Windows PS21:** #181 HEAD에서 108개 범위 테스트 PASS.
- **S2 Docker PS22:** 같은 #181 HEAD에서 Linux 132개 범위 PASS.
- **S4 Windows PS26:** #185 HEAD에서 계약 14개와 역사적 manifest 계보 감사 PASS.
- **역사적 원본 PS27:** 별도 Docker fixture에서 과거 Seven 18/18 + Six 21/21 PASS, 현대 소스 PASS 아님.
- **S7 Windows PS30 + Linux Docker PS31:** 동일 #189 HEAD에서 각각 S7 14 + S6 16 + S4 14 + S2 7 + S1 12 = 63개 범위 테스트 및 현대 Seven/Six Git/색인/스키마/링크 검증 PASS. Windows 출력은 그룹 PASS이며, 개별 수치 명시는 Docker 로그에서 확인됨.
- **레거시 현대 트리 FAIL/HOLD:** 과거 해시를 현재 후속 파일에 강제하는 이전 Seven/Six 검증기는 2 ERROR씩 유지. 현대용 S6/S7 별도 게이트를 레거시 검증기의 성공으로 교체하지 않는다.
- **GitHub Actions:** 사용 한도 초과로 원격 CI NOT_RUN/HOLD. 결제나 원격 workflow를 임의 시작하지 않는다.

## main 병합은 별개 목표

2026-10-30 관찰된 `main` HEAD는 `3d8985622cd61150a8f735eef23e7a58a9a49a4c`. GitHub Compare에서 #189는 이 commit보다 **169개 커밋 앞서 있고, 변경 파일 목록이 조회 제한인 300개에 도달**했다. 단순한 34-file S1~S7 델타를 `main`에 곧장 적용하는 것으로 오해하지 않는다. 300개 이상의 전체 파일 차이는 GitHub Compare의 반환만으로 완전하다고 단정하지 않는다.

이 정도 계보 차이가 존재하기 때문에 안전한 병합은 다음 중 어느 하나도 아직 확보되지 않았다: 전체 상위 #179 의존 원본/콘텐츠 권리 평가, main 대상 충돌·변경 전체 감사, main 기준 prod 빌드/배포 구성 검증, 원격 CI, 권리/공개/운영 승인.

**결론: S1~S7의 국소 기능·소스 포터빌리티 범위는 검증됐으나, main 병합 승인 및 배포 결정은 `HOLD`.** GitHub PR의 `mergeable=true`만으로 미검증 상위 계보를 병합할 근거는 없다.

## 신규 감사 계약

`v5-s8-stack-readiness.json`은 6개 HEAD 및 단계별 실제 Git diff 경로, 그 합집합 34개, 35커밋, 이전 6개 manifest Git Blob, main의 고정 조회 snapshot, 검증 근거와 병합 HOLD를 고정한다.

`scripts/verify_v5_s8_stack_readiness.py`는 읽기 전용으로 Git commit 객체와 각 부모 관계·정확한 변경 경로 및 개수를 대조하고, 이전 6개 manifest 바이트와 역사적 Seven/Six 파일 핀이 변하지 않았는지 확인한다. README/문서/계약/테스트 **4개 새 파일** 외 변경을 거부한다. 새 `test_v5_s8_stack_readiness.py`의 17개 회귀는 단계 HEAD·파일 경로·원본 개수·권리 승격·CI 성공 허위 표기 등의 변조를 거부한다.

성공 상태 `PASS_SCOPED_V5_S8_STACK_INVENTORY_MERGE_HOLD`는 **병합 가능한 제품임을 나타내지 않는다**. 정식 통합에는 독립적으로 `main` 대비 전체 상위 계보와 보안·권리/공개 경계를 검토하고 병합 후보 HEAD에서 검증해야 한다. 2026-10-30 시점 이 S8 새 HEAD 자체의 Windows/Docker 실행은 `NOT_RUN`이다.

**영구 보존 조건:** 권리 `UNKNOWN`, Canonical Authority `HOLD`, 공개/배포 `HOLD`, `publishable=false`; 원본 `content/`, 과거 1,179/1,080 manifest, 기존 SQL/Seven validator, GitHub Actions 설정, DB 및 Learner Evidence 쓰기 금지.
