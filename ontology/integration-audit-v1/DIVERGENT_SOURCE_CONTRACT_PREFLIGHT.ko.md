# PR #170 / PR #176 Divergence — 독립 원본 계약 사전감사

2026-10-30 · 통합 승인 전제 조건 분석 · **HOLD** 유지

## 정확한 비교 기준

- 공통 조상: `7d5f522302b7dd0f3a9e172cd0cc76d70c11f373`
- PR #170 HEAD: `2fdc4d28f11ca619463915d46009602494eff53a`
- PR #176 HEAD: `5cd71c5de4ff688a8aa85c7f3a8b72f2c322fded`
- `git diff --name-only <공통 조상> <각 HEAD>`으로 비교할 때 #170 측 16개, #176 측 129개 변경.
- 공통 변경 파일 3개: `.gitattributes`, `scripts/scheduling_navigation_integration.py`, `tests/test_scheduling_navigation_integration.py`. GitHub 원본 Git Blob 조회에서 **세 파일 모두 양쪽 바이트 동일**.
- 독점 변경 파일은 #170 측 13개, #176 측 126개. 파일 경로 충돌이 없더라도 원본 고정 입력/소스 계약의 동작 일치는 자동으로 증명되지 않는다.

## 새 읽기 전용 진단

`scripts/audit_divergent_source_contracts.py`는 로컬 **전체 Git 객체**가 준비된 환경에서 다음을 검사한다.

1. 정확한 세 SHA, 분기점, tracked-clean 상태, 변경 파일 분류 및 공통 3개 파일의 Git Blob 일치.
2. `content/CANDIDATE_MODULE_INDEX.json`에 묶인 17개 모듈의 68개 파일이 양쪽 브랜치에서 같은 raw Git Blob SHA-1을 갖는지 검사.
3. `content/validation/ontology-catalog.json`의 원시 SHA-256과 두 HEAD 간 바이트 동일성을 확인.
4. PR #170의 V2 manifest와 V3 manifest·V3 verifier의 고정 SHA-256/Git Blob 참조가 해당 PR의 원시 파일과 일치하는지 검사. V3에 선언된 1,179개 역사적 원본을 **이 도구에서 전수 재검증한 것은 아니다**.
5. 권리 `UNKNOWN`, Canonical/공식 매핑/공개 `HOLD`, `publishable=false` 경계를 재확인.

성공 응답은 `PASS_SCOPED_DIVERGENCE_INVENTORY_HOLD_INTEGRATION`으로, **분기 인벤토리만 PASS**하고 **병합/통합 승인 자체는 HOLD**라는 의미다. 새로운 successor source contract가 필요한 파일 후보 목록을 JSON에 보존하되 자동으로 승인/병합하지 않는다.

## Windows 로컬 실행 기준

Python 3.12 이상과 Git이 필요하다. PR #176을 **분리된 깨끗한 checkout**으로 준비하고 PR #170 및 공통 조상 SHA가 로컬 Git 객체에 있는지 확인한다. 이 감사기의 코드는 신규 Draft PR checkout에 존재하므로 그 곳의 파일을 실행하되, `--repo`에는 검증 대상인 **PR #176 HEAD**의 분리 checkout 경로를 전달한다. `--out`은 두 저장소 밖의 존재하지 않는 JSON 경로여야 한다.

```powershell
$python = 'C:\Python314\python.exe' # 설치된 Python 3.12+ 경로
$auditor = 'C:\path\to\new-draft\scripts\audit_divergent_source_contracts.py'
$repo = 'C:\path\to\clean-pr176-checkout'
& git -C $repo rev-parse HEAD
& git -C $repo merge-base 2fdc4d28f11ca619463915d46009602494eff53a 5cd71c5de4ff688a8aa85c7f3a8b72f2c322fded
& $python -X utf8 -B $auditor --repo $repo --out (Join-Path $env:TEMP ('sl-divergence-' + [guid]::NewGuid().ToString('N') + '.json'))
```

테스트는 `python -X utf8 -B -m unittest discover -s tests -p test_divergent_source_contracts.py -v`로 별도 실행한다. 테스트는 합성 입력만 사용하며 실제 HEAD의 통합 적격성을 의미하지 않는다.

## 현재 증거와 남은 게이트

- GitHub Compare/API로 공통 조상, 변경 경로(16/129), 공통 3개 파일의 **동일 Git Blob**은 직접 확인.
- 구현 전 로컬 Python 3.13.5 합성 회귀 10/10 PASS. **최신 Draft HEAD의 직접 Windows 실행은 NOT_RUN**.
- PR #173 PS13 68개 원본 바이트 교차 PASS, PR #170 PS14 V3/23개 검토 회귀/역사적 1,179개 baseline PASS, PR #176 PS15 정책 통합 PASS는 각각 **별도 당시 HEAD의 선행 증거**다.
- 남은 업무: #170 전용 13개 파일(특히 V2/V3 계약 및 8개 보정 스크립트)을 새로운 통합 후보로 옮길 때 각 파일의 소스 provenance를 독립적으로 고정하고 **신규 Successor V5**를 작성. 편집·온톨로지·권리 경계 및 회귀를 **실제 결합 HEAD**에서 전수 재실행.
- GitHub Actions는 사용자 확인 한도 소진으로 원격 CI HOLD; 추가 비용을 동반하는 재실행은 하지 않는다.
- 원본, 기존 1,179 pin, V2/V3 manifest, main, Canonical Authority 및 운영 DB에 쓰지 않는다. 공식/권리/공개 승격 및 배포도 금지.

*본 문서는 원본 계약 분기 분석이며 PR #170과 PR #176의 합병을 수행하거나 승인하는 문서가 아니다.*
