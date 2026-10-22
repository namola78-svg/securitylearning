import assert from 'node:assert/strict';
import { setImmediate as tick } from 'node:timers/promises';
import { test } from 'node:test';
import { createRouteFailureGuard } from './search-recovery-route-guard.mjs';

test('route guard preserves successful callback arguments and return values', async () => {
  const guard = createRouteFailureGuard(), route = { abort() { assert.fail('must not abort'); } };
  assert.equal(await guard.run(() => guard.wrap(async (a, b) => { assert.equal(a, route); assert.equal(b, 42); return 'ok'; })(route, 42)), 'ok');
  assert.equal(guard.snapshot(), null); guard.throwIfFailed();
});

test('synchronous callback throw is consumed and reaches the owning run', async () => {
  const guard = createRouteFailureGuard(); let aborted = 0;
  await assert.rejects(guard.run(() => guard.wrap(() => { throw new TypeError('private sentinel'); })({ abort: async code => { assert.equal(code, 'failed'); aborted++; } })), { name: 'SearchRecoveryRouteError' });
  assert.equal(aborted, 1); assert.deepEqual(guard.snapshot(), { errorName: 'TypeError', code: null });
});

test('async route rejection interrupts an otherwise pending action', async () => {
  const guard = createRouteFailureGuard();
  const running = guard.run(() => new Promise(() => {}));
  const callback = guard.wrap(async () => { await tick(); throw Object.assign(new Error('cookie=private-sentinel'), { code: 'ECONNRESET' }); });
  const rejected = assert.rejects(running, { name: 'SearchRecoveryRouteError' });
  await callback({ abort: async () => {} }); await rejected;
  assert.deepEqual(guard.snapshot(), { errorName: 'Error', code: 'ECONNRESET' });
});

test('abort rejection cannot replace or escape the original route failure', async () => {
  const guard = createRouteFailureGuard();
  await assert.rejects(guard.run(() => guard.wrap(() => { throw Object.assign(new Error('primary'), { code: 'EPIPE' }); })({ abort: async () => { throw new Error('secondary'); } })), { name: 'SearchRecoveryRouteError' });
  assert.equal(guard.snapshot().code, 'EPIPE');
});

test('first route failure wins over a later callback error', async () => {
  const guard = createRouteFailureGuard(), route = { abort: async () => {} };
  await guard.wrap(() => { throw Object.assign(new Error('first'), { code: 'ECONNRESET' }); })(route);
  await guard.wrap(() => { throw Object.assign(new TypeError('second'), { code: 'EPIPE' }); })(route);
  await assert.rejects(guard.run(() => new Promise(() => {})), { name: 'SearchRecoveryRouteError' });
  assert.deepEqual(guard.snapshot(), { errorName: 'Error', code: 'ECONNRESET' });
});

test('ordinary main-task failure retains its original error', async () => {
  const guard = createRouteFailureGuard(), original = new Error('ordinary failure');
  await assert.rejects(guard.run(async () => { throw original; }), error => error === original);
  assert.equal(guard.snapshot(), null);
});

test('route diagnostics exclude arbitrary messages, names, codes and cause values', async () => {
  const guard = createRouteFailureGuard();
  await guard.wrap(() => { throw { name: 'private-name', code: 'PRIVATE_TOKEN', message: 'cookie=private-cookie', stack: 'private-stack' }; })({ abort: async () => {} });
  let caught; try { guard.throwIfFailed(); } catch (error) { caught = error; }
  assert.equal(caught.name, 'SearchRecoveryRouteError');
  assert.doesNotMatch(JSON.stringify({ detail: guard.snapshot(), error: caught.stack }), /private|PRIVATE/);
  assert.equal(caught.cause, undefined);
});

test('later interrupted work rejection remains observed after route failure', async () => {
  const guard = createRouteFailureGuard(); let rejectWork;
  const running = guard.run(() => new Promise((_, reject) => { rejectWork = reject; }));
  await tick();
  const rejected = assert.rejects(running, { name: 'SearchRecoveryRouteError' });
  await guard.wrap(() => { throw new Error('route failed'); })({ abort: async () => {} });
  await rejected; rejectWork(new Error('late failure')); await tick();
});

test('finalization can reject a callback failure arriving after main-task success', async () => {
  const guard = createRouteFailureGuard();
  assert.equal(await guard.run(async () => 'completed'), 'completed');
  await guard.wrap(async () => { throw Object.assign(new Error('late private error'), { code: 'ECONNRESET' }); })({ abort: async () => {} });
  assert.throws(() => guard.throwIfFailed(), { name: 'SearchRecoveryRouteError' });
  assert.deepEqual(guard.snapshot(), { errorName: 'Error', code: 'ECONNRESET' });
  await tick();
});
