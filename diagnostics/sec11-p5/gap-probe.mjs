// Characterize a historical gap; OBSERVED_GAP is not an integration PASS.
import assert from 'node:assert/strict';
import { createEvidenceHandler } from './fixtures/evidence-gate.mjs';
const ac = new AbortController(); let release;
const waiting = new Promise(resolve => { release = resolve; });
let entered; const started = new Promise(resolve => { entered = resolve; });
let received; let completed = false;
const handler = createEvidenceHandler({
  verifyJwt: async () => ({ id: '00000000-0000-4000-8000-0000000000a1' }),
  eligibility: async target => { received = target; entered(); return waiting; },
});
const req = new Request('https://example.test/api/learning/evidence', {
  method: 'POST', headers: { authorization: 'Bearer synthetic.token', 'content-type': 'application/json' },
  body: JSON.stringify({ conceptId: 'concept:invented', learningContentId: 'content:invented',
    idempotencyKey: '00000000-0000-4000-8000-0000000000b2', eventKind: 'RESPONSE', eventData: {} }),
  signal: ac.signal,
});
const response = handler(req).then(value => { completed = true; return value; });
await started; ac.abort(); await new Promise(resolve => setImmediate(resolve));
const blockedUntilPortSettles = !completed;
release('ELIGIBLE'); const result = await response;
assert.equal(blockedUntilPortSettles, true);
assert.deepEqual(Object.keys(received).sort(), ['conceptId', 'contentId', 'userId']);
assert.equal(result.status, 503);
assert.deepEqual(await result.json(), { error: 'EVIDENCE_WRITER_NOT_IMPLEMENTED' });
console.log(JSON.stringify({ status: 'OBSERVED_GAP', scope: 'historical P5 O28 native Request with synthetic identity',
  cancellationAfterEligibilityStarted: 'not propagated; result waits for loader settlement',
  versionAndEventContext: 'not passed to eligibility port', acceptingResponse: false,
  actualJWT: 'NOT_RUN', databaseRLS: 'NOT_RUN', atomicTransaction: 'NOT_RUN', nextTransport: 'NOT_RUN' }, null, 2));
