# Synthetic demo assessment

This implementation adds a process-local learning demo on top of PR #1 (`4efd80384d63678a6843bcb0197ba99f280cbda5`). It is not an operational assessment service or a canonical learning-evidence producer. The seven programme mappings, canonical DTO V1, existing rights gates and locale routing policy are unchanged.

## Flow

1. `/exams` selects an allowlisted five- or eight-item synthetic manifest. The eight-item demo repeats the existing five synthetic questions with distinct item IDs. No new official questions are introduced.
2. `POST /api/demo/assessments/attempts` accepts only `{ assessmentId }`. The server returns a random attempt ID and public prompts/options without grading fields. Quiz manifests are `quiz-q-1` through `quiz-q-5`.
3. The browser keeps draft choices and the last viewed public item ID in sessionStorage under the attempt ID. A refresh revalidates the attempt with the server before restoring that tab's choices and matching the saved item ID against the fresh manifest. Storage failure leaves the current in-memory interaction usable.
4. `POST /api/demo/assessments/attempts/[attemptId]/submit` accepts only `{ assessmentId, answers: [{ itemId, choice }] }`. Every expected item must occur exactly once; `null` means unanswered. The server computes the result and only then releases correct choices and explanations.
5. `GET /api/demo/assessments/attempts/[attemptId]` returns public items before submission and the stored result after submission. `/exams/results/[attemptId]` refuses review until the server returns a submitted result. Unknown, expired, restarted and unowned attempts fail explicitly; local history never fabricates a result.

The quiz uses the same server grading boundary and reveals inline feedback only after successful submission. Failed submissions preserve the selected answer and do not update learning state.

## Boundaries

- Existing synthetic answer keys and explanations moved from public `lib/data.ts` into `lib/server/demo-assessment-fixture.ts`, protected by `import "server-only"`. This separation does not establish authorship, publication rights or provenance.
- Every create, read and submission reuses the existing canonical adapter and requires SYNTHETIC, demoLabel, UNKNOWN rights, PROPOSED review and HOLD publication. An invalid, changed or withdrawn manifest fails closed with 503, including a previously submitted result. No operational mode or client-supplied evidence/publication status is accepted.
- A shared HttpOnly/SameSite=Strict cookie groups creation capacity only. Each HTTP attempt receives an independent random access key in its own HttpOnly/SameSite=Strict cookie, scoped to that attempt’s API path and limited to 30 minutes. Production mode adds Secure. Read/submit accepts only the corresponding attempt key, with server ownership and current eligibility validation; the shared group cookie is not a fallback. This is **not authenticated learner identity**. An attempt ID alone does not permit read or submit. No CORS permission is added.
- JSON mutations require matching Origin, or a trusted same-origin Referer only when Origin is absent. Opaque `Origin: null` is rejected even with a Referer. The existing native `/locale` form policy is unchanged.
- Request bodies have a 4096-byte streaming limit. Origin rejection precedes parsing. Wrong media type is 415; malformed/extra/missing/duplicate/unknown inputs are 400; unknown manifests or unavailable/unowned attempts are 404; changed resubmission is 409; unavailable data or exhausted demo capacity is 503. API responses are private/no-store and noindex.
- Same answers, including reordered answer entries, return the same stored result and submission timestamp. Changed answers cannot overwrite a submitted result.
- Storage access expires exactly 30 minutes after creation, including results, with at most 128 attempts per process and 16 per creation group. Reads, submission and matching retries do not extend this TTL. Expired entries are lazily pruned on a valid creation or a read/submit lookup; an idle process may retain their bounded memory until the next such call. Capacity exhaustion refuses new attempts without evicting another live attempt. A restart, different worker or different server instance loses access; this feature is intended for a single-process local synthetic demo. No persistence, database, identity or distributed-store guarantee is made.
- The 10/15-minute browser timer is a practice aid that submits the current draft through the same API at zero. It is not an authoritative examination deadline. The server's 30-minute expiry is enforced independently.
- Server result metadata stays SYNTHETIC / UNKNOWN / PROPOSED / HOLD with competenceClaim=false. Local completion, wrong-concept, review and twenty-entry history are editable display convenience, never trusted evidence. All submitted question IDs are marked attempted; missed/unanswered concepts become wrong and leave reviewed; a concept clears wrong only if every occurrence in that submission is correct. Reading the same retained result does not reapply state. Retrying creates a new attempt with empty choices.
- No new dependencies, database migrations, production resources, merge, deployment or content publication are included. Source-code review does not authorize publication of learning material.

## Verification

Initial feature validation: 27 new service/route tests; eight updated learning interaction tests; TypeScript; ESLint; Webpack production build; nine production browser check groups with Chromium 153.0.8010.0. The browser checks cover initial HTML/loaded scripts/API disclosure, draft recovery, pre-submission result refusal, actual HTTP source/owner/forgery rejection, server result review, keyboard/concept navigation, 320/375/1440px layouts, zero Axe violations on the result screen, idempotency, retries and quiz-to-review/wrong-answer state. Expiry and capacity use an injected clock in service tests. A changed/withdrawn manifest test verifies that existing attempts and results cannot bypass current eligibility checks.

Run from `web`:

```sh
npm test -- --run tests/demo-assessment.test.ts tests/demo-assessment-route.test.ts tests/learning.test.tsx
npm run typecheck
npm run lint
npm run build -- --webpack
npm run test:assessment-browser
```

The browser runner starts and stops its own loopback server. `BROWSER_MODE=development` selects development; default is production. `CHROME_PATH` may select an existing local Chromium. CI retains mode-separated result JSON, browser/server logs and tracked web source hashes in the assessment-browser artifact. Existing locale suites and UI checks remain in CI; this feature does not change their policies.


## Recovery follow-up

Confirmed behavior gaps and fixes (follow-up to `d68c68b10f2f408f29a3c1bd7c86d415303fcaff`):

- A submission could commit on the server while its response was lost or unreadable. The original UI stayed in the error state until manual navigation/reload. Ambiguous transport/5xx failures now perform at most one owned GET for the same attempt and assessment; only a server-confirmed submitted result is used. The client never automatically repeats POST and never grades or fabricates a local result. Each request, including response body reading, has a 15-second timeout; a timed-out submission and recovery can take up to 30 seconds together. Explicit 4xx rejections are surfaced without a recovery lookup. Expired/unowned/ineligible reads still fail closed. Inline feedback restores the selected choice from that immutable server result, so a newer local draft cannot mislabel the stored answer.
- The quiz rendered canonical page props but created its server attempt at submission time. A changed prompt, choice order or question identity could therefore grade a choice against different content. It now compares assessment/question/concept identity, prompt and ordered options before sending any answers. A mismatch preserves the choice, writes no learning history and asks for a refresh. This is a stale-presentation correctness defect; no authorization bypass was established.
- Timer-zero submission and denied sessionStorage were test gaps. Their existing behavior passes without changing the timer or storage implementation: the latest in-memory choices and explicit unanswered items submit once, and blocked storage leaves the current interaction usable. Refresh recovery still requires available sessionStorage.

Focused verification adds 22 transport/component tests and a separate five-group Production browser recovery suite. The live browser forwards an actual submission to the loopback server and aborts only its response, separately aborts a request before it reaches the server, simulates a stale quiz manifest, denies sessionStorage access, and advances the practice clock to zero. These tests preserve the original nine-group happy-path assessment suite and existing locale/UI suites in CI. Previously completed locale matrices were not rerun locally for this follow-up.

```sh
npm test -- --run tests/demo-recovery.test.tsx
npm run test:assessment-recovery
```

CI retains source hashes, browser/server logs and recovery screenshots under the assessment-recovery artifact for seven days. The HTTP, ownership, current rights, immutable result, SYNTHETIC/HOLD and release boundaries above are unchanged.


## Review queue follow-up

A confirmed display defect limited the canonical concept list to five before applying the advertised wrong-before-unreviewed priority. An incorrect result on the ninth concept (relational data model) could therefore be absent from the queue. Partition eligible concepts into wrong and remaining unreviewed groups before taking five, preserving catalogue order within each group and excluding unmapped/reviewed-only concepts. This is a display-priority fix; grading, rights and server ownership boundaries are unchanged.

Four component regressions cover a late-catalogue wrong concept, stable ordering and overlapping wrong/reviewed flags, canonical filtering and the empty state. The existing assessment browser suite now creates and grades a real owned attempt with only the ninth concept incorrect, loads its result to apply local learning state, and checks that concept appears first in a five-item review queue before and after reload. CI retains a 375px review screenshot with the existing assessment artifact.

## Multiple-tab follow-up

A confirmed availability defect existed when two tabs with no cookie created their initial attempts concurrently: each received a different shared cookie, and the later response replaced the earlier value, making one attempt unreadable (404). This was reproduced in both route tests and an actual Production browser with two cookieless requests released together. No unauthorized read or grading bypass was established.

HTTP creation now separates the capacity group from a unique attempt access key. Each attempt cookie has a distinct name, an API-only path, HttpOnly, SameSite=Strict, Production Secure, and Max-Age=1800. A sibling response cannot replace its key. The store compares the independent server-owned key for every read/submit before current manifest/rights revalidation. A global group cookie, a missing/malformed attempt cookie, or another attempt’s key cannot authorize that attempt. Neither key is placed in response JSON or local/sessionStorage. Cookie paths limit browser delivery; the secret key and server checks remain the authorization boundary.

Capacity remains 128 attempts per process and 16 per capacity group. Concurrent initial requests can form separate groups in one browser; the grouping cookie is not an authenticated identity or a hard per-browser quota, and the global bound still applies. Each access cookie expires with the existing 30-minute server TTL. The internal store namespace changed so older in-memory attempts are unavailable after this protocol change; canonical DTO V1 is unchanged.

Copied-tab changed resubmission already returned 409 without overwriting the result: that was a browser test gap. The error screen now links directly to the server result so the second tab can inspect the submitted choices without a refresh or another POST. The server GET still refuses pre-submission/unowned/expired/ineligible results; local history deduplication remains unchanged.

Focused verification adds five route/store tests and two Production browser groups. The browser checks simultaneous cookieless creation, scoped-cookie flags/expiry, independent drafts across reloads, separate outcomes, rejection from another browser, an actual same-origin popup with copied sessionStorage, immutable 409 handling, navigation to the stored selection and one local history entry. CI retains tab-specific source hashes, logs and a conflict screenshot for seven days. Existing completed locale/UI matrices were not rerun locally for this follow-up.

```sh
npm test -- --run tests/demo-tab-ownership.test.ts
npm run test:assessment-tabs
```


CI run #13 passed the new tab groups and all 133 unit tests, but the existing UI suite read the transient “학습 자료를 불러오고 있어요” heading immediately after concept navigation. Its exact selected-concept heading check now uses a bounded Playwright assertion that waits for that same expected text. The content expectation remains unchanged; a page that never renders the selected concept still fails. This is a test-readiness fix, not a change to application rendering, locale status codes or access control.

## Targeted wrong-answer retry

The wrong-answer action previously said “retry” while opening only a concept lesson. It now links to `/quiz?question=q-N` when that concept has a question in the validated canonical DTO set. A concept with no eligible synthetic question keeps its lesson link labeled “concept review”. The quiz page accepts one allowlisted public question ID; unknown, empty, repeated or markup selectors show an explicit recovery state with no question/submission control (HTTP 200 page shell). The selector supplies no content, answer key, ownership or grading authority. Locale selection and its narrow return-path rules remain unchanged; locale recovery does not preserve query parameters.

Each targeted quiz uses the existing server-only grading boundary and a fresh attempt. A correct retry clears that concept's editable local wrong flag without altering the prior immutable exam result. The selected question keys the client session so navigation back to `/quiz` clears stale answers/results. Four component regressions and two live browser groups cover canonical link filtering, no-question fallback, actual grading/state updates, client navigation reset and invalid selectors. Existing locale and recovery suites remain active; no dependency, workflow permission, database or publication changes are included.

## Dashboard local counts

The dashboard previously showed at least four concepts even with no wrong answers and displayed fixed 3.5-hour/week and active-course claims without a time/enrolment record. The summary now reports validated offered demo programmes, locally marked reviewed concepts and wrong-note concepts. Counts and wrong-note links use the same canonical concept allowlist; unknown/unmapped IDs and duplicates cannot inflate the displayed count. The wrong-note list links to the corresponding notes page and no longer claims each record came from a recent quiz. Static course-card progress remains explicitly labeled synthetic data.

Review completion is a local display flag, separate from answering correctly; marking a wrong concept reviewed does not itself clear the wrong flag. No study-time, enrolment, mastery or operational evidence is inferred. Three component regressions cover an empty browser, duplicate/unknown/unmapped records and an actual live review action. The Production assessment suite checks dashboard counts and links after a real server result, after a correct targeted retry and after reload, with before/after 375px screenshots retained by CI. No server, grading, rights, storage-schema, dependency or deployment change is included.


## Recent result lookup

The exams page now exposes the existing bounded twenty-entry local lookup history for submitted exams and quizzes. It displays known fixture titles and local submission times, not editable score summaries. Only canonical-eligible quiz IDs, UUID-v4 attempt paths and canonical ISO timestamps become links; duplicate or malformed local records are omitted. The list makes no API request or private-result prefetch. Each explicit lookup still uses the existing cookie-owned server GET with current manifest/rights checks. No answer key or access key is stored in history. Unowned, expired, restarted or ineligible results have no local fallback. The expiry notice correctly describes 30 minutes from attempt creation, rather than from submission or page load.

A confirmed component state defect was reproduced before the fix: changing the result ID left the earlier answers visible while loading or after a failed lookup, and moving from item eight to a single-item result could dereference an absent item and crash. The result component now keys its inner state by attempt ID, resetting answers, errors, retry state and item index together. Existing abort checks already ignored late old responses; that was a test gap rather than a new fix. Direct component ID-transition tests establish the defect; no unauthorized server read was demonstrated.

Focused follow-up verification adds nine component cases covering both reproduced failures, late responses, server 404/503 with forged local data, empty history, safe paths/dates, deduplication, canonical filtering and no eager API reads. A separate two-group Production history browser suite checks actual owned exam/quiz reopening, keyboard operation, 320/375/1440px layouts and Axe, then copies local history with forged perfect scores into a browser with no access cookies and verifies repeated 404s without POST or cached answers. The existing server expiry/rights/ownership, locale and grading matrices remain in CI and are not repeated locally for this follow-up.

```sh
npm test -- --run tests/demo-result-navigation.test.tsx tests/demo-history.test.tsx
npm run test:assessment-history
```

CI retains history-specific screenshots, source hashes and browser/server logs for seven days. Grading, access cookies, POST source checks, canonical DTO V1, dependencies and release/publication boundaries are unchanged.

## Hero text readability

The dashboard hero description and duration caption used grey `#53677d` on blue `#274c7d`. Browser-computed contrast was 1.492:1 against the declared solid surface and 1.399:1 at the white-gradient endpoint. The new Development browser assertion reproduced the failure on the previous source after restoring a missing local Chromium executable from the already cached package. Browser-launch failure was an environment problem; the measured low contrast was a CSS defect.

Change only those two foreground colors to `#e7eff8`. Production browser measurements improved to 7.491:1 on the solid surface and 7.025:1 at the gradient endpoint, consistently across all eight checks. The existing UI browser suite now measures both computed opaque sRGB text colors at 320, 375, 768 and 1440px using relative luminance and the 4.5:1 normal-text target in [WCAG 2.2 SC 1.4.3](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html). It checks the declared card surface and maximum white-gradient endpoint, retains all eight numeric measurements in `hero-contrast.json`, and captures 320/1440px card screenshots for decorative-layer visual review. Existing responsive, keyboard and Axe assertions remain active. This follow-up changes CSS, its browser regression and this document, with no dependency or workflow changes.


## Filtered result review and direct retry

The submitted-result screen now offers all, incorrect and unanswered review lists with server-derived counts. Filtering keeps the original item numbers and distinct occurrences of repeated questions. Previous/next controls move within the selected list; changing the filter starts at its first item. A zero-item list offers an explicit return to all items, and changing the attempt ID resets the filter with the other result state. These are additions to the learning flow, not newly established authorization or grading defects. Filter button foreground/background colors change together without a background-color transition, avoiding the transient contrast loss found by Axe during implementation. Filtering makes no API call, grades no answer, and writes no completion/wrong/review/history state.

The current item offers a fresh quiz link only when its public question ID, canonical question ID and concept match a known synthetic quiz and the server page's current canonical question allowlist. Opening the link starts with no selected answer; the existing quiz creates a new attempt and server-grades only after submission. The prior server result remains immutable, and reopening its retained history does not reapply old local wrong flags. Neither a filter nor a link grants result access or content eligibility. Expired/unowned/ineligible server lookups still render no review items.

Eight new component cases cover original numbering, repeated-question occurrences, stored selections and null answers, filter/index reset, zero-item recovery, direct-link eligibility/identity and rejected lookup. Five existing result-navigation cases were rerun because the changed component owns those state transitions; the completed locale/grading matrices were not repeated locally. A separate two-group Production review suite uses a real eight-item result, filters with keyboard controls, retries its repeated wrong item through a fresh server-graded quiz, verifies the old server result is unchanged, and checks empty filters, state/history preservation, 320/375/1440px layouts and Axe. CI retains screenshots, source hashes and logs for seven days.

```sh
npm test -- --run tests/demo-result-review.test.tsx tests/demo-result-navigation.test.tsx
npm run test:assessment-review
```

Canonical DTO V1, access cookies, POST source validation, current rights/manifest checks, SYNTHETIC/HOLD metadata, dependencies, and release boundaries are unchanged.


## Optional in-progress answer checking

The exam toolbar now opens an optional, inline answer-check panel with answered/unanswered counts and one navigation button per original item. Choice zero counts as answered, repeated canonical questions retain distinct item IDs, and the panel never grades, reveals answer keys or changes local learning history. Selecting an item leaves the panel open and updates the current-item indication. Closing it returns to the unchanged exam controls; the existing explicit submission and practice-timer behavior remain available.

A selected answer can be cleared back to unanswered. Only that item is removed from the in-memory and available sessionStorage draft; a later manual or timer submission sends an explicit null through the existing server grading API. Checking, clearing and item navigation are disabled while a submission is pending. A failed draft write retains usable in-memory choices and shows an explicit refresh-risk message instead of promising recovery of the latest change. An older saved draft can remain after a denied write; refreshing cannot preserve unsaved changes. This is display/persistence feedback, not a new persistence or server-identity guarantee.

Seven new component cases cover zero-valued choices, original/repeated-item navigation, clearing only the current item, same-attempt remount recovery, the exact manual null payload, denied writes, pending-submission controls and the all-answered/close state. The existing timer-zero component case was rerun because this change affects its draft input. Other completed local locale/grading matrices were not repeated. A separate two-group Production browser suite performs actual checking/clearing/reload/manual submission, then denies writes after saving a choice and verifies timer zero submits the latest cleared in-memory draft once rather than restoring the stale stored choice. Keyboard operation, 320/375/1440px layouts, Axe, logs, screenshots and source hashes are retained in CI.

```sh
npm test -- --run tests/demo-answer-check.test.tsx
npm run test:assessment-answer-check
```

These are additions to the synthetic practice flow. Server ownership, source/body validation, current canonical/rights checks, DTO V1, immutable results, SYNTHETIC/UNKNOWN/PROPOSED/HOLD, dependencies and the no-release boundary remain unchanged.


## Retrying an initial exam lookup

An initial owned-attempt lookup could fail transiently while its local draft remained intact, but the exam chooser offered no in-place retry: a refresh was needed to try restoration again. This was a recovery-flow availability gap; no unauthorized read or grading bypass was demonstrated. The chooser and pre-start screen now retain a separate restoration notice with an explicit retry action. Each retry reruns the owned server GET and existing current eligibility checks; it does not create an attempt, post answers or infer a server result from storage. A successful in-progress read restores the saved draft; a submitted read opens the immutable server result and applies retained history once. The original creation time/practice deadline and server TTL are unchanged.

Pending recovery shows the existing loading state. A failed retry retains the exact active ID/draft and remains available. The existing abort guard ignores a late response after unmount. Starting a fresh demo still begins with empty answers and clears the restoration notice only after successful creation. A 404/503 response continues to reveal no local questions/results; those initial-rejection behaviors already passed before this fix and received test coverage rather than a new authorization fix.

Six component cases cover transient failure followed by in-progress/submitted recovery, repeated server failure followed by success, an aborted late result and initial 404/503 rejection. Four failed on the old missing-retry UI; two rejection cases already passed. A separate two-group Production browser suite aborts an initial real owned lookup after saving two answers, retries via keyboard, confirms the same attempt/draft and original remaining time, and verifies one timer submission at the original deadline. A browser with a copied active ID/draft but no access cookie receives 404 on both initial and retry reads, writes no learning history and leaves the owner's attempt in progress. Responsive 320/375/1440px layouts, Axe, screenshots, logs and source hashes are retained in CI. Completed local locale/grading matrices were not repeated.

```sh
npm test -- --run tests/demo-resume.test.tsx
npm run test:assessment-resume
```

Ownership cookies, POST source/body checks, current canonical/rights validation, DTO V1, SYNTHETIC/UNKNOWN/PROPOSED/HOLD, dependencies and the no-release boundary remain unchanged.


## Last viewed exam item

A restored draft previously always opened item one, even after the learner navigated elsewhere. Item navigation now saves a public item ID per attempt. Only a fresh, successful owned in-progress server read may restore its position; an absent, unknown or unreadable value falls back to item one. Repeated canonical questions keep their distinct occurrence IDs. Stored position supplies no content, score, timer, access credential or rights decision. Navigation never creates/submits an attempt or writes learning history.

All jump, previous/next and answer-check controls use the same guarded navigation. Position writes are best effort: a denied write leaves current navigation and draft choices usable, while a later reload may restore the older saved position. Leaving or completing an attempt clears its position alongside its draft; another attempt's records remain separate. A fresh attempt starts at item one. The original practice deadline and server expiry do not change.

Eleven added component cases cover repeated occurrences/choice zero, all navigation controls/remount, fresh-manifest identity resolution, pending authorization, invalid values, denied reads/writes and per-attempt cleanup/fresh creation. Four component cases failed on the previous always-first implementation; passing invalid-value/storage cases are regression coverage, not security defects. Existing 404/503 and submitted-result recovery cases also carry position data to check rejection and cleanup. The existing restoration browser suite adds one Production group for owned reload, original timer, keyboard/check navigation, tampered positions, denied position writes, exact server-submitted answers and cleanup. Layouts at 320/375/1440px and Axe are checked with a retained 375px screenshot. Existing browser reload assertions now expect the saved item and still check earlier answers.

```sh
npm test -- --run tests/demo-resume.test.tsx
# POSIX: run only the new browser group locally; default/CI runs all restoration groups.
RESUME_CASE=position npm run test:assessment-resume
```

The selector accepts `all`, `position` or `leave`; CI rejects filtered selection. Completed local locale/grading matrices were not repeated. Server ownership, canonical/rights checks, DTO V1, SYNTHETIC/UNKNOWN/PROPOSED/HOLD and release boundaries are unchanged.


## Server request body lifecycle

The two JSON mutation handlers retain same-origin validation and the 4096-byte limit, and now bound body reading to **10 seconds total from reader acquisition**, independently of the client's 15-second request/response timeout. Receiving another chunk does not reset this deadline. This is a body-read limit, not an overall connection, header, routing or grading deadline.

A stalled/slow body returns `408 BODY_READ_TIMEOUT`; an observed request abort returns `400 REQUEST_ABORTED` when a response can still be delivered. Both paths leave the attempt store untouched. A transport already disconnected cannot receive an error response; a completed submission is not rolled back by a later client abort. Stream errors retain `400 INVALID_JSON`, and oversize data retains `413 BODY_TOO_LARGE`.

Every acquired reader releases its lock and removes its timer and abort listener on completion or failure. Failed reads request source cancellation without awaiting it, handling rejection locally. A pending source cancellation cannot hold up an error response, although the application cannot force arbitrary custom source cleanup to complete. The Node adapter may close an interrupted transport before an error is delivered.

Next.js 16.4.0's Node adapter propagates premature response close through an AbortSignal. Node also errors incomplete/disconnected incoming request streams. Actual disconnection and fetch cancellation released the old handler in loopback testing; the missing application deadline did not establish a service-denial exploit. Node 24's HTTP defaults (`requestTimeout=300000`, `headersTimeout=60000`, `timeout=0`, `connectionsCheckingInterval=30000`) provide a separate, much longer receiving boundary. Header and post-response keep-alive timeouts do not replace a body-read deadline. `maxDuration` is deployment-platform metadata, not a standalone body cancellation mechanism.

Focused regression commands (after the existing locked install):

```sh
npx --no-install vitest run tests/demo-body-lifecycle.test.ts
npm run build -- --webpack
node scripts/verify-demo-body-lifecycle.mjs
HTTP_MODE=production node scripts/verify-demo-body-lifecycle.mjs --cli
HTTP_MODE=development node scripts/verify-demo-body-lifecycle.mjs --cli
```

The 12 route cases cover partial-body stalls, total deadlines under trickling, independent abort signals, already-aborted bodies, EOF/abort ordering, exact 4096-byte success, source errors, and pending/rejected cancellation cleanup. They observe store calls only to prove interrupted reads do not create or submit; existing ownership and grading tests are reused unchanged.

The loopback harness runs a test-only custom Next Production server to observe handler return alongside TCP events, without adding product diagnostics. It checks three stalled/trickled create/submit requests, TCP reset, premature EOF, real fetch abort, subsequent healthy creation, and an accelerated Node-only receiving-timeout control. Node's five-minute default is inspected, not waited out. `--baseline` observes the original handler for 11.5 seconds and expects the first three requests to remain pending; it is for reproducing the pre-patch source only. CI runs the patched harness and retains its JSON evidence for seven days. No public server, deployment or database is involved.

References: [Node HTTP server timeouts](https://nodejs.org/docs/latest-v24.x/api/http.html#serverrequesttimeout), [Next maxDuration](https://nextjs.org/docs/app/api-reference/file-conventions/route-segment-config/maxDuration). The installed Next adapter and start-server sources were checked alongside these documents.


## Confirming exam exit

The explicit exam-exit action previously cleared this tab's active ID, draft and last item immediately. It now opens an inline confirmation before the existing best-effort cleanup. Continuing preserves the current question, choices and original practice deadline. Discarding clears only the current attempt's convenience records and returns focus to the exam chooser; it neither submits nor deletes the server attempt. Other attempts' records stay separate, and the existing server TTL still applies. This reduces accidental draft loss; no authorization bypass was identified. It does not add a browser-wide unload/navigation guard or server persistence.

The confirmation is a labeled, described non-modal region with focus on opening, keyboard access to both actions, focus return on continuing and explicit destructive wording. The practice timer keeps running, with visible automatic-submission guidance. Both actions are disabled during a pending manual or timer submission, and the discard handler also checks the existing submission lock. The timer submits the current draft once through the unchanged owned server API even when the region is open.

Four focused component cases failed before implementation and now pass: continue/no writes with focus and saved zero choice; per-attempt discard without server mutation; pending-submission exclusion; original-deadline automatic submission while confirming exit. The existing position-cleanup case now explicitly confirms discard. The restoration browser suite adds two groups for actual cancel/reload/discard/fresh start and timer/submission overlap. Keyboard/focus behavior, Axe and 320/375/1440px layouts are checked, with a 375px confirmation screenshot. Existing UI/assessment flows now explicitly confirm their intended exit.

```sh
npm test -- --run tests/demo-resume.test.tsx
# POSIX: only the two new exit groups locally; default/CI runs all five restoration groups.
RESUME_CASE=leave npm run test:assessment-resume
```

`RESUME_CASE` now accepts only `all`, `position` or `leave`; CI still requires `all`. Only the new browser groups ran locally; completed locale/grading matrices were not repeated. No dependency, server API, access/rights gate, canonical DTO V1, SYNTHETIC/UNKNOWN/PROPOSED/HOLD or release-boundary change is introduced by this UI follow-up.


### Standard CLI entry points

The same harness also starts the installed CLI directly, bound to `127.0.0.1` on a reserved ephemeral port: `next start` for Production and `next dev --webpack` for Development. Each CLI run checks five transport outcomes: stalled create, stalled submit, trickled create, incomplete EOF, and subsequent healthy creation. Slow requests must return `408 BODY_READ_TIMEOUT`, set no capability cookie and close their connection between 9 and 11 seconds after connection initiation; the warm route is compiled before timing. The incomplete upload must terminate with Node's HTTP 400. Both CLI suites run in CI after the Production build, without changing application code or HTTP server settings.

Reports distinguish `entry=next-cli` / `observability=transport only` from the existing custom server's handler events. CLI connection closure alone does not prove every internal resource was released; the twelve route tests and custom-server return events provide that separate evidence. Custom-only TCP reset, fetch abort and the accelerated Node timeout control are not counted as CLI observations. The three reports (`after-wire.json`, `cli-production-wire.json`, `cli-development-wire.json`) are retained together. This adds entry-point coverage, not a production-load or hosted-platform test.


### Development module error identity

The CLI expansion reproduced an existing Development-only classification error: after warming the create route, a JSON submit to a valid but missing attempt UUID returned `503 DEMO_UNAVAILABLE` instead of the intended `404 ATTEMPT_UNAVAILABLE`. Invalid UUIDs still returned 404. Module-reevaluation coverage independently reproduced the same mismatch: the process-local store retained the earlier module's `DemoError` constructor, while the reloaded HTTP boundary used a different constructor for `instanceof`.

The error constructor now shares process-local lifetime with the retained store. HTTP classification still requires a trusted constructor instance; matching `status`/`code` fields on an ordinary error remain insufficient. The two focused tests cover the reload mismatch and preserve the unknown-error 503 behavior; they add no new ownership or grading matrix. Both real mutation routes are warmed before timing; each runner records and checks their 400/404 error bodies, so a Development classification regression fails setup rather than being hidden by a malformed-ID warmup.

Apply this constructor change with a fresh Development process. It does not migrate an already-running pre-fix store, persist attempts, add identity or change eligibility/rights authority. Existing process-local expiry/restart limitations and SYNTHETIC/HOLD policy continue to apply.


### Native client response-body lifecycle verification

`node scripts/run-browser-ci.mjs assessment-client-lifecycle` runs five focused Chromium cases without advancing a fake clock: a committed POST whose successful JSON response stalls, caller cancellation after GET response headers, a stalled POST response followed by a stalled recovery GET, an explicit 404 whose error body remains incomplete, and a real creation-capacity 503 with incomplete body. These exercise the actual client's 15-second request/body deadline and single-GET recovery rule, reusing the existing server's synthetic fixtures rather than recreating grading or ownership matrices.

A test-only loopback bridge forwards real API calls/cookies to the owned Next server, rewriting Origin only for that bridge's own source. It buffers a bounded upstream response, sends its real status/headers and a JSON prefix, then withholds EOF. The upstream submission completes before that downstream fault; aborting the browser read does not roll it back. The existing client TypeScript source is type-erased with the locked TypeScript compiler and imported as an ES module in Chromium. Native fetch, response streams, timers and AbortSignal run unchanged; this isolates the transport helper, while existing UI suites cover the bundled screens.

`client-lifecycle.json` records source/executed-JavaScript hashes, compiler version, real elapsed times, API call counts and proxy close events. Observations are snapshotted before harness cleanup so a context closed by the test cannot masquerade as client cleanup. No cookies, access keys, answer keys or full results are written to this report. The fixture and bridge are confined to the test script; no product route, dependency, database or publication policy is added. The original client passed the first three cases but rejected a 404 without closing its incomplete response body during the following three-second observation. Clearing the timer and removing the caller listener did not cancel that fetch. `demoRequest` now also aborts its internal controller in `finally`, releasing unread error bodies without awaiting their completion. Already-consumed successful responses and prior aborts remain safe; status handling, the 15-second per-request limit and single-GET/no-second-POST recovery policy are unchanged. A completed upstream submission is never rolled back by this cleanup.


## Continuing result review

Reopening a submitted result previously reset review to the complete list's first item. The same tab now remembers the last selected filter and public item ID independently for up to twenty results, evicting the oldest interacted preference when necessary. Related-concept navigation/return and reload can resume a distinct repeated occurrence. A result without a saved preference still starts with all items at item one; switching filters still selects that filter's first item. An intentionally empty filter remains recoverable through the existing full-list action.

Preferences contain only attempt ID, filter and item ID. They supply no answer, score, explanation, URL, authority or evidence. A fresh successful owned submitted-result lookup precedes preference application; its current item/outcome list validates the saved item and filter. Unknown/mismatched values fall back to all items at item one. A pending/rejected/non-submitted read never reconstructs a result from storage. Existing owned reads/current rights checks and deduplicated learning history remain authoritative.

Storage is best effort: blocked reads fall back to the initial view and blocked writes preserve usable in-memory filtering/navigation, while reload may restore an older saved preference. This is a navigation improvement, not a persistence or authorization fix. Empty/malformed preference records do not grant access, and no server mutation or learning-state update is performed by filtering/navigation. Preferences are bounded and separate from active-exam drafts; results still expire under the existing server policy.

Nine added cases cover repeated-item/filter remount, separate result preferences and empty filters, invalid/mismatched values with forged grading fields, denied reads/writes, pending/server 404/503 rejection and the twenty-result metadata-only bound. Two restoration cases failed before implementation; existing rejection/invalid-value behavior already passed. All seventeen review-filter cases and five result-navigation cases passed locally. The existing browser suite adds one Production group for actual concept return, delayed owned reload, copied-cursor rejection, blocked writes, unchanged immutable result/history, keyboard, 320/375/1440px layouts and Axe, retaining a 375px restored-review screenshot. Its existing reopen assertion now expects that result's saved filter/item while retaining fresh-result isolation checks.

```sh
npm test -- --run tests/demo-result-review.test.tsx tests/demo-result-navigation.test.tsx
# POSIX: only the new browser group locally; default/CI runs all review groups.
REVIEW_CASE=resume npm run test:assessment-review
```

The browser selector accepts `all`, `resume` or `retry`; CI requires `all`. Completed local locale/grading matrices were not repeated. No dependencies, server API, ownership/rights checks, canonical DTO V1, SYNTHETIC/UNKNOWN/PROPOSED/HOLD or release boundaries change.


## Result lookup retry feedback

After a failed result lookup, the retry action previously left the old error and retry button visible while another GET was in flight. The result screen now clears that error when retry begins, marks its panel busy and exposes the existing loading message as a status. The retry action is absent until the request settles, so the pending screen cannot initiate duplicate retries. A successful owned submitted-result read restores its validated review preference; a rejected or non-submitted read exposes no stored result and returns to an actionable error. The existing per-attempt abort guard, timeout, GET-only retry and history deduplication remain unchanged. This fixes feedback/interaction behavior, not an authorization defect.

Three focused component cases failed before the change and now pass: delayed owned success with restored review position and one history entry; repeated 404; repeated 503. They check pending status/busy state, no stale error/action or result while waiting, exact GET counts and unchanged preferences/history on rejection. Completed local matrices were not repeated. One new Production browser group delays a real owned retry after an aborted initial lookup, then delays an unowned retry that again receives 404. It checks keyboard operation, request counts, pending/no-fallback behavior, unchanged server result, 320/375/1440px layouts and Axe, with a retained 375px pending-panel screenshot.

```sh
npm test -- --run tests/demo-result-navigation.test.tsx -t 'result retry pending state'
# POSIX: only the new retry group locally; default/CI runs all four review groups.
REVIEW_CASE=retry npm run test:assessment-review
```

The selector accepts `all`, `resume` or `retry`; CI requires `all`. No dependency, server API, ownership/rights policy, canonical DTO V1, SYNTHETIC/UNKNOWN/PROPOSED/HOLD or release boundary changes.


## Capacity, expiry and concurrent admission

The bounded store's capacity check and insertion, and its first-result/signature write, are synchronous in one JavaScript isolate. HTTP body reads may overlap, but each completed body reaches that synchronous operation in order. No additional lock is needed for this current implementation; this is not a distributed/multi-worker guarantee. Pending bodies do not reserve attempt slots. The 128-entry store limit does not bound the number of in-flight HTTP requests or provide rate limiting. The client-editable grouping cookie supplies a 16-entry group quota, not an authenticated learner/browser identity or an abuse-prevention claim.

Seven focused route/store cases retain the actual defaults (128 global, 16 per group, 30-minute creation TTL). Explicit stream gates overlap 24 creates in one group, twelve creates at one remaining global slot, a delayed body overtaken by another create, and twelve conflicting submissions while full. They verify exact admission counts, no eviction of live entries, identical first-committed results and 409 for the other submission body. A separate injected **store clock** covers queued creation at the exact expiry boundary, preservation of a younger entry, non-sliding TTL under reads/submission/retry, and a submit whose body completes after expiry. Request timers are not advanced, and no new grading or authorization matrix is implemented.

The Production wire harness starts a fresh test-only custom Next server on an ephemeral loopback port and sends real Node HTTP requests with all but the final body byte. It waits for every request's server-entry event before releasing each wave: 24 creates admit sixteen and reject eight; after filling to 127 entries, eight partial creates reserve no slot, one complete create takes the last slot, and all eight late bodies receive 503 without capability cookies. At full capacity, twelve overlapping submissions return six identical first-result responses and six conflicts. Existing attempts remain readable. It uses native HTTP/timers, no browser, a bounded 158 mutation requests, and no external URL, test product route, database or dependency. This is a focused admission check, not a load benchmark or hosted-platform verification.

```sh
npx --no-install vitest run tests/demo-capacity-lifecycle.test.ts
npm run build -- --webpack
node scripts/verify-demo-capacity.mjs
```

CI runs both the focused file in the existing Vitest suite and the wire harness after the Production build. The latter writes `capacity-wire.json` alongside the existing body-lifecycle artifact, with HEAD/checkout identities, relevant source hashes, runtime defaults and count summaries; no capability cookies, access keys, answer keys or full results are retained. All seven focused cases and three wire groups passed on the existing implementation. They add regression coverage; this follow-up did not reproduce a capacity/expiry race requiring a runtime patch. SYNTHETIC/UNKNOWN/PROPOSED/HOLD, the 4096-byte/Origin/ownership boundaries and Draft/no-release policy remain unchanged.


## Next unanswered exam item

The optional answer-check panel now offers **다음 미응답 문제로 이동**. Starting after the current item, it selects the next item without a choice and wraps through original manifest order. If the current item is the only unanswered item, it stays there. Numeric choice zero is answered; repeated canonical questions retain distinct item IDs. The action is disabled when all items are answered or submission is pending, and its handler also respects the existing submission lock.

Movement uses the existing item-navigation helper and best-effort position storage. It changes no answers, timer, server state, learning history, grade or explanation. Existing manual and timer submission remain available, including unanswered choices. Clearing an answer re-enables the action. The panel's original numbered navigation controls stay intact. This adds navigation convenience; no security defect was identified.

Three new component cases failed before implementation and now pass: zero-valued choices/repeated occurrences with unchanged draft; wrap/current-only/all-answered/clear behavior; pending-submit exclusion with exact original answers. All ten directly affected answer-check cases passed. One new Production browser group performs the real eight-item flow, verifies a saved sixth-item position after owned reload, completion/clear/wrap/current-only behavior and disabled pending navigation, then checks the unchanged submission choices. Keyboard, 320/375/1440px layouts and Axe are checked with a retained 375px panel screenshot. Existing panel counts still assert eight numbered item buttons separately from the new action.

```sh
npm test -- --run tests/demo-answer-check.test.tsx
# POSIX: only the new group locally; default/CI runs all three answer-check groups.
ANSWER_CHECK_CASE=unanswered npm run test:assessment-answer-check
```

The selector accepts only `all` or `unanswered`; CI requires `all`. Completed local locale/grading matrices were not repeated. No dependencies, server API, ownership/rights checks, canonical DTO V1, SYNTHETIC/UNKNOWN/PROPOSED/HOLD or release boundaries change.

The first combined CI run (#42) exposed one remaining legacy five-item assertion that counted every answer-check button, including the newly added action. The assertion now selects only the numbered item-navigation buttons, preserving the five-item check. This was a test-selector compatibility failure, not a product or authorization defect; the complete three-group answer-check suite was rerun after the correction.

## In-progress exam review marks

The current item offers a **나중에 검토** toggle with a visible check, active styling and `aria-pressed`. The optional answer-check panel shows a mark count and marks on original numbered item controls; marked controls expose the state in both their accessible name and description. **다음 검토 표시로 이동** searches after the current occurrence and wraps. A sole current mark stays selected; no marks disables navigation. Answered and unanswered items can both be marked, and repeated canonical questions remain independent occurrences.

Marks are separate same-tab convenience data under `securitylearning-demo-marks-v1:<attemptId>`. Read them only after the existing successful owned server lookup. Accept at most 2048 characters and a string array no longer than the freshly authorized manifest; normalize duplicates and discard IDs absent from that manifest. Malformed, wrong-typed, excessive or unreadable lists restore no marks. Mark IDs are public item IDs only; marks do not restore question content, authorize attempts, submit, grade, change answers or write learning history. A copied marks record cannot bypass the server's 404 refusal.

Mark writes are best effort. A denied write keeps usable in-memory marks and explicitly warns that the last change may be lost on refresh; an older saved list can return after reload. Successful submission and explicit discard clear only that attempt's marks through the existing convenience cleanup. New attempts start without marks. Toggling and marked-item navigation are disabled during pending submission and respect the synchronous submission lock. No server runtime, ownership/cookie, canonical/rights, DTO V1, dependencies, audio, database or SYNTHETIC/HOLD policy changes.

Focused validation adds seven component cases: four new interaction scenarios were observed failing before implementation (missing action); three malformed/type/count cases add coverage rather than establish a security defect. The directly affected answer-check and restoration files pass **38/38 cases**. Existing locale/grading matrices are not repeated locally. The new real-Production-browser group covers repeated occurrences, keyboard wrap/reload, copied-mark refusal, denied writes, pending controls, exact submitted answers, 320/375/1440px layouts and Axe; its 375px mark-panel screenshot is retained.

```sh
npm test -- --run tests/demo-answer-check.test.tsx tests/demo-resume.test.tsx
ANSWER_CHECK_CASE=marks npm run test:assessment-answer-check
```

The default runner retains all four answer-check groups. Local `unanswered` and `marks` selectors are rejected in CI, as are unknown selectors. Completed local matrices are reused; full current-source CI remains required. No merge, deployment or publication is authorized by these checks.


## Capacity refusal feedback

A known creation-capacity rejection now explains that new demos cannot currently be created and offers the existing stored-attempt/recent-history flows. The notice focuses on arrival, retains quiz choice zero and existing exam drafts/positions/marks/history, and explains creation-time expiry without claiming that submitting or leaving immediately frees a slot. Retrying remains an explicit learner action; there is no automatic creation retry, quota reset, record deletion or attempt enumeration.

The same 503 JSON error body is retained. Only a trusted `DEMO_CAPACITY_REACHED` failure adds the public `X-Demo-Error: DEMO_CAPACITY_REACHED` header. The client uses it only for the creation POST, without reading an error body, and still aborts its private controller in `finally`. A missing/unknown header or other status keeps the existing generic feedback. Reads and submission 503s keep their prior error/recovery behavior, including the one-owned-GET/no-second-POST rule. No counts, keys, internal exception messages or authenticated-user claim are exposed by this header.

The quiz links to `/exams` for stored-attempt lookup and `/exams#demo-history-title` for the existing validated local lookup list. The exam notice uses that page's history anchor; if initial restoration previously failed, it replaces the earlier recovery notice with one retry action for the same active ID. That action performs the existing owned GET and restores only server-confirmed content. The history heading explicitly receives focus on fragment arrival/hash changes, with listener cleanup on unmount; the local history action uses a native same-page anchor. Installed Next hash navigation scrolls without changing focus. Existing practice deadlines and automatic-submission behavior still apply when an in-progress exam is restored. Local history remains editable navigation metadata, with no result or ownership fallback.

Nine added client/component cases cover header-only rejection with an incomplete body, guarded classification, unchanged read/submission recovery, choice/draft preservation, one saved-attempt action, fixed navigation links, explicit successful creation retry and distinct generic 503 feedback. Four failed before this feature; the other five preserve existing boundaries. Two additional history-fragment cases failed before explicit focus handling and now cover route arrival, same-page navigation and listener cleanup. Existing capacity route/wire checks now also require the response header, and the native client lifecycle suite adds a fifth group that fills a real sixteen-entry group and rejects an incomplete 503 response promptly.

The focused browser suite seeds the actual synthetic API to its existing per-group limit. Its two groups cover quiz refusal followed by an owned recent-result lookup, and exam refusal followed by retry of a retained owned draft. They assert no additional creation/submission from the new actions during these unexpired practice sessions, unchanged saved records, keyboard/focus behavior, 320/375/1440px layouts and Axe; two 375px notice screenshots are retained. The loopback source and native-client manifests identify the exact checked source. This improves feedback rather than changing admission, identity, grading or rights authority.

```sh
npx --no-install vitest run tests/demo-capacity-feedback.test.tsx tests/demo-capacity-lifecycle.test.ts tests/demo-history.test.tsx
npm run build -- --webpack
node scripts/verify-demo-capacity.mjs
node scripts/run-browser-ci.mjs assessment-capacity-feedback
node scripts/run-browser-ci.mjs assessment-client-lifecycle
```

No dependency, database, deployment, storage schema, quota, TTL, DTO V1, 4096-byte/Origin/ownership, SYNTHETIC/UNKNOWN/PROPOSED/HOLD or release-boundary change is introduced. Concurrent exam review-mark and next-unanswered changes are retained.

## Manual exam submission confirmation

Both manual exam entry points (**시험 제출** and the last item's **결과 보기**) now open a focused inline **현재 답안을 제출할까요?** section. The section shows current answered, unanswered and review-mark counts; it does not grade or claim correctness. **답안 다시 확인** closes it and returns keyboard focus to the invoking control without changing answers, marks, the saved item, the original deadline or server state. Editing remains available before a submission starts, so counts reflect the current draft. The ephemeral confirmation is not restored after reload. Exit and submission confirmation close one another.

Only **제출하고 결과 보기** starts a manual submission. Unanswered choices remain allowed and serialized as null; the existing synchronous submission lock prevents duplicate mutations, and pending submission disables confirmation, cancel, editing, navigation and exit. Explicit rejection restores usable controls with the unchanged draft and no local result/history fallback. The existing ambiguous-result lookup and immutable server grading policy are unchanged.

Opening confirmation never pauses or restarts the original practice countdown. Timer zero uses the existing direct automatic submission boundary without another click, including while confirmation is open. A pending automatic request blocks both confirmation actions. The timer remains a practice convenience, not an authoritative exam deadline.

Five new component scenarios failed before implementation and pass afterward: both invoking controls and focus/no-write cancellation, pending duplicate exclusion with explicit rejection, timer expiry while confirmation is open, and exclusive exit/submission intent with refreshed counts. The five directly affected component files pass **82/82 tests**. Existing manual-submit harness actions now explicitly confirm while retaining their grading, failure/recovery and ownership assertions; ownership/grading/recovery checks remain. Exit-pending coverage now checks the disabled exit entry because the two confirmation sections are exclusive.

Two new owned Production browser groups pass locally on Chromium 153.0.8010.0. They cover an eight-item repeated-occurrence draft with choice zero and marks, keyboard cancellation/reload with the original countdown, a controlled 404 rejection followed by an explicit real-server retry, exact unchanged answers and one history entry. The second leaves confirmation open at timer zero, holds the actual POST, verifies disabled confirmation/cancel/exit and releases exactly one unchanged submission. Keyboard/focus, 320/375/1440px layouts and Axe pass; the normal and timer-pending 375px confirmation screenshots were visually checked.

```sh
npm test -- --run tests/demo-resume.test.tsx tests/demo-answer-check.test.tsx tests/demo-recovery.test.tsx tests/learning.test.tsx tests/demo-capacity-feedback.test.tsx
RESUME_CASE=submission npm run test:assessment-resume
```

Default CI retains all seven restoration/confirmation groups; local selectors are rejected in CI and unknown selectors fail. Only the two new browser groups ran locally; completed locale/grading matrices were not repeated. Changed-file ESLint, TypeScript and Webpack Production build pass. No server API, ownership/cookie, current rights/canonical DTO V1, capacity, dependencies, database, audio or SYNTHETIC/HOLD policy changes; no merge, deployment or publication. The parallel capacity-refusal feedback and history-focus follow-up are preserved.

## Return from submission confirmation to unfinished review

The submission summary now offers **미응답 문항 확인** and **검토 표시 문항 확인** after the existing cancel/submit actions. Each closes confirmation, opens the optional answer-check panel and moves to the next matching occurrence after the current one, wrapping in original exam order. A sole current target stays selected. No matching item disables the action. Choice zero remains answered; repeated canonical questions keep independent occurrence IDs.

After the committed item change, focus moves to the question heading and the heading scrolls to the center, clear of sticky navigation. The pending-focus intent is consumed once, including when the index and open check panel do not change, so later answer/timer renders do not steal focus. Existing ordinary cancel behavior still returns focus to its invoking submit button.

These return actions change only the public saved cursor and local view state; they preserve the exact answers/marks and make no API request, submission, grading or learning-history write. Position storage remains best effort. Both actions use the existing synchronous pending-submission lock and are disabled during manual or automatic submission. The original countdown continues; server grading, immutable results, ownership/cookies, current canonical/rights gates and SYNTHETIC/HOLD remain unchanged.

Four new interaction regressions were observed failing on the previous source because these actions did not exist. The directly affected restoration and answer-check files pass **47/47 cases**, covering zero choice/repeated occurrences, mark wraparound, empty targets, the sole current target with unchanged index/panel, focus and pending exclusion with exact submitted answers. This adds learner navigation rather than establishing an authorization defect.

One new Production browser group passed locally on Chromium 153.0.8010.0: an actual eight-item owned attempt returns from the summary to unanswered/repeated marked occurrences with keyboard focus, verifies the heading clears sticky navigation, keeps exact drafts/marks and creates no history until submission. Empty/sole-current targets and a held real submission retain the same answer vector. Keyboard, 320/375/1440px and Axe pass; the 375px summary-actions and returned-question screenshots were visually checked. Existing timer-pending coverage also checks the two new actions remain disabled.

```sh
npm test -- --run tests/demo-resume.test.tsx tests/demo-answer-check.test.tsx
RESUME_CASE=review npm run test:assessment-resume
```

Default CI retains all eight restoration/confirmation/review groups and rejects filtered or unknown selection. Only the new browser group ran locally; completed locale/grading matrices were not repeated. Changed-file ESLint, TypeScript and Webpack Production build pass. No dependency, database, audio, server API or release-boundary changes; no merge, deployment or publication.

## Response transmission lifecycle follow-up

The assessment APIs return finite JSON, not an application-managed long-lived stream. The installed Next 16.4.0 `send-response` / `pipe-readable` implementation normally propagates an unfinished ServerResponse close to an AbortController, cancels an open source, removes its drain listener and releases the pipe's reader lock. A successful Node `finish` means the response was handed to the operating system, not that the client received or parsed it ([Node 24.19 HTTP reference](https://nodejs.org/download/release/v24.19.0/docs/api/http.html#event-finish_2)).

A narrower closed-source/backpressure race was reproduced locally on Node 24.19.0 / Next 16.4.0. With the original JSON response, a test-only writer sends a real 64-byte prefix and reports backpressure without completing the body. Cancelling the fetch closes the socket, but the actual Next handler did not return within five seconds. An independent control using the unmodified Next pipe and one already-closed 8 MiB chunk reproduces a non-returning pipe and retained reader lock under **natural TCP backpressure**, without the artificial gate. An otherwise equivalent open source cancels and unlocks. This isolates a response-pipe boundary; it does not demonstrate a denial-of-service exploit, natural stalling of the small demo payload, or hosted/load behavior.

The application workaround is confined to `reply()`: preserve NextResponse.json serialization, status and headers, but expose its bytes through a zero-prefetch ReadableStream. It forwards EOF only when the downstream requests another read, after the previous write can complete. Abort can therefore cancel an open source instead of racing the framework writer's finish wait. Completion and cancellation release the inner reader. This does not modify Next/Node, install dependencies, add product routes, undo committed submissions, or impose a response-write deadline.

`scripts/verify-demo-response-lifecycle.mjs` runs eight focused groups against an owned test-only custom Next server in each mode:

| Boundary | Required observation before harness teardown |
| --- | --- |
| Normal owned JSON GET | Complete JSON, finish, handler return, no drain listener |
| Owned GET / fetch abort during a gated prefix | Incomplete read rejects; unfinished close and handler return |
| Submitted POST / TCP reset during a gated prefix | Handler returns; committed result remains readable by owned GET, no second POST |
| Normal finite control stream | No cancellation, complete byte count, unlocked reader |
| Pending source read / TCP reset | Exactly one cancellation, unlocked reader, pipe return |
| Response reader.cancel() | Cancellation reaches server transport and source, pipe returns |
| Paused peer / natural backpressure / reset | Source pulls stop, then cancellation unlocks the pipe |
| Paused peer / resume | Pulling resumes and the bounded 16 MiB control completes normally |

Both modes passed **8/8** locally after the workaround. Production interrupted paths returned in 1–5ms; Development in 2–11ms. The actual demo prefix cases failed before the workaround and passed afterward. Open control sources cancelled once; all settled cases had zero response drain listeners, and control readers unlocked. Natural-backpressure fixtures stopped around 62–63 source pulls, remained stable for an additional 250ms, then resumed or cancelled as requested. These are loopback observations, not universal buffer sizes or latency guarantees. The fixture has a 256 × 64 KiB ceiling; the harness owns and closes all its sockets/processes. It retains source/framework hashes, runtime versions, transport finish/close and handler/pipe events, without response bodies or capability cookies. Local checkout history is a source snapshot; source hashes identify the tested files, while CI records the submitted HEAD and real merge checkout.

```sh
npm run build -- --webpack
node scripts/verify-demo-response-lifecycle.mjs
HTTP_MODE=development node scripts/verify-demo-response-lifecycle.mjs
# Optional independent framework reproducer; EXPECTED TO FAIL on the observed
# Next 16.4.0 / Node 24.19.0 combination. Never part of the passing CI matrix.
node scripts/verify-demo-response-lifecycle.mjs --framework-control
```

The optional control deliberately bypasses the app workaround and writes `framework-control-production.json`; the observed snapshot after the five-second deadline has closed=true, finished=false, returned=false and locked=true. The passing app reports are `production.json` and `development.json` under `web/test-results/response-lifecycle/`. CI runs both eight-group app suites and retains their evidence for seven days. Existing grading/ownership tests are reused, with no duplicate grading or permission matrix. The 4096-byte input limit, ten-second input-read deadline, Origin, attempt ownership, immutable results, quota/expiry and SYNTHETIC/HOLD policies remain unchanged. A connected slow receiver can still apply backpressure; this follow-up does not claim a total response lifetime, heap/GC bound, reverse-proxy behavior or a framework-wide fix. Draft/no-merge/no-public-deployment boundaries remain.
