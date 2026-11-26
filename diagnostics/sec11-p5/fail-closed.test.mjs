// Native Request/Response regression of pinned P5 O28 artifacts. No Next server,
// actual JWT, database, writer or projection is instantiated by this suite.
import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { createEvidenceHandler } from './fixtures/evidence-gate.mjs';
const USER = '00000000-0000-4000-8000-0000000000a1';
const payload = { conceptId: 'concept:invented', learningContentId: 'content:invented',
  idempotencyKey: '00000000-0000-4000-8000-0000000000b2', eventKind: 'RESPONSE', eventData: {} };
function request(body = JSON.stringify(payload), extras = {}) {
  return new Request('https://example.test/api/learning/evidence', { method: 'POST',
    headers: { authorization: 'Bearer synthetic.not-a-jwt.token', 'content-type': 'application/json' },
    body, duplex: 'half', ...extras });
}
async function error(response, status, code) {
  assert.equal(response.status, status);
  assert.equal(response.headers.get('cache-control'), 'no-store');
  assert.equal(response.headers.get('x-robots-tag'), 'noindex, nofollow');
  const body = await response.text(); assert.deepEqual(JSON.parse(body), { error: code });
  for (const secret of [USER, payload.learningContentId, 'private exception']) assert.ok(!body.includes(secret));
}
test('historical fixture bytes stay pinned to the source package', async () => {
  for (const [file, digest] of [
    ['evidence-gate.mjs', '72cfa6552ffaa7e7ddbd91f384fdb0b132da66c7a161c4d32932fa17e8af1dfa'],
    ['evidence-auth.mjs', '1e963316364d66d63b4e6e094e571d2acbf03fda8641dfd2df44a690f161d7c4'],
  ]) assert.equal(createHash('sha256').update(await readFile(new URL(`./fixtures/${file}`, import.meta.url))).digest('hex'), digest);
});
for (const [decision, status, code] of [
  ['REJECT', 403, 'EVIDENCE_REJECTED'], ['HOLD', 503, 'ELIGIBILITY_HOLD'],
  ['ELIGIBLE', 503, 'EVIDENCE_WRITER_NOT_IMPLEMENTED'],
  [{ decision: 'ELIGIBLE', writeAllowed: true }, 503, 'ELIGIBILITY_HOLD'],
]) test(`no accepting response for decision ${JSON.stringify(decision)}`, async () => {
  await error(await createEvidenceHandler({ verifyJwt: async () => ({ id: USER }), eligibility: async () => decision })(request()), status, code);
});
test('loader failure is sanitized', async () => {
  const handler = createEvidenceHandler({ verifyJwt: async () => ({ id: USER }), eligibility: async () => { throw Error('private exception'); } });
  await error(await handler(request()), 503, 'ELIGIBILITY_UNAVAILABLE');
});
for (const field of ['learnerId', 'snapshot', 'approved', 'rightsStatus', 'projectionAllowed']) {
  test(`forged ${field} never reaches eligibility`, async () => {
    let calls = 0;
    const handler = createEvidenceHandler({ verifyJwt: async () => ({ id: USER }), eligibility: async () => { calls++; return 'ELIGIBLE'; } });
    await error(await handler(request(JSON.stringify({ ...payload, [field]: 'forged' }))), 400, 'REQUEST_INVALID');
    assert.equal(calls, 0);
  });
}
for (const scenario of ['pre-abort', 'mid-body-abort', 'body-fault', 'invalid-utf8']) {
  test(`${scenario} blocks eligibility and exposes only a safe error`, { timeout: 2000 }, async () => {
    let calls = 0; const ac = new AbortController();
    const handler = createEvidenceHandler({ verifyJwt: async () => ({ id: USER }), eligibility: async () => { calls++; return 'ELIGIBLE'; } });
    const body = new ReadableStream({
      start(controller) {
        if (scenario === 'body-fault') controller.error(Error('private exception'));
        if (scenario === 'invalid-utf8') { controller.enqueue(new Uint8Array([0xff])); controller.close(); }
      },
      pull() { return new Promise(() => {}); },
      cancel() { return new Promise(() => {}); },
    });
    if (scenario === 'pre-abort') ac.abort();
    const pending = handler(request(body, { signal: ac.signal }));
    if (scenario === 'mid-body-abort') setImmediate(() => ac.abort());
    await error(await pending, 400, 'REQUEST_INVALID'); assert.equal(calls, 0);
  });
}
test('response cancellation has no accepting body or writer path', async () => {
  const handler = createEvidenceHandler({ verifyJwt: async () => ({ id: USER }), eligibility: async () => 'ELIGIBLE' });
  const response = await handler(request()); assert.equal(response.status, 503);
  await response.body.cancel(); assert.equal(response.bodyUsed, true);
});
