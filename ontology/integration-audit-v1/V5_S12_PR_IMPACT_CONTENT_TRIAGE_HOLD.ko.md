# V5-S12 — PR 이벤트 비용/검증 적합성 및 996개 콘텐츠 권리 검토 분류

2026-10-30 KST · **정적 출처 감사 후보 / GitHub Actions 실행·YAML 수정·원본 재고정 금지**

## 기준과 구분

- main 고정 스냅샷 `3d8985622cd61150a8f735eef23e7a58a9a49a4c`.
- 성공한 S11 PR #194 고정 HEAD `26bdee951e723ec97848423dcd9754318a14e7b1`.
- PS35 Windows: 원래 S10 18/18 + 신규 S11 17/17 + Git 워크플로 계보 감사 + Git clean PASS.
- main에 기존 workflow **2개**, 추가된 workflow **24개**가 있다. 전체 26개이며 원본 2개를 지우거나 24개 신규로 잘못 분류하지 않는다.

## 위험 우선순위 — 사용량과 정적 실행 정책

| 워크플로 | 검증된 소스 위험 | 처리 제안 (미적용) |
|---|---|---|
| `scheduling-navigation-integration.yml` | PR `paths` 필터 없음, Seven의 역사적 테스트 실행, Job timeout 10m | scheduling, 공통 라이브러리 및 Seven 전이 의존성의 완전한 변동 경로를 조사해 PR paths 제한 설계 |
| `seven-package-companions.yml` | PR `paths` 필터 없음, 원본 1,179핀 legacy Seven/Six 테스트 직접 실행, timeout 10m | 역사적 고정 fixture와 현재 successor-aware Gate 분리; 모든 의존 파일을 빠뜨리지 않는 필터 검토 |
| `six-package-sql-integration.yml` | PR `paths` 필터 없음, 원본 1,080핀 legacy Six 테스트 직접 실행, timeout 10m | 위와 동일하게 현재 HEAD/원형 분리, transitive 입력 범위 점검 |
| `c02-navigation-overlay.yml` | `actions/checkout@v4` 2회 (커밋 SHA 미고정), 기존 `paths` 필터·수동 `workflow_dispatch`, timeout 10m | 정확히 검증된 upstream checkout v4 커밋에 고정하는 별도 후보; v6 임의 업그레이드 금지 |

실제 YAML을 읽은 결과, 세 무필터 파일은 각각 `on: pull_request`이며 현재 `permissions: contents: read`을 선언한다. 이는 해당 워크플로가 기본 브랜치에서 사용되는 경우, 관계 없는 PR에서도 작업 대상으로 선택될 수 있다는 **잠재적 사용량 위험**이다. 선언된 10분 Job timeout은 상한 설정이지 실행시간·청구금액 측정 결과가 아니다.

**중요:** 불필요한 빌드를 줄이기 위해 `paths`를 성급하게 좁히면 관련 소스 변경을 놓칠 수 있다. 실제 필터 수정 전 직접 입력뿐 아니라 `content_integrity`, schema lock, Python import, 스냅샷·검토 원천과 기존 레거시 및 후속 게이트 의존성을 전수 확정해야 한다. 이전 PS24에서 현대 트리의 legacy Seven/Six가 각 두 오류로 FAIL했으므로, 새 CI 검증 전략을 단순히 경로 필터만 고쳐 완성했다고 주장하지 않는다.

이 문서에서는 실제 Actions YAML을 전혀 변경하지 않는다. 사용자 승인 없이 새 workflow를 활성화/실행하거나 기존 워크플로를 재시도하지 않는다. GitHub Actions 사용 한도 초과는 계속 **HOLD**.

## 신규 콘텐츠 996개 — 경로 기준 권리 검토 큐

main과 PR #194의 **잘리지 않은 Git Tree**를 읽어 `content/`에 추가된 996개 파일을 경로로만 분류했다.

| 분류 | 개수 | 필수 검토 |
|---|---:|---|
| `content/validation/evidence/` | 392 | 보존 로그·실험 증거의 출처, 민감정보/내부 데이터 포함 가능성 |
| `content/drafts/` | 316 | 강의/문항/정답/실습 원형 출처·라이선스·교육 적합성 |
| `content/integrations/` | 98 | 통합 index·고정 입력 manifest와 원본 동일성 |
| `content/` 루트 | 55 | 승인 여부가 불명확한 분석 및 학습 경로 문서 |
| `content/reviews/` | 54 | 전문 검토·권리 승인과 단순 검토 초안 구별 |
| `content/validation/` 기타 | 33 | 검증 기준/계약과 실제 감사 근거 |
| `content/bridges/` | 23 | 과정/자격증/학습 경로 연결의 공식성 분리 |
| `content/reused/` | 13 | 원래 교육 자료의 재사용 출처·권리 |
| `content/evidence/` | 12 | 증거 보존 경계와 독립 재현 |
| **전체** | **996** | **권리·공개 모두 미승인** |

이 표는 **파일 경로의 분류일 뿐 문서 내용의 저작권·원천 페이지·공식 적용기간을 검증한 결과가 아니다.** 콘텐츠 전수에 대한 `rightsStatus=UNKNOWN`과 `publicationDecision=HOLD`를 유지한다. 내부 검증용 로그·정답 파일과 최종 학습자 공개 자료는 절대 동일하게 취급하지 않는다.

## 독립 검증기

S12 범위는 다음 새 파일 4개에 한정한다.

1. `v5-s12-pr-impact-content-triage.json` — 네 중요 워크플로 Git Blob과 source-only 현황, 996개 범주, 미승인 정책.
2. `scripts/verify_v5_s12_pr_impact_triage.py` — pinned main 및 #194의 `content/` Git 객체를 비교해 996개 분포를 다시 계산; 네 YAML의 Git Blob·트리거·경로 필터·legacy 테스트 참조·SHA 미고정 2곳을 검사; 모든 기존 파일 변경을 거부.
3. `tests/test_v5_s12_pr_impact_triage.py` — 17개 보존/부정 회귀 및 실제 YAML 정적 일치 검사.
4. 이 보고서.

성공 판정 예시는 `PASS_SCOPED_V5_S12_PR_IMPACT_CONTENT_TRIAGE_HOLD`로, **파일 출처·정적 위험 위치만 확인**한다. 새 S12 HEAD의 Windows/Docker 실행은 아직 `NOT_RUN`.

**결론:** 세 PR 무필터/한 개의 SHA 미고정 문제를 수정할 수 있는 검토 초안만 작성한다. 996개 콘텐츠의 검토 큐가 마련되더라도 권리 승인, Official Mapping, Canonical Authority, Main Merge, Vercel 배포, GitHub Actions 실행은 모두 HOLD.
