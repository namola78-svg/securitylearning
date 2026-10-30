# V5-S10 — 신규 GitHub Actions 24개 정적 위험 감사 (실행 금지)

2026년 10월 30일 · **Draft / 소스 읽기 전용 / Actions 사용 한도 소진 / 병합 HOLD**

## 검증 입력

- 고정 부모 PR #192: `59dd16701ac54397ddc9ca3f29d4819669d47fa8`.
- 고정 main 관찰 스냅샷: `3d8985622cd61150a8f735eef23e7a58a9a49a4c`.
- S9 전체 Git Tree 감사에서 main 대비 1,223개 변경 중 `.github/workflows/` 신규 파일 24개를 확인했다.
- 24개 YAML을 GitHub 연결에서 실제로 읽어 트리거·권한·액션 참조·Job과 타임아웃을 비교했다. 이 단계에서 GitHub Actions를 **실행하거나 활성화하지 않았다**.

## 정적 검토 결과

| 기준 | 확인된 내용 |
|---|---|
| workflow YAML | 24개, 각 Git Blob SHA 명시 |
| `pull_request` 트리거 | 24개 |
| `pull_request.paths` 범위 필터 | 21개 |
| PR 경로 필터 없는 워크플로 | 3개 |
| 추가 `workflow_dispatch` | 2개 |
| 선언된 Job | 26개 (content-integrity.yml은 3개) |
| 선언된 최상위 GitHub Token 권한 | 24개 모두 `contents: read` |
| SHA가 아닌 Action 참조 | 1개 workflow에 `actions/checkout@v4` 2회 |
| 명시적 `secrets.*` 참조 | 현재 소스에서 0건 |
| YAML에서 검출된 직접 원격 push/merge 명령 | 확인된 정규식 범위에서 0건 |

**검토 우선순위 — PR 경로 무필터 3개**
- `.github/workflows/scheduling-navigation-integration.yml`
- `.github/workflows/seven-package-companions.yml`
- `.github/workflows/six-package-sql-integration.yml`

세 파일 모두 `pull_request` 트리거가 있으나 `paths:` 제한이 없다. 이들은 기본 브랜치에 반영되면 PR 이벤트에서 더 광범위하게 실행될 수 있다. **특히 사용자가 GitHub Actions 사용 한도 초과를 알렸으므로 실제 비용/실행량 영향 검토를 완료하기 전까지 운영 병합 금지.**

**공급망 검토 대상**
- `.github/workflows/c02-navigation-overlay.yml`은 `actions/checkout@v4`를 두 번 참조한다. SHA 고정이 아니므로 향후 별도 범위 PR에서 SHA pin 및 회귀검증이 필요하다. 기존 해당 파일 자체는 수정하지 않았다.

**명시적 수동 실행 2개**
- `c02-navigation-overlay.yml`
- `eight-package-c02-validation.yml`

## 분석의 정확한 한계

`permissions: contents: read`라는 YAML 선언과 `secrets.*` 참조가 없다는 사실은, 임의의 Python 코드·외부 패키지·액션의 실행 시 부작용을 증명하지 못한다. 단순 정규식 검사는 YAML의 숨겨진 우회·변수 생성·스크립트 간 간접 실행을 정적으로 완전히 해석하지 않는다.

- 모든 워크플로가 Ubuntu 호스팅 Runner를 참조하는 것으로 관찰됐지만, **비용이 0이라는 뜻이 아니다**.
- 워크플로에 사용되는 외부 액션 커밋과 PyPI 의존성의 전이 공급망은 완전히 검증하지 않았다.
- 실제 GitHub 저장소 정책/외부 조직 설정·fork PR 환경·토큰 권한 제한·보안 취약점은 별도 검토한다.
- 코드 자체를 테스트하는 과정에서 외부 코드가 변경을 시도할 가능성까지 배제하지 않았다.
- GitHub Actions는 한도 소진 상태이며 어떤 자동 실행·수동 실행도 수행하지 않았다.

## 새 S10 감사 계약

- `v5-s10-actions-static-risk.json`: 24개 정확한 workflow Git Blob·경로 필터·manual dispatch·Job 수·SHA 미고정 수량과 명시적 HOLD.
- `scripts/verify_v5_s10_workflow_static.py`: Git `PARENT` 기준 정확한 변경 파일 4개만 허용, 고정 main에는 없던 workflow 24개 Git 원본 SHA를 다시 확인, YAML 정적 구조(트리거·권한·Job·Runner·타임아웃·Action 참조) 재계산, 허용되지 않은 트리거/Job write·secret·unpinned action을 거부.
- `tests/test_v5_s10_workflow_static.py`: 18개 계약/부정 회귀.
- 이 보고 문서.

예상 범위 성공 상태: `PASS_SCOPED_V5_S10_WORKFLOW_STATIC_INVENTORY_MERGE_HOLD`.

**새 S10 HEAD에서 Windows/Docker 실행은 아직 NOT_RUN**. 결과를 얻더라도 워크플로 실행 가능성/안전성·정식 CI PASS·전체 제품 출시 준비가 승인된 것이 아니다.

**결론: 소스 기반 위험 위치 파악은 완료, 실제 Actions 실행·main 병합·콘텐츠 발행·배포는 HOLD.** 권리 UNKNOWN, Canonical Authority HOLD, publishable=false, DB·Learner Evidence 쓰기 0건.
