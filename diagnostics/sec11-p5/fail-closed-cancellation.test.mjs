// Regression for the independent cancellable follow-up handler. Native
// Request/Response only: no real JWT, Next transport, DB driver or writer.
import test from 'node:test';
import assert from 'node:assert/strict';
import { createCancellableEvidenceHandler } from './fixtures/evidence-gate-cancellable.mjs';

const USER = '00000000-0000-4000-8000-0000000000a1';
const payload = {
  conceptId: 'concept:invented', learningContentId: 'content:invented',
  idempotencyKey: '00000000-0000-4000-8000-0000000000b2', eventKind: 'RESPONSE', eventData: {},
};
function request(signal) {
  return new Request('https://example.test/api/learning/evidence', {
    method: 'POST',
    headers: { authorization: 'Bearer synthetic.not-a-jwt.token', 'content-type': 'application/json' },
    body: JSON.stringify(payload), signal,
  });
}
async function expectClosed(response, code) {
  assert.equal(response.status, 503);
  assert.equal(response.headers.get('cache-control'), 'no-store');
  assert.equal(response.headers.get('x-robots-tag'), 'noindex, nofollow');
  assert.deepEqual(await response.json(), { error: code });
}
function wait() { return new Promise(resolve => setImmediate(resolve)); }

test('request cancellation reaches auth and eligibility and returns before an unresponsive loader', { timeout: 1000 }, async () => {
  const ac = new AbortController();
  let authSignal; let eligibilitySignal; let entered;
  const started = new Promise(resolve => { entered = resolve; });
  let finish;
  const loader = new Promise(resolve => { finish = resolve; });
  const handler = createCancellableEvidenceHandler({
    verifyJwt: async (_token, signal) => { authSignal = signal; return { id: USER }; },
    eligibility: async (_target, signal) => { eligibilitySignal = signal; entered(); return loader; },
  });
  const pending = handler(request(ac.signal));
  await started;
  assert.equal(authSignal, eligibilitySignal, 'both server ports receive one request-scoped signal');
  ac.abort(); ac.abort();
  const response = await Promise.race([pending, new Promise((_, reject) => setTimeout(() => reject(Error('handler waited for loader')), 100))]);
  await expectClosed(response, 'REQUEST_CANCELLED');
  assert.equal(authSignal.aborted, true);
  finish('ELIGIBLE'); await wait();
  assert.equal(response.status, 503, 'late success cannot change the already closed response');
});

test('unresponsive authentication port is cancelled on the shared deadline', { timeout: 1000 }, async () => {
  let authSignal;
  const handler = createCancellableEvidenceHandler({
    timeoutMs: 15,
    verifyJwt: (_token, signal) => { authSignal = signal; return new Promise(() => {}); },
    eligibility: async () => { assert.fail('eligibility ran after auth timeout'); },
  });
  await expectClosed(await handler(request()), 'REQUEST_TIMEOUT');
  assert.equal(authSignal.aborted, true);
});

test('unresponsive eligibility port times out closed and receives the aborted signal', { timeout: 1000 }, async () => {
  let eligibilitySignal;
  const handler = createCancellableEvidenceHandler({
    timeoutMs: 15,
    verifyJwt: async () => ({ id: USER }),
    eligibility: (_target, signal) => { eligibilitySignal = signal; return new Promise(() => {}); },
  });
  await expectClosed(await handler(request()), 'REQUEST_TIMEOUT');
  assert.equal(eligibilitySignal.aborted, true);
});

test('late eligibility rejection after cancellation is observed and cannot escape the handler', { timeout: 1000 }, async () => {
  const ac = new AbortController(); let entered; let rejectLate;
  const started = new Promise(resolve => { entered = resolve; });
  const loader = new Promise((_, reject) => { rejectLate = reject; });
  const handler = createCancellableEvidenceHandler({
    verifyJwt: async () => ({ id: USER }),
    eligibility: async () => { entered(); return loader; },
  });
  const pending = handler(request(ac.signal)); await started; ac.abort();
  await expectClosed(await pending, 'REQUEST_CANCELLED');
  rejectLate(Error('private exception')); await wait();
});

test('duplicate cancellation is idempotent and never yields an accepting result', { timeout: 1000 }, async () => {
  const ac = new AbortController(); let signal; let entered;
  const started = new Promise(resolve => { entered = resolve; });
  const handler = createCancellableEvidenceHandler({
    verifyJwt: async () => ({ id: USER }),
    eligibility: (_target, forwarded) => { signal = forwarded; entered(); return new Promise(() => {}); },
  });
  const pending = handler(request(ac.signal)); await started;
  let abortEvents = 0; signal.addEventListener('abort', () => abortEvents++);
  ac.abort(); ac.abort();
  await expectClosed(await pending, 'REQUEST_CANCELLED');
  assert.equal(abortEvents, 1);
});

for (const [label, configure, status, code] of [
  ['auth exception', { verifyJwt: async () => { throw Error('private exception'); } }, 401, 'AUTH_INVALID'],
  ['eligibility exception', { eligibility: async () => { throw Error('private exception'); } }, 503, 'ELIGIBILITY_UNAVAILABLE'],
  ['eligibility HOLD', { eligibility: async () => 'HOLD' }, 503, 'ELIGIBILITY_HOLD'],
  ['unknown verdict', { eligibility: async () => ({ decision: 'ELIGIBLE', writeAllowed: true }) }, 503, 'ELIGIBILITY_HOLD'],
  ['synthetic positive without writer', { eligibility: async () => 'ELIGIBLE' }, 503, 'EVIDENCE_WRITER_NOT_IMPLEMENTED'],
]) {
  test(`${label} fails closed`, async () => {
    const handler = createCancellableEvidenceHandler({
      verifyJwt: async () => ({ id: USER }), eligibility: async () => 'HOLD', ...configure,
    });
    const response = await handler(request());
    assert.equal(response.status, status);
    assert.deepEqual(await response.json(), { error: code });
  });
}

test('invalid timeout configuration is rejected before serving requests', () => {
  assert.throws(() => createCancellableEvidenceHandler({ verifyJwt() {}, eligibility() {}, timeoutMs: 0 }), /INVALID_HANDLER_CONFIGURATION/);
});
