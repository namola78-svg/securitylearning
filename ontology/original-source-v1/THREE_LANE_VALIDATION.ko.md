# PR #157 후속: 비공개 원본 HTML·출처 스냅샷 검증 후보

**검증 경계:** `ORIGINAL_SOURCE_PROVENANCE_INTEGRATION_NOT_RUN`. 아래 명령을 실행하기 전까지 이 HEAD의 원본 검증 CLI 또는 단위 회귀가 통과했다고 표시하지 않는다.

## 정확히 고정된 Git 입력

- 기준: PR #157 HEAD `185347f53dedae0cfb2a897195e7929b252577dd`, 기존 Windows 통합 RDF/SHACL·68개 회귀 **PASS_SCOPED**. 이 PR은 그 커밋을 수정하거나 재작성하지 않는다.
- 원본 출처 검증 코드: PR #149의 snapshot HEAD `0bfe56104185741fcd7a82f3cb79116d372b594f`에서 **Git blob SHA로 확인한 원본 6개 파일만** 이식했다. #149의 나머지 코드 변경·RDF·workflow·npm lock/ESLint 수정·새 원본 HTML 파일은 포함하지 않는다.
- 이식한 경로: `ontology/original-source-v1/{README.ko.md,manifest.json}`, `scripts/{verify_original_library_sources.py,audit_historical_handbook_evidence.py}`, `tests/{test_verify_original_library_sources.py,test_historical_handbook_evidence.py}`.
- Git 원본 검증 대상은 `content/drafts/info-process-engineer/*/source.snapshot*.json`이고, 현재 후보 Git 트리에서 감사기 정규식에 일치하는 파일은 **30개**이다. `audit_historical_handbook_evidence.py`의 최소 30개 조건을 파일 목록 정적 대조로 충족하지만 **실제 스냅샷 payload·hash 검사는 아직 NOT_RUN**이다.

## 원본 HTML 4개(사용자 Library, Git 저장 금지)

사용자 Library에서 해당 명칭·Library ID가 manifest와 맞는 원본 4개를 이전 독립 검사에서 찾았으며, raw byte size/SHA-256과 내장 JSON을 각각 **4/4 PASS_SCOPED**로 확인했다. 별도로 같은 manifest를 PR #149 HEAD의 Git 추적 `source-values.json` 및 C01/C02/C14 source.snapshot provenance 필드와 대조해 **4/4 필드 일치**를 확인했다. 이 결과는 **이 신규 checkout에서 원본 파일 검증기 전체 CLI를 실행했다는 뜻이 아니며**, 원본 HTML을 GitHub에 업로드하지 않았다.

최초 4개 원본은 기존 저장소 파일이 아니므로 Windows에서 테스트할 경우 **사용자 본인의 로컬 별도 폴더**에 정확한 manifest 파일명으로 보관해야 한다. 경로를 다른 사람에게 공유하거나 HTML 원문을 PR에 첨부하지 않는다. 현재 Library의 v47 원본 바이트는 과거 v7–v15 원본 파일의 대체 증거가 아니다.

## Windows PowerShell — 안전한 읽기 전용 실행

```powershell
& {
  $ErrorActionPreference = "Stop"
  $repo = Join-Path $env:USERPROFILE "SL-PR148-Verify-20261029-150332"
  $sha = $null # git fetch 직후 FETCH_HEAD로 정확한 커밋 고정
  $branch = "review/three-lane-original-source-provenance-20261029"
  $wt = Join-Path $env:TEMP ("SL-OriginalSourceGate-" + (Get-Date -Format "yyyyMMdd-HHmmss"))
  $py = Join-Path $env:LOCALAPPDATA "Programs\Python\Python312\python.exe"
  $sourceFolder = Join-Path $env:USERPROFILE "SecurityLearning-OriginalSources"

  if (!(Test-Path $py)) { throw "Python 3.12 not found" }
  git -C $repo fetch origin "refs/heads/$branch"
  if ($LASTEXITCODE -ne 0) { throw "Fetch failed" }
  $sha = (git -C $repo rev-parse FETCH_HEAD).Trim()
  if ($LASTEXITCODE -ne 0 -or $sha -notmatch "^[0-9a-f]{40}$") { throw "Bad fetch HEAD" }
  Write-Host "Immutable source HEAD: $sha"
  git -C $repo worktree add --detach $wt $sha
  if ($LASTEXITCODE -ne 0) { throw "Worktree failed" }
  if ((git -C $wt rev-parse HEAD).Trim() -ne $sha) { throw "Unexpected HEAD" }
  Set-Location $wt

  foreach ($test in @("test_verify_original_library_sources.py",
                       "test_historical_handbook_evidence.py")) {
    & $py -X utf8 -B -m unittest discover -s tests -p $test -v
    if ($LASTEXITCODE -ne 0) { throw "Test failed: $test" }
  }
  & $py -X utf8 -B scripts/audit_historical_handbook_evidence.py --root $wt
  if ($LASTEXITCODE -ne 0) { throw "Historical snapshot audit failed" }

  if (!(Test-Path $sourceFolder)) {
    Write-Host "SOURCE_RAW_HTML_NOT_RUN: original HTML folder absent; snapshots were still checked"
    return
  }

  & $py -X utf8 -B scripts/verify_original_library_sources.py --root $wt --sources-dir $sourceFolder
  if ($LASTEXITCODE -ne 0) { throw "Raw source or provenance mismatch" }
  Write-Host "=== FOUR ORIGINAL LIBRARY SOURCES CHECKED ==="
}
```

**필수:** 저장소 브랜치를 fetch한 뒤 `FETCH_HEAD`의 40자 SHA로 worktree를 고정하고 다시 HEAD 동일성을 확인한다. `sourceFolder`는 본인이 확보한 정확한 원본 HTML 4개를 보관하는 실제 별도 경로로 바꾼다. 소스 HTML·잠금 자료를 저장소로 복사하지 않는다.

## 검증 결과 판정

단위/스냅샷 감사 성공 → `TRACKED_HISTORICAL_SNAPSHOT_SCOPED_PASS` (원본 HTML 미제공 시 raw `NOT_RUN`). 원본 바이트/임베디드 JSON/추적 provenance까지 원본 검증기로 통과한 경우에만 `FOUR_ORIGINAL_SOURCE_REPOSITORY_PROVENANCE_SCOPED_PASS`를 추가한다. 이전 PR #157의 68/68 PASS는 해당 구버전 HEAD의 실행 근거로 보존한다.

v7~v15 원본 HTML이 확보되지 않았다면 `historicalRawVersionsVerified=0`은 실패가 아니라 증거 미확보이다. 원본 v47을 과거 버전에 복사·승격해 출처 동등성 또는 저작권 승인을 만들지 않는다.

외부 전문가 승인 대기는 비공개 개발 필수 선행조건이 아니다. `rightsStatus=UNKNOWN`, `publicationDecision=HOLD`, `publishable=false`, `canonicalWrites=0`, `learnerEvidenceWrites=0`과 공식 매핑·시맨틱·Canonical Authority·운영 공개를 독립 게이트로 유지한다. `main` 병합, 기존 Draft 갱신, 운영 DB/배포/학습 Evidence 쓰기 없음.
