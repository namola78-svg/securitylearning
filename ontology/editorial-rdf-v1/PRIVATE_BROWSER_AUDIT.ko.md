# 비공개 RDF HTML — 오프라인 브라우저·접근성 검사

상태: **개발 전용 검증 후보 / PUBLICATION HOLD**.

## 목적과 대상

이 검사는 PR #148에서 성공적으로 생성한 **사용자 PC의 로컬 HTML 파일**을 실제 Chromium 엔진에 렌더링해 화면·링크·키보드·접근성·외부 요청을 확인한다. 기존 공개 `/ontology` 및 Next.js 라우트·서버·배포는 변경하지 않는다.

로컬 파일 예(2026-10-29 사용자 성공 로그):
`C:\Users\user\AppData\Local\Temp\SL-PR148-Verified-20261029-151854.html`

**파일을 ChatGPT·GitHub·CI 아티팩트에 업로드하지 않는다.** 별도 로컬 검증기는 개인 PC의 파일을 한 번 읽어 메모리 안에서 렌더링하며 스크린샷·HTML·라벨·본문을 새 파일이나 외부 사이트에 기록하지 않는다.

## Windows PowerShell 실행

PR #148의 전체 소스와 기존 웹 의존성을 사용하는 경우, 저장소 루트에서:

```powershell
$repo = "C:\Users\user\SL-PR148-Verify-20261029-150332"
$html = "C:\Users\user\AppData\Local\Temp\SL-PR148-Verified-20261029-151854.html"
# 브라우저 검증 스크립트는 후속 Draft 브랜치의 파일이다.
# 해당 HEAD가 포함된 작업본에서 실행한다 (PR #148 원본 작업본을 덮어쓰지 않음).
Set-Location (Join-Path $repo "web")
npm ci
node .\scripts\verify-private-rdf-preview.mjs --input $html
```

명령 실행 전에 `web/scripts/verify-private-rdf-preview.mjs`가 **해당 작업본에 존재해야 한다**. 이 파일은 별도의 후속 Draft PR에만 있으며, PR #148 HEAD에서 바로 위 명령을 실행하면 파일이 없을 수 있다. 검증 전용 checkout을 새로 준비하거나 후속 PR 브랜치로 안전하게 이동한다. `npm ci`는 기존 `web/package-lock.json`을 재사용하며 Playwright/Axe 의존성을 별도로 추가하지 않는다.

Chromium 실행 파일 탐색: `CHROME_PATH` 환경변수 → Windows Chrome 설치 경로 → Windows Edge 설치 경로 → 잠금된 Playwright Chromium(설치된 경우). 사용자 PC에 Edge/Chrome이 있으면 브라우저를 별도 설치하지 않아도 된다. 필요하면 설치된 브라우저 경로를 `$env:CHROME_PATH`에 지정한다.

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
