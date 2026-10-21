# Recover a lost demo creation response

This independent follow-up starts at PR #11 `faed971e63c5b5c8294067790f6712a8eed2b777`. It closes the live-page case where creation commits but its response or cookies are lost: an explicit retry can recover the original attempt without consuming another slot.

## Protocol and authority

- The quiz/exam component lazily creates a cryptographically random 256-bit recovery token for one logical creation. It stays only in a component ref and travels only in `X-Demo-Creation-Token` on the creation POST. It is absent from the URL, public JSON, DOM, localStorage, sessionStorage and learning history.
- The token is a **bearer capability for creation recovery**, not a public correlation ID. Possession can reissue the original per-attempt access cookie. It does not authorize a different assessment. The server stores only its SHA-256 index, bounded to at most one index per live attempt.
- Initial creation returns HTTP 201. A matching token/assessment replay returns HTTP 200 and `X-Demo-Creation-Replayed: 1`, the same public attempt ID, original creation/expiry times, original capacity group and original access capability. The cookie remains HttpOnly, SameSite=Strict, Secure in Production and scoped to the existing attempt API path; replay does not extend the server TTL.
- Replay is checked before capacity admission and rechecks current canonical/rights eligibility. It never grades, submits, returns answer keys or replaces a first-committed result. Result GET and submission still require the attempt cookie; group cookies and known attempt IDs alone do not authorize access.
- A token used for another assessment returns HTTP 409 `DEMO_CREATION_CONFLICT`. Malformed, repeated/coalesced or oversized token values return HTTP 400 `INVALID_CREATION_TOKEN`. Origin/Referer, JSON shape, 4096-byte body limit and ten-second input-read deadline remain enforced before mutation. Rejections issue no cookies.
- Legacy calls without a recovery header retain independent creation semantics and HTTP 201. All existing 128-global/16-per-group capacity limits remain unchanged.

## Learner behavior

There is **no automatic creation retry**. After an unreadable response, the learner uses the same submit/start action; the pending component token is reused and selected answers/search context remain. The quiz submits only after its recovered server manifest is checked. Existing exam confirmation, timeout, review and result lookup behavior remains.

Successful, validated creation clears the pending token. The quiz's explicit **새 문항 시도** / next-question action starts a distinct logical creation; selecting and starting a different exam also uses a different token. Failure to create a new exam preserves the prior saved draft until a valid new creation replaces it.

## Bounded recovery window

Recovery lasts only while the originating component retains its token and the original entry remains live in the same process-local store. Reload, unmount/navigation, server restart, a different worker/instance or expiry can end recovery. No persistent/distributed exactly-once guarantee is claimed. An expired entry and its recovery index are pruned together; the same token after retention is treated as a new creation, never resurrection of the expired ID. The token is not durably saved to extend this scope.

The store implementation version changes from process-global V2 to V3 because its API gains creation recovery. Upgrading the module starts the new process-local schema; in-flight V2 demo attempts are not migrated. Re-evaluation of V3 retains the V3 store and controlled error identity. No deployment is performed by this change.

## Verification

`tests/demo-creation-recovery.test.ts` verifies capacity/expiry/eligibility, secret/assessment binding, all-cookie loss, concurrent duplicates, malformed headers, foreign-origin refusal and unchanged no-token behavior. `tests/demo-creation-ui.test.tsx` verifies explicit retry, unchanged quiz choice/search, old exam draft preservation, token rotation and no token in browser storage/URL/DOM. The previous search-recovery orphan test now verifies keyed recovery rather than a legacy mock that allocates a second attempt.

`scripts/verify-creation-recovery.mjs` runs against an owned loopback Next process via the existing runner. Three groups cover actual full-group replay/concurrent admission, quiz full-response+cookie loss after a real commit, and exam JSON-body loss after a real commit. Fault injection is explicit; it does not replace server creation or grading. Both UI groups require exactly two creation POSTs for one attempt, one submission, the original expiry and restored search filters. The report stores no recovery tokens or capability cookies.

```sh
cd web
npm test -- --run tests/demo-creation-recovery.test.ts tests/demo-creation-ui.test.tsx tests/search-quiz-recovery.test.tsx
npm run build -- --webpack
node scripts/run-browser-ci.mjs creation-recovery
BROWSER_MODE=development node scripts/run-browser-ci.mjs creation-recovery
```

Keep this change independent and Draft. No original PR merge, main rewrite, production deployment, database migration, dependency change, audio or content publication. SYNTHETIC / UNKNOWN / PROPOSED / HOLD and canonical DTO V1 remain.
