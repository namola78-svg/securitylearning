# 비공개 RDF HTML — 오프라인 브라우저·접근성 검사

상태: **개발 전용 검증 후보 / PUBLICATION HOLD**.

## 목적과 대상

이 검사는 PR #148에서 성공적으로 생성한 **사용자 PC의 로컬 HTML 파일**을 실제 Chromium 엔진에 렌더링해 화면·링크·키보드·접근성·외부 요청을 확인한다. 기존 공개 `/ontology` 및 Next.js 라우트·서버·배포는 변경하지 않는다.

로컬 파일 예(2026-10-29 사용자 성공 로그):
`C:\Users\user\AppData\Local\Temp\SL-PR148-Verified-20261029-151854.html`

**파일을 ChatGPT·GitHub·CI 아티팩트에 업로드하지 않는다.** 별도 로컬 검증기는 개인 PC의 파일을 한 번 읽어 메모리 안에서 렌더링하며 스크린샷·HTML·라벨·본문을 새 파일이나 외부 사이트에 기록하지 않는다.

## Windows PowerShell 실행 (기존 PR #148 검증 폴더 보존)

PR #148의 검증 작업본은 그대로 두고, 이번 PR #153만 별도 **Git worktree**로 체크아웃한다. 미추적 파일이나 기존 작업을 지우거나 덮어쓰지 않는다.

```powershell
$ErrorActionPreference = "Stop"
$repo = Join-Path $env:USERPROFILE "SL-PR148-Verify-20261029-150332"
$sha = "7a9fdf94682247f939b5f8247910b6a29f8a75ed"
$worktree = Join-Path $env:TEMP ("SL-PR153-Browser-" + (Get-Date -Format "yyyyMMdd-HHmmss"))
$html = Join-Path $env:LOCALAPPDATA "Temp\SL-PR148-Verified-20261029-151854.html"

if (!(Test-Path $html)) { throw "Local private HTML not found" }
git -C $repo fetch origin refs/heads/review/editorial-rdf-local-browser-audit-20261029
if ($LASTEXITCODE -ne 0) { throw "Fetch failed" }

git -C $repo worktree add --detach $worktree $sha
if ($LASTEXITCODE -ne 0) { throw "Worktree creation failed" }

Set-Location (Join-Path $worktree "web")
node --version
npm ci
if ($LASTEXITCODE -ne 0) { throw "Locked web dependencies unavailable" }

node .\scripts\verify-private-rdf-preview.mjs --input $html
if ($LASTEXITCODE -ne 0) { throw "Private browser inspection failed" }
```

Node.js 24와 기존 `web/package-lock.json`의 Playwright/Axe 패키지를 사용한다. 추가 npm 패키지나 Next.js 빌드는 필요 없다. Chromium 실행 파일 우선순위는 `CHROME_PATH` → Windows Chrome → Windows Edge → 설치된 Playwright Chromium이다. 브라우저 탐색 실패 시 `$env:CHROME_PATH`에 실제 Chrome/Edge 실행 경로를 지정한 후 재실행한다.

실행 결과는 stdout의 `PASS_SCOPED_LOCAL_BROWSER` JSON만 확인한다. HTML 원본·스크린샷·브라우저 로그는 기본적으로 저장하거나 업로드하지 않는다.

## 검증 계약

- HTML 경로는 **절대 경로**, `.html`, 저장소 밖의 일반 파일이어야 한다. symlink·저장소 내부의 출력물은 거부한다.
- HTML은 `setContent`로 브라우저 **메모리**에서만 렌더링한다. `file://`로 이동하거나 HTTP 서버를 시작하지 않으며, `offline: true`와 외부 요청 abort를 둘 다 적용한다.
- 320/375/768/1440 px에서 레이아웃 폭과 모든 `details` 전개 후 가로 넘침을 점검한다. 문서 언어(ko), 유일한 h1/main, 필수 section, HOLD 고지, `noindex`·CSP, 중복 ID, 내부 앵커 존재, 외부 링크/리소스/스크립트 부재를 확인한다.
- `summary`를 키보드 **Enter**로 열고 닫으며 직접 연결된 `#n-…` 링크가 실제 내부 대상으로 이동하는지 검사한다.
- 기존 `@axe-core/playwright`에서 WCAG 2 A/AA 및 2.1 A/AA 태그로 전체 `details`를 펼친 DOM의 접근성 검사를 수행한다. Axe 실행을 위해 별도 브라우저 메모리 문맥에서만 `bypassCSP=true`를 사용하며 이 설정은 HTML 원본·사용자 브라우저·운영 서버에 반영되지 않는다.
- 출력은 브라우저 버전, viewport별 건수, 검사 PASS/FAIL 및 HOLD 상태뿐이다. **실제 한국어 콘텐츠, 원문, URL, HTML, 스크린샷은 출력·업로드하지 않는다.**

## 증거와 한계

이번 후속 작업본에서 **합성 HTML**에 대한 Chromium 기반 화면 검사: 320/375/768/1440 px 가로 넘침 없음, 기본 `details` 키보드 동작과 내부 hash 이동 확인. Node.js 신규 파일 구문 검사 수행. 그러나 현재 검증 환경에는 사용자가 생성한 위 로컬 HTML 바이트와 `@axe-core/playwright` Node 의존성이 없으므로 **이 Node 검증기를 통한 사용자의 실제 파일 검사 및 Axe는 NOT_RUN**. 새 브라우저 script 자체의 실측 성공으로 기재하지 않는다.

기존 PR #148의 **Python 3.12.10 / rdflib 7.1.4 / pySHACL 0.30.1 기반 실제 통합 실행 PASS**는 사용자 로컬 로그 근거로 보존한다. 본 브라우저 검사 PASS가 발생하더라도 그것은 UI/접근성의 **비공개 지역 범위 기술검증**이며 출처·권리·시맨틱 의미 승인, canonical 승격, 공개/배포 허가가 아니다.

외부 전문가의 승인 대기는 비공개 개발의 선행조건이 아니다(SEC-10). `rightsStatus=UNKNOWN`, `publicationDecision=HOLD`, `publishable=false`, canonical/learner Evidence 쓰기 0을 유지한다.
