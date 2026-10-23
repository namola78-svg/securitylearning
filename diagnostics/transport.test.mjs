import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createHash } from 'node:crypto';

const fixture = fileURLToPath(new URL('./probe-fixture.mjs', import.meta.url));
const read = (directory, name) => JSON.parse(readFileSync(join(directory, name)));
function run(scenario, check, prepare = () => {}) {
  const directory = mkdtempSync(join(tmpdir(), 'search-transport-'));
  try {
    prepare(directory);
    const result = spawnSync(process.execPath, [fixture, directory, scenario], { encoding: 'utf8', timeout: 10000 });
    assert.equal(result.error, undefined);
    assert.equal(result.signal, null);
    check(directory, result);
  } finally { rmSync(directory, { recursive: true, force: true }); }
}
test('reset calibration observes reused socket before headers and excludes private/non-target data', () => {
  run('reset', (directory, result) => {
    assert.equal(result.status, 0, result.stderr);
    const raw = readFileSync(join(directory, 'events.jsonl'), 'utf8');
    assert.doesNotMatch(raw, /PRIVATE_|cookie|authorization|secret=|\/api\/|outside-probe/i);
    const events = raw.trim().split('\n').map(line => JSON.parse(line));
    assert.equal(events.filter(event => event.event === 'request').length, 2);
    const failure = events.find(event => event.event === 'request-error');
    assert.equal(failure.code, 'ECONNRESET'); assert.equal(failure.reusedSocket, true);
    assert.equal(failure.headersSeen, false);
    assert.equal(events.find(event => event.event === 'socket-assigned' && event.requestId === failure.requestId).observedUses, 2);
    const summary = read(directory, 'probe-outcome.json');
    assert.equal(summary.events, events.length);
    assert.equal(summary.bytes, Buffer.byteLength(raw));
    assert.equal(summary.eventsSha256, createHash('sha256').update(raw).digest('hex'));
    assert.equal(summary.contextSha256, createHash('sha256').update(readFileSync(join(directory, 'context.json'))).digest('hex'));
    assert.equal(summary.storageFailed, false); assert.equal(summary.limitReached, false);
    assert.equal(summary.completion, 'beforeExit');
    assert.equal(read(directory, 'fixture-cleaned.json').serverClosed, true);
  });
});
test('event write failure cannot interrupt owned cleanup and fails the process', () => {
  run('write-failure', (directory, result) => {
    assert.equal(result.status, 1);
    assert.equal(read(directory, 'fixture-cleaned.json').serverClosed, true);
    assert.equal(read(directory, 'probe-outcome.json').storageFailed, true);
    assert.doesNotMatch(result.stderr, /PRIVATE_/);
  });
});
test('bounded trace marks incomplete evidence and fails after cleanup', () => {
  run('limit', (directory, result) => {
    assert.equal(result.status, 1);
    assert.equal(read(directory, 'probe-outcome.json').events, 2);
    assert.equal(read(directory, 'probe-outcome.json').limitReached, true);
    assert.equal(read(directory, 'fixture-cleaned.json').serverClosed, true);
  });
});
test('summary write failure fails after cleanup without an arbitrary error message', () => {
  run('summary-failure', (directory, result) => {
    assert.equal(result.status, 1);
    assert.equal(read(directory, 'fixture-cleaned.json').serverClosed, true);
    assert.equal(result.stderr.trim(), 'Transport evidence could not be finalized.');
  });
});
test('original runner failure stays nonzero while evidence is finalized', () => {
  run('runner-failure', (directory, result) => {
    assert.equal(result.status, 7);
    assert.equal(read(directory, 'probe-outcome.json').completion, 'beforeExit');
    assert.equal(read(directory, 'fixture-cleaned.json').serverClosed, true);
  });
});
test('existing evidence is not overwritten or allowed to start a fixture server', () => {
  run('reset', (directory, result) => {
    assert.notEqual(result.status, 0);
    assert.equal(readFileSync(join(directory, 'context.json'), 'utf8'), 'preserve');
    assert.throws(() => read(directory, 'fixture-cleaned.json'));
  }, directory => writeFileSync(join(directory, 'context.json'), 'preserve'));
});
