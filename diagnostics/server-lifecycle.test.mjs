import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createHash } from 'node:crypto';

const fixture = fileURLToPath(new URL('./server-lifecycle-fixture.mjs', import.meta.url));
function run(scenario, mode, verify) {
  const directory = mkdtempSync(join(tmpdir(), 'server-lifecycle-'));
  try {
    const result = spawnSync(process.execPath, [fixture, directory, scenario, mode], { encoding: 'utf8', timeout: 10000 });
    assert.equal(result.error, undefined);
    assert.equal(result.signal, null);
    assert.equal(result.status, ['write-failure', 'limit'].includes(scenario) ? 1 : 0, result.stderr);
    const raw = readFileSync(join(directory, 'events.jsonl'), 'utf8');
    const events = raw.trim().split('\n').map(line => JSON.parse(line));
    const summary = JSON.parse(readFileSync(join(directory, 'probe-outcome.json')));
    const cleaned = JSON.parse(readFileSync(join(directory, 'fixture-cleaned.json')));
    assert.equal(cleaned.serverClosed, true);
    assert.equal(summary.serverLifecycle.created, 1);
    assert.equal(summary.serverLifecycle.spawned, 1);
    assert.equal(summary.serverLifecycle.exited, 1);
    assert.equal(summary.serverLifecycle.closed, 1);
    assert.equal(summary.eventsSha256, createHash('sha256').update(raw).digest('hex'));
    assert.equal(summary.bytes, Buffer.byteLength(raw));
    assert.doesNotMatch(raw + readFileSync(join(directory, 'context.json'), 'utf8'), /PRIVATE_|\/api\/|--hostname|--port|cookie|authorization/i);
    assert.equal(events.every((event, index) => Number.isFinite(event.atMs) && (index === 0 || event.atMs >= events[index - 1].atMs)), true);
    verify({ events, summary, cleaned });
  } finally { rmSync(directory, { recursive: true, force: true }); }
}
for (const mode of ['production', 'development']) {
  test(`${mode}: owned CLI stop and pre-header reset share the socket event clock; unrelated process excluded`, () => {
    run('before-headers', mode, ({ events, summary, cleaned }) => {
      const stop = events.find(e => e.event === 'server-kill-request');
      const failure = events.find(e => e.event === 'request-error');
      const exit = events.find(e => e.event === 'server-exit');
      assert.equal(events.filter(e => e.event === 'server-created').length, 1);
      assert.equal(events.find(e => e.event === 'server-created').mode, mode);
      assert.equal(failure.code, 'ECONNRESET'); assert.equal(failure.headersSeen, false);
      assert.ok(Number.isInteger(failure.socketId));
      assert.ok(stop.atMs <= failure.atMs); assert.ok(stop.atMs <= exit.atMs);
      assert.equal(exit.signal, 'SIGTERM');
      assert.equal(events.find(e => e.event === 'server-kill-result').accepted, true);
      assert.equal(events.filter(e => e.event === 'server-kill-result').at(-1).accepted, false);
      assert.equal(summary.serverLifecycle.killRequests, 2); assert.equal(cleaned.killAccepted, true);
    });
  });
}
test('post-header body interruption is not classified as a pre-header request failure', () => {
  run('after-headers', 'production', ({ events }) => {
    assert.equal(events.some(e => e.event === 'response' && e.status === 200), true);
    assert.equal(events.some(e => e.event === 'response-aborted'), true);
    assert.equal(events.some(e => e.event === 'response-error' && e.code === 'ECONNRESET'), true);
    assert.equal(events.some(e => e.event === 'request-error'), false);
    assert.equal(events.some(e => e.event === 'response-end'), false);
  });
});
test('unrequested CLI exit remains distinguishable and preserves its nonzero code', () => {
  run('natural-exit', 'production', ({ events, cleaned }) => {
    const exitIndex = events.findIndex(e => e.event === 'server-exit');
    const killsBeforeExit = events.slice(0, exitIndex).filter(e => e.event === 'server-kill-request');
    assert.equal(killsBeforeExit.length, 0);
    assert.equal(events[exitIndex].code, 7); assert.equal(events[exitIndex].signal, null);
    assert.equal(cleaned.exitCode, 7);
  });
});
test('invalid signal error and accepted/rejected kill results preserve original control semantics without leaking input', () => {
  run('invalid-signal', 'production', ({ events, cleaned }) => {
    assert.equal(cleaned.invalidSignalCode, 'ERR_UNKNOWN_SIGNAL');
    assert.equal(events.find(e => e.event === 'server-kill-error').code, 'ERR_UNKNOWN_SIGNAL');
    assert.equal(events.find(e => e.event === 'server-kill-request').signal, 'OTHER');
  });
});
for (const scenario of ['write-failure', 'limit']) {
  test(`${scenario} cannot interrupt child stop/exit cleanup and keeps the diagnostic process nonzero`, () => {
    run(scenario, 'production', ({ summary, cleaned }) => {
      assert.equal(scenario === 'limit' ? summary.limitReached : summary.storageFailed, true);
      assert.equal(cleaned.exitSignal, 'SIGTERM');
    });
  });
}
test('finalization restores HTTP, spawn and child kill hooks', () => {
  run('restore-hooks', 'production', ({ summary }) => {
    assert.equal(summary.completion, 'beforeExit');
    assert.equal(summary.storageFailed, false);
  });
});
test('same CLI path with wrong mode, cwd, port or extra arguments remains outside owned lifecycle scope', () => {
  run('matching-guards', 'production', ({ events }) => {
    assert.equal(events.filter(e => e.event === 'server-created').length, 1);
    assert.equal(events.filter(e => e.event === 'server-exit').length, 1);
  });
});

test('request failure after owned CLI exit records the exit boundary without implying causation', () => {
  run('post-exit-error', 'production', ({ events, cleaned }) => {
    const exitIndex = events.findIndex(event => event.event === 'server-exit');
    const errors = events.map((event, index) => ({ event, index }))
      .filter(({ event }) => event.event === 'request-error');
    assert.equal(errors.length, 2);
    assert.equal(errors[1].event.code, 'ECONNREFUSED');
    assert.equal(errors[1].event.failureStage, 'before-headers');
    assert.equal(errors[1].event.ownedServerExitObserved, true);
    assert.ok(exitIndex < errors[1].index);
    assert.equal(cleaned.postExitOutcome, 'ECONNREFUSED');
  });
});
