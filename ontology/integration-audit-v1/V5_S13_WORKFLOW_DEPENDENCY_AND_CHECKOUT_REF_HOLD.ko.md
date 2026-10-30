# V5-S13 — PR 경로 필터 의존성 및 공식 Checkout v4 SHA 조사

**2026-10-30 KST · Source inventory only · 신규 Draft · Workflow 변경·실행·병합·배포 HOLD**

## 고정된 출처

- 검증된 기준 PR #195 HEAD: `ad63bb7320fbcb47bfa9cc4a4ce1d6b916a1695d` (PS36 Windows 17개 그룹 PASS 및 source+workflow 감사 PASS).
- 과거 `main` 기준: `3d8985622cd61150a8f735eef23e7a58a9a49a4c`.
- 원본 세 `inputs.json`의 실제 Git Blob SHA는 `v5-s13-workflow-dependency.json`에 각각 고정.
- 이 문서는 앞서 통과한 과거 fixture Seven 18/18 + Six 21/21과 현대 Successor-aware 검증을 혼동하지 않음.

## 세 무필터 워크플로의 실제 전이 의존성

실행되는 다음 Python 검증기들의 소스를 읽어 직접 import 연결 확인:

`scheduling_navigation_integration.py` → `seven_package_companion_integration.py` → `six_package_sql_integration.py` → `six_package_navigation.py`

각 레거시 검증기의 고정 입력 manifest에 기록된 경로를 **직접 비교**하면 다음과 같다.

| 기존 입력 manifest | 파일 개수 | 웹 파일 |
|---|---:|---:|
| Scheduling Navigation | 1,230 | 152 |
| Seven Package | 1,179 | 152 |
| Six Package SQL | 1,080 | 152 |

세 파일 집합은 `Six(1080) ⊆ Seven(1179) ⊆ Scheduling(1230)`이다. 모두 합쳐도 중복 제거된 고유 원본 입력 경로는 **1,230개**다. Scheduling의 분포는 `content/` 955, `web/` 152, `tests/` 36, `scripts/` 28, `ontology/` 13, `.github/` 17, 그 밖의 29개다. 마지막 29개에는 루트 정책 문서, `ci-evidence/`, `diagnostics/` 경로가 포함된다.

**주의:** 이는 역사적 바이트 입력 스냅샷의 닫힌 경로 집합으로, 실제 최신 런타임의 동적 파일 접근·모든 import 및 향후 추가 경로가 전수 증명됐다는 뜻이 아니다. 특히 현재 V5 successor 소스를 사용하는 현대 Checkout에서 원래 역사적 검증기를 직접 호출하면 이미 보고된 보존 해시 충돌이 재발할 수 있다. 파일 필터만 추가해도 해결되지 않는다.

따라서 당장 좁은 `pull_request.paths`를 새로 적용하지 않는다. **먼저 CI에서 역사적 fixture와 현대 successor 검증의 실행 분기를 분리**해야 하며, 이후 두 실행의 실제 직접·전이 파일 의존성을 기준으로 필터를 결정해야 한다.

## 동결 원본만을 대상으로 한 보수적 경로 후보

현 상태의 1,230개 고정 입력 파일을 포괄하는 *검토용* 접두사: `.github/workflows/`, `ci-evidence/`, `content/`, `diagnostics/`, `ontology/`, `scripts/`, `tests/`, `web/`. 또한 manifest의 기타 루트 파일 23개와 체크아웃 바이트 정책에 중요한 `.gitattributes`를 별도로 감시하는 방향이다.

이는 실제 YAML `paths:` 문법으로 구현·적용한 필터가 아니며, 과거 입력을 넓게 덮는다는 의미뿐이다. 실제 검증기 요구와 변경 추적 범위가 매우 넓어서 비용 절감 효과는 불확실하다. **안전하거나 완전한 필터라는 승인 불가.** Workflow 소스 변경 0.

## 공식 actions/checkout v4 참조

2026-10-30 GitHub 공식 API 읽기 전용 조회:

- <https://api.github.com/repos/actions/checkout/git/ref/tags/v4>
- 관찰된 `refs/tags/v4` 객체 유형 `commit`, 커밋 `11d5960a326750d5838078e36cf38b85af677262`.
- 해당 커밋의 작성 시각 `2026-07-16T19:43:47Z`; 설명 `backport fixes to releases-v4 (#2524)`. 공식 `action.yml` 파일 확인.
- 기존 `c02-navigation-overlay.yml`의 두 `actions/checkout@v4` 호출을 같은 정확한 SHA로 고정하는 제안은 **후보만 확인**됐다.

이것은 현재 tag 포인터의 GitHub 관찰이다. `v4`는 움직일 수 있는 태그이고, SHA 자체만 고정 가능하다. 새 SHA의 해당 Securium 프로젝트에 대한 실제 동작, 인증/워크플로 입력, 공급망 무결성, 취약성 및 자동 실행 호환성은 **NOT_RUN / NOT_APPROVED**다. 원래 YAML은 변경하지 않았으며, 다른 메이저 버전으로 임의 업그레이드하지 않는다.

## 감사 계약과 남은 게이트

새 S13에는 (1) 동결 manifest / 원본 import 관계 / 공식 tag 관찰을 고정하는 JSON, (2) Git 객체 원본·포함관계·경로 커버리지·YAML source SHA를 직접 검증하는 읽기 전용 Python 감사기, (3) 16개 계약 및 부정 회귀, (4) 이 보고서 네 파일만 추가.

예상 성공 상태 `PASS_SCOPED_V5_S13_DEPENDENCY_AND_UPSTREAM_REF_AUDIT_MERGE_HOLD`는 출처 감사이지 **Actions를 실행하거나 브랜치에 병합할 수 있다는 허가가 아니다**. 특히 원격 체크아웃 태그를 로컬 감사기가 네트워크로 실시간 재조회하지 않는다는 한계가 있다.

**S13 신규 HEAD에서 Windows/Docker 실제 실행: NOT_RUN.**

**최종 결론:** Actions quota 소진, 3개 무필터 PR 워크플로, 현재 트리의 역사적 해시 충돌, 권리·콘텐츠 출처 미승인, Canonical Authority 및 publication HOLD 때문에 GitHub Actions 실행·자동 트리거 허용·워크플로 변경·main 병합·DB 쓰기·배포 모두 보류.
