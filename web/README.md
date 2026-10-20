# SecurityLearning synthetic learning demo

Local synthetic-data prototype for seven security and IT learning programmes. The Next.js app includes a server-only grading API for quizzes and five-/eight-item practice exams, submitted-result review, fresh retries and bounded local result lookup.

## Requirements

- Node.js 24 and npm, matching PR CI (locally validated with Node 24.19.0).
- Python 3 for the dependency-free ontology / DTO checks.
- Chromium for browser checks: install the locked Playwright browser or select an existing compatible executable with `CHROME_PATH`.

## Run locally

From the repository root:

```sh
cd web
npm ci
npm run dev
```

Open `http://localhost:3000`. No account, external service credential or database is required. Quizzes and exams submit to the app's own Next route handlers; answers are graded on the server, not from browser answer keys.

To run a local Production build instead:

```sh
npm run build -- --webpack
npm run start
```

Production mode here means a local build, not an authorized deployment. CI explicitly uses Webpack.

## Repeat the PR checks

Run web commands from `web`; the workflow is [`.github/workflows/pr-ci.yml`](../.github/workflows/pr-ci.yml).

```sh
npm ci
npm run lint
npm run typecheck
npm test
npm run build -- --webpack
npm run test:http
```

Run the ontology / DTO suite separately from the repository root:

```sh
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

On Windows, use an installed Python 3 command such as `py -3` in place of `python3`.

For browser checks, install the locked Chromium headless shell once:

```sh
npx --no-install playwright install chromium --only-shell
```

Linux hosts also need Chromium system libraries; CI provisions them with the existing `--with-deps` install option. Alternatively set `CHROME_PATH` to a compatible installed Chromium. The assessment and locale runners do not automatically discover Windows Chrome/Edge paths.

After a successful build, run:

```sh
npm run test:locale-browser
npm run test:browser:ci
npm run test:assessment-browser
npm run test:assessment-recovery
npm run test:assessment-tabs
npm run test:assessment-history
npm run test:assessment-review
npm run test:assessment-answer-check
npm run test:assessment-resume
```

`test:http`, `test:locale-browser`, `test:browser:ci` and the assessment runners start and stop their own loopback server on an available port. They default to Production mode and require the existing build. `test:browser` is the separate direct UI script: it requires an already running local server and accepts `BASE_URL`; the owned runners choose their own URL.

CI also repeats HTTP and JavaScript-disabled locale recovery in Development mode. For a local PowerShell run, set `$env:HTTP_MODE = 'development'` before `npm run test:http`, and `$env:BROWSER_MODE = 'development'` before `npm run test:locale-browser`. Remove each override with `Remove-Item Env:HTTP_MODE` / `Remove-Item Env:BROWSER_MODE` before returning to Production checks. In a POSIX shell the corresponding one-command overrides are `HTTP_MODE=development npm run test:http` and `BROWSER_MODE=development npm run test:locale-browser`.

Browser JSON reports, logs and screenshots are written beneath `web/test-results/`. CI retains browser artifacts for seven days with source identifiers/hashes. Local source manifests may be narrower outside a Git checkout; use the CI report for submitted-source evidence. A browser installation/launch failure alone does not establish an application defect; inspect the failing phase and assertion.

## Manual learning-flow check

1. Open `/exams`, select a synthetic practice exam and start it. Choose some answers and leave others unanswered.
2. Open **답안 점검**, navigate among original item numbers and use **선택 지우기**. **다음 미응답 문제로 이동** skips answered items, wraps to earlier unanswered items and is disabled when all are answered or submission is pending. This checks response status only; it does not grade or submit. Use **나중에 검토** to toggle an independent per-item review mark; **다음 검토 표시로 이동** cycles through marked occurrences. Marks restore only after an owned server lookup and are cleared for that attempt on successful submission or explicit discard. They never change answers or grading.
3. Move to a later item and reload in the same tab to recover its saved draft and last viewed item when sessionStorage is available. Unknown saved item IDs fall back to item one; position storage is best effort. After a failed server lookup, use **저장된 시도 다시 확인** to retry the same owned attempt; its original practice countdown continues. If a write is denied, the latest in-memory change remains usable but may be lost on reload.
4. **이 시도 나가기** opens a confirmation. **계속 풀기** preserves the same answers, item and countdown; **답안 지우고 나가기** clears this tab's draft without submitting or deleting the server attempt. The practice timer continues while the confirmation is open.
5. **시험 제출** or the last item's **결과 보기** opens a response/unanswered/review-mark summary. **미응답 문항 확인** or **검토 표시 문항 확인** closes confirmation, opens answer checking and focuses the next matching occurrence, wrapping in exam order. No matching items disables that action. **답안 다시 확인** returns focus to the entry button without changing the draft; **제출하고 결과 보기** sends the manual submission. The original timer keeps running and automatically submits at zero without an extra confirmation. Inspect correct/incorrect/unanswered server results, then filter the review list. Repeated questions remain separate occurrences. Open a related concept and return, or reload: the same tab restores the last filter/item only after a successful owned result lookup. Review positions are best effort and bounded to twenty results; unavailable storage leaves the controls usable.
6. Use an eligible **새 시도로 다시 풀기** link for an empty fresh quiz. Reopening the earlier result must preserve its submitted answers.
7. Reopen a submitted result from the recent list on `/exams`. If lookup fails, **다시 조회** shows a pending state until that owned server read finishes; the previous error/retry action is hidden during the request. Copying local history to a browser without that attempt's access cookie must not grant access.

## Storage and release boundaries

- Attempts and results exist only in one server process, expire 30 minutes after creation and can disappear on restart or another worker. Capacity is 128 attempts globally and 16 per creation group; this is not authenticated identity or a hard per-browser quota.
- Independent HttpOnly attempt cookies authorize server lookup/submission. Local history contains at most twenty lookup summaries; it is not a result backup or access credential.
- Browser localStorage holds editable completion/wrong/review flags and history; sessionStorage holds same-tab draft IDs/choices, the last viewed public item ID and up to twenty result-review filter/item preferences. These are convenience state, not trusted evidence or competence claims. Browser site-data controls can clear them.
- The practice countdown is a browser aid, not an authoritative exam deadline. The server separately enforces its 30-minute TTL.
- Material remains **SYNTHETIC / UNKNOWN / PROPOSED / HOLD**, with `competenceClaim=false`. There is no operational authentication, database persistence, public-content approval or production-readiness claim.
- PR CI uses `contents: read`, pinned actions and checkout credentials disabled. CI success does not authorize merge, deployment, database changes or learning-content publication. Keep the current PRs Draft.

See [the assessment contract and limitations](DEMO_ASSESSMENT.md), [canonical integration contract](../ontology/INTEGRATION_CONTRACT_V1.md), [rights gate](../CONTENT_RIGHTS_GATE.md) and [route map](../ROUTE_MAP.md).
