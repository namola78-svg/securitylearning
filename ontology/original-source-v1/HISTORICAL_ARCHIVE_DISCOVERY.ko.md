# 과거 통합 교재 v7–v15 원본 HTML 후보 탐색 (비공개)

기준: PR #162 정확한 HEAD 1cd9766a1d40bec8499da8c88838dfa353886a6f. 판정: HISTORICAL_RAW_NOT_FOUND_IN_CHECKED_SOURCES / ORIGINAL_AUTHENTICITY_HOLD.

## 확인한 근거

- PR #162 Windows 검증: Git 추적 역사적 source.snapshot 30개 PASS_SCOPED, 회귀 21/21 PASS. 보고된 원본 버전 7~15별 스냅샷 수는 1,2,4,2,2,3,4,0,2건이다.
- 사용자 ChatGPT Library: 과거 버전 키워드 및 통합 교재 파일명 검색에서 v47 HTML만 발견, v7~v15 별도 원본 HTML 미발견. 기존 Library 출처 증거 JSON도 historical raw는 NOT_VERIFIED.
- 연결된 Google Drive: SecurityLearning-Integrated-Handbook, SecurityLearning v14, SecurityLearning 20261024 키워드 검색 각각 0건. 검색 결과는 소유 파일 전체가 존재하지 않는다는 증명이 아니다.
- PR #162 전체 Git tree (truncated=false; 1,380 file blobs)에서 HTML 파일은 SQL JOIN fragment 1개뿐. 과거 v7~v15 통합 교재 원본은 아님.
- v47 raw SHA-256 dee7c40b6e467103de6152ad33a4e63eeb55e21eb625fb0199dddf990bc79c47 는 이전 Library 원본 파일 직접 대조 PASS. 원본 v7~v15 raw SHA 검증은 0건.
- v14는 Git 추적 스냅샷도 0건. 원본 v14가 역사상 없었다는 주장은 하지 않는다.

## 새 검색 도구

scripts/find_historical_handbook_archives.py 는 사용자가 명시한 로컬 폴더만 읽기 전용으로 탐색한다. SecurityLearning/handbook/integrated 이름의 HTML과 ZIP 내부 HTML 후보만 조사한다. ZIP 압축 해제, Git/DB/네트워크 쓰기, 원문 업로드 없음. 15,000개 파일, ZIP 2,000개 엔트리, HTML 24MiB, ZIP 100MiB 제한을 적용한다.

내장 editorial-learning-bundle application/json 의 고유 script ID, strict JSON, format, contentRevision 및 publication HOLD를 확인한다. v7~v15라고 선언한 파일은 UNPINNED_HISTORICAL_RAW_CANDIDATE_NOT_AUTHENTICATED 이고, 당시 원본의 신원·버전·권리 인증은 아니다. 오직 v47만 별도 고정 SHA-256과 비교한다.

부정 테스트에서 중복 JSON 키, 잘못된 format, publication 상승, malformed ZIP, 누락 폴더 및 빈 검색 결과의 과도한 확정을 거부한다.

## Windows 명령 (프롬프트 없이 입력)

~~~powershell
$ErrorActionPreference = "Stop"
$repo = Join-Path $env:USERPROFILE "SL-PR148-Verify-20261029-150332"
$branch = "review/historical-raw-archive-discovery-20261029"
$wt = Join-Path $env:TEMP ("SL-Historical-Search-" + (Get-Date -Format "yyyyMMdd-HHmmss"))
git -C $repo fetch origin "refs/heads/$branch"
if ($LASTEXITCODE -ne 0) { throw "Fetch failed" }
$sha = (git -C $repo rev-parse FETCH_HEAD).Trim()
if ($LASTEXITCODE -ne 0 -or $sha -notmatch '^[0-9a-f]{40}$') { throw "Invalid source SHA" }
git -C $repo worktree add --detach $wt $sha
if ($LASTEXITCODE -ne 0) { throw "Worktree failed" }
Set-Location $wt
py -3.12 -X utf8 -B -m unittest discover -s tests -p test_find_historical_handbook_archives.py -v
if ($LASTEXITCODE -ne 0) { throw "Synthetic test failed" }
py -3.12 -X utf8 -B scripts/find_historical_handbook_archives.py --root (Join-Path $env:USERPROFILE "Downloads")
if ($LASTEXITCODE -ne 0) { throw "Search incomplete / HOLD" }
~~~

다른 실제 존재하는 백업 폴더가 있으면 -–root 인자 추가로 지정한다. 사용자 폴더 전체나 디스크 전체는 자동 탐색하지 않는다. 출력 localSource는 개인 로컬 경로이므로 GitHub 댓글이나 외부 서비스에 원문 그대로 게시하지 않는다. 원본 HTML을 PR에 업로드하지 않는다.

## 정책과 검증 한계

새 Git HEAD 및 Windows 파일 탐색 전체 검증은 별도 실행 결과 확보 전까지 NOT_RUN. 탐색에서 후보가 나와도 historicalRawVersionsVerified=0 유지; 제삼자 원본성/동일성/저작권 승인이 아님. 실제 후보를 찾으면 독립 보관 해시·버전 이력·원본 소유권 근거를 별도로 확인해야 한다. v47 해시를 과거 v7~v15에 대체하지 않는다.

권리 UNKNOWN, Canonical Authority HOLD, publication HOLD, publishable=false, canonical/learner Evidence writes 0. 외부 전문가 승인 대기는 비공개 개발 필수 단계가 아니며 실제 받지 않은 승인을 생성하지 않는다.


## 2026-10-29 Windows 실측: Downloads 검색 제한 경계

PR #166의 기존 HEAD `7a6e8c1fec948c56984442f648cc8a9be7fc7de5`를 사용자 Windows Python 3.12의 별도 worktree로 정확히 checkout한 후 **14/14 regression PASS**. `Downloads` 검색에서 307개 파일을 보았고, HTML 8개/ZIP 18개를 검사. 원시 HTML을 포함한 ZIP 2개에서 선언된 v47 교재를 찾았으며 두 복사본의 SHA-256은 `dee7c40b6e467103de6152ad33a4e63eeb55e21eb625fb0199dddf990bc79c47`로 검증된 v47과 일치했다.

v7~v15 선언 교재 **발견 후보 0건**은 **검사 완료된 HTML 및 ZIP 범위**에 한정한다. 하나 이상의 ZIP이 `MAX_ZIP=100MiB` 제한을 초과하여 `OVERSIZE_ZIP_SKIPPED`로 미검사이므로 전체 결과 `HOLD_PARTIAL` (exit != 0)은 올바른 실패-보수적 판정이다. 이는 코드 회귀 실패가 아니다. 검사하지 않은 초과 ZIP에 역사적 자료가 있을지 부재를 단정할 수 없다.

이후 같은 PR 브랜치에 `skippedArchives: [{filename, compressedBytes, reason}]` 진단을 추가했다. 단지 사용자가 **어떤 ZIP이 미검사인지 로컬에서 식별하도록** 하고 출력의 `HOLD_PARTIAL`을 유지한다. 테스트에서 해당 entry의 개수/크기·HOLD 판정을 단정. 신규 HEAD의 검증기 재실행은 새로운 별도 검사로 남으며, 위 성공 기록(구 HEAD)을 재사용해 최신 PASS로 위장하지 않는다.

Windows 진단:
~~~powershell
Get-ChildItem -LiteralPath (Join-Path $env:USERPROFILE "Downloads") -Recurse -File -Filter "*.zip" -ErrorAction SilentlyContinue |
    Where-Object { $_.Length -gt 100MB } |
    Select-Object Name, @{Name="MiB";Expression={[math]::Round($_.Length / 1MB, 2)}}
~~~

*목록은 로컬 PC에서만 확인한다.* 파일명·로컬 전체 경로·ZIP 본문은 GitHub 댓글이나 외부 공개 자료에 제출하지 않는다. 초과 ZIP을 무시하거나 scanner의 크기 제한을 임의 해제해 PASS를 만드는 행위는 금지. 검토 대상 ZIP이 실제 관련 백업인지 확인하고, 필요한 경우 압축 해제 없는 ZIP 중앙 디렉터리 메타데이터 검사를 별도 경계로 설계할 수 있다. 이 검사는 현재 PR에는 구현되지 않았다.

원본 v47 식별은 권리 승인/과거 버전 바이트 보증/시맨틱 동일성/Canonical Authority 승격이 아니다. `historicalRawVersionsVerified=0`, `rightsStatus=UNKNOWN`, `publicationDecision=HOLD`, `publishable=false`, 운영 쓰기·배포 0 유지.
