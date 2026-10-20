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

## Course and concept search

Use the header's **과정·개념 검색** link (shortened to **검색** on narrow screens) or open `/search`. The native GET form combines `q` with an optional `course` selector, preserves both in the URL, and works without JavaScript. Submit an empty query to browse all eligible materials; reset clears the query and selected course.

The shared loading fallback is scoped to the interactive quiz/exam routes. Search and course/concept reading wait for complete server HTML instead of inheriting a streamed fallback that needs JavaScript to reveal the result. Locale negotiation and validation gates remain unchanged.

The index includes only existing validated programme names/descriptions and concept titles/definitions, with their canonical IDs and programme names. Whitespace-delimited terms must all match; compatibility-width characters and Latin case are normalized. Catalogue ordering is retained. It does not index questions, explanations, grading keys or browser learning records. Unknown/repeated selectors and queries longer than 100 characters show a recoverable error without silently broadening results; a valid query with no matches offers a return to all materials. These are HTTP 200 search-page states, not new locale status policies. Canonical adapter failure displays no search results or raw-data fallback.

```sh
npm test -- --run tests/learning-search.test.ts
npm run test:search-browser
```

The browser runner requires the existing Production build and a compatible Chromium, owns a loopback server, and retains search-specific logs, screenshots and source hashes. Checks cover keyboard discovery, definition matching, combined scope, URL/reload/navigation/reset, 320/375/768/1440px layouts, Axe, invalid/literal-markup inputs and a JavaScript-disabled search/detail flow. CI runs it with existing minimal permissions and seven-day artifact retention. No dependency, database, grading, ownership, publication or deployment change is introduced.

Search integration follow-up: the same browser suite now runs in Production and Development. It checks back/forward restoration after a result/detail visit and a dirty-field reset. Four native cases cover 400/406 followed by ko/en selection: the existing locale policy returns to `/search` with 303, intentionally discards query/filter parameters, and then allows a fresh search without a locale loop. No return-path policy or application behavior was changed for these cases. Mode-separated `locale-recovery.json` records the four outcomes with the existing browser evidence.

## Search to concept quiz

Search for a concept, open its lesson, and choose **합성 퀴즈 풀기** under **이 개념 퀴즈**. The link selects that concept's existing synthetic question at `/quiz?question=…`; simply viewing or following the link does not create an attempt or submit an answer. Answer and submit through the existing server grading flow. The quiz's related-concept link returns to the same lesson.

Only matching public fixture/canonical question identities, concept IDs, programme IDs, prompts and choice order qualify. Five concepts currently have a question; the other four show an explicit unavailable notice without a default/related-question fallback. No new question, grading key, storage, dependency, database or publication approval is added. The search index still excludes question and answer text. CI's existing search runner exercises this flow in both modes, including keyboard, responsive/Axe, an absent question, and a native lesson link.

```sh
npm test -- --run tests/concept-quiz.test.ts
npm run test:search-browser
```

## Returning to search results

Opening a course or concept from search carries the displayed query and selected programme in a URL-only context. **검색 결과로 돌아가기** is available on the course, concept and quiz pages, including after grading. The context also follows course-to-concept, related/prerequisite concepts, concept-to-quiz and quiz-to-concept links, and survives reload or a copied URL. Returning restores the normal search form and results; reset starts a new empty search context. Tabs keep independent conditions without cookies or local/session storage.

The server accepts only a bounded `/search` destination with one `q` and one available `course`, applies the existing raw/NFKC 100-character query limit, and rebuilds a fixed local path. Foreign or non-search destinations, fragments, control characters, nested/unrecognized parameters, repeated selectors and unknown courses do not create a return link or get forwarded. Direct course/concept/quiz entry keeps its existing behavior without claiming a search origin. The context is navigation convenience and cannot authorize content, attempts or grading.

Native course/concept links preserve and restore filters with JavaScript disabled. Quizzes retain their existing interactive requirements. Existing locale error recovery still deliberately drops query parameters; this change does not alter `/locale` or that exceptional recovery policy.

```sh
npm test -- --run tests/search-navigation.test.ts
npm run test:search-browser
```

The existing browser runner checks actual grading followed by concept and direct quiz return, reset/tab isolation, direct/forged entry, and native course/concept return in both Production and Development.

The search branch integrates manual exam confirmation from assessment commit `7c28fc65fc7723aae67f942291ae062879cea0b6` onto search commit `d305f4744a2aace488640a5c2ebbfb223126cfdc`. Its additional same-tab browser group moves from searched concept/quiz to an exam, cancels submission with focus restored, grades the original quiz and returns to the exact search filters, then restores and explicitly submits the unchanged owned exam. This checks coexistence of search navigation, quiz grading and exam draft/mark/position state without adding search context to exams.

Historical Actions runs #51 (search) and #53 (assessment) cover their own source trees. Integration checks and CI must identify the new combined tree separately; those earlier successes do not validate this integration by themselves.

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

## Search-origin result and capacity recovery

A validated search context follows quiz result/recovery links, capacity notices, the exam page, local history lookup links and server-confirmed result links. The result and exam pages offer **검색 결과로 돌아가기** during loading, retry, error and success. Related concept/new quiz/new exam navigation also retains the same filters. The context remains URL-only convenience and cannot authorize a result; direct and invalid origins retain existing behavior. The fixed history fragment follows the encoded query, preserving keyboard focus at the history heading.

The focused regression files are `tests/search-quiz-recovery.test.tsx` and `tests/search-capacity-navigation.test.tsx`. `node scripts/verify-search-quiz-recovery.mjs` owns a loopback Next process and browser and covers actual group exhaustion, competing submissions, post-commit response loss, failed/pending result reads and capacity-history return in Production and Development. It reuses existing dependencies; Production requires the existing build. CI retains source-bound JSON and server logs for seven days. Manual exam confirmation/review behavior, server ownership, grading and capacity policy remain unchanged. A committed creation whose response is lost still cannot be recovered without its ID; explicit retry can allocate another slot until the original TTL.
