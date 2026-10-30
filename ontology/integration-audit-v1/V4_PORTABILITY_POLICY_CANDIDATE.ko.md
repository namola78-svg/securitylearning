# V4: PR #167 × PR #170 바이트 보존 **정책만** 통합한 격리 후보

2026-10-30 · 읽기 전용 Source Contract · 미승인 Draft

## 무엇을 결합했는가

PR #167의 정확한 HEAD `9d6fae44cf562200e296a7a44f7da352cdee01b4`을 기준으로 독립 브랜치를 만들었다. PR #170의 정확한 HEAD `2fdc4d28f11ca619463915d46009602494eff53a`에서 `.gitattributes` 바이트를 그대로 가져와 `content/** -text` 대신 `* -text`를 사용한다. #167의 기존 편집 ID 검증 회귀에서 정책 문자열을 검사하는 **한 구문만** 새 정책으로 바꿨다.

신규 `scripts/verify_portability_policy_v4.py`, `tests/test_portability_policy_v4.py`, 이 문서를 추가한다. 새 검사기는 `git show`로 **정확한 커밋 객체**를 읽어 17개 모듈 / 68개 Git Blob 파일 핀, 카탈로그 raw SHA-256, 실제 Windows 작업 트리 바이트, V3 선언 및 HOLD 권한 경계를 확인한다. 대상 Git 객체가 없는 얕은/부분 clone은 PASS가 아니라 HOLD로 처리한다.

## 무엇을 **결합하지 않았는가**

이 후보는 PR #170이 기반으로 삼은 PR #161의 8개 수정 스크립트, V2/V3 검증기, 1,179개 역사적 파일 집합, PR #170의 전체 커밋 이력을 #167 브랜치에 병합하지 않는다. PR #170의 기존 `ontology/successor-source-contract-v3/manifest.json`은 **원래 브랜치에서만 유효한 정확한 네 파일 변경 계약**으로 유지하며, 이 후보에서 재작성하거나 승계하지 않는다.

PR #167과 #170의 실제 브랜치는 분기되어 있고, PR #173의 교차감사는 68개 동일 원본 바이트만 검증했다. 따라서 이 후보를 **전체 의미 통합 완료**, **V3 성공 승계**, **원본 1,179개 재검사 완료** 또는 **배포 가능**으로 표현하면 안 된다.

## 재현 (Windows PowerShell, 비용 없는 로컬 실행)

```powershell
$repo = 'C:\path\to\a-clean-full-clone-of-v4-draft'
$python = 'C:\Python314\python.exe' # Python 3.12+ 사용 가능
& git -C $repo rev-parse HEAD
& git -C $repo status --porcelain --untracked-files=no
& $python -X utf8 -B -m unittest discover -s (Join-Path $repo 'tests') -p 'test_portability_policy_v4.py' -v
& $python -X utf8 -B (Join-Path $repo 'scripts/verify_portability_policy_v4.py') --repo $repo --out (Join-Path $env:TEMP ('sl-v4-policy-' + [guid]::NewGuid().ToString('N') + '.json'))
& $python -X utf8 -B -m unittest discover -s (Join-Path $repo 'tests') -p 'test_editorial_definition_integrity.py' -v
```

**중요:** 독립 Git 저장소에는 PR #167과 PR #170의 정확한 커밋 객체가 모두 있어야 한다. 필요하면 `git fetch origin <full-40-sha>`를 별도로 수행한다. 실행 전 `git config core.autocrlf true`로 체크아웃했을 때도 `git check-attr text -- content/validation/ontology-catalog.json`과 각 소스 파일에 대해 `unset`인지 확인한다. 원본 파일/고정 manifest를 덮어쓰지 않는다.

## 게이트

1. V4 별도 부정 회귀 7개: 신규 HEAD에서 **NOT_RUN**. 도구 개발 과정의 로컬 순수 함수 합성 테스트 7/7 결과는 신규 GitHub HEAD의 결과로 승계하지 않는다.
2. V4 실제 원본 68개 Git Blob + 카탈로그 SHA-256 + PR #167/#170 교차 검증: **NOT_RUN** (새 HEAD 기준).
3. #167 보안 5개 테스트 파일 및 PR #170 review-handoff 23개: **NOT_RUN** (새 결합 후보 기준).
4. 원본 1,179개 파일 감사는 PS14에서 **원래 PR #170 및 역사적 PR #137 기준 PASS**였고, 이 V4 후보 자체의 통합 검증은 **NOT_RUN**.
5. 원격 GitHub Actions는 사용자 확인 사용 한도 초과로 **HOLD**. 과금 위험 재실행 불가.

## 승인 경계

권리 `UNKNOWN`, Canonical Authority `HOLD`, 공개 `HOLD`, `publishable=false`, 원본 역사적 핀 수정 0건, 운영 및 학습자 Evidence 쓰기 0건. 이 후보는 main 또는 원래 #167/#170의 직접 변경·병합 권한을 갖지 않는다.
