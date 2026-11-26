import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync, writeFileSync, mkdirSync, copyFileSync } from 'node:fs';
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
    assert.equal(failure.failureStage, 'before-headers');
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
test('capacity fill and overflow labels stay attached to their request IDs; HTTP 503 is a response', () => {
  run('capacity', (directory, result) => {
    assert.equal(result.status, 0, result.stderr);
    const events = readFileSync(join(directory, 'events.jsonl'), 'utf8').trim().split('\n').map(line => JSON.parse(line));
    const requests = events.filter(event => event.event === 'request' && event.endpoint === 'create');
    const fill = requests.find(event => event.scenario === 'capacity-fill');
    const overflow = requests.find(event => event.scenario === 'capacity-overflow');
    assert.ok(fill?.requestId); assert.ok(overflow?.requestId); assert.notEqual(fill.requestId, overflow.requestId);
    assert.ok(requests.every(event => event.requestId !== fill.requestId || event.scenario === 'capacity-fill'));
    assert.ok(requests.every(event => event.requestId !== overflow.requestId || event.scenario === 'capacity-overflow'));
    assert.equal(events.find(event => event.event === 'response' && event.requestId === overflow.requestId)?.status, 503);
    assert.ok(events.some(event => event.event === 'response-end' && event.requestId === overflow.requestId && event.status === 503 && event.complete));
    assert.equal(events.some(event => event.event === 'request-error' && event.requestId === overflow.requestId), false);
    assert.equal(read(directory, 'probe-outcome.json').storageFailed, false);
  });
});
test('interrupted response body is distinct from a pre-header connection reset', () => {
  run('body-interrupted', (directory, result) => {
    assert.equal(result.status, 0, result.stderr);
    const events = readFileSync(join(directory, 'events.jsonl'), 'utf8').trim().split('\n').map(line => JSON.parse(line));
    const request = events.find(event => event.event === 'request');
    assert.equal(request.scenario, 'capacity-overflow');
    assert.ok(events.some(event => event.event === 'response' && event.requestId === request.requestId && event.status === 200));
    assert.ok(events.some(event => event.event === 'response-aborted' && event.requestId === request.requestId
      && event.failureStage === 'response-body' && event.complete === false));
    assert.equal(events.some(event => event.event === 'request-error' && event.requestId === request.requestId), false);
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

for (const matching of [true, false]) {
  test(`shallow checkout ${matching ? 'accepts its raw direct parent' : 'rejects an unrelated requested head'} before runner startup`, () => {
    const directory = mkdtempSync(join(tmpdir(), 'search-shallow-'));
    try {
      const origin = join(directory, 'origin'), clone = join(directory, 'clone');
      mkdirSync(join(origin, 'diagnostics'), { recursive: true });
      for (const name of ['preload.mjs', 'http-transport.mjs']) {
        copyFileSync(fileURLToPath(new URL(name, import.meta.url)), join(origin, 'diagnostics', name));
      }
      const git = (cwd, ...args) => {
        const result = spawnSync('git', ['-C', cwd, ...args], { encoding: 'utf8', timeout: 10000 });
        assert.equal(result.status, 0, result.stderr); return result.stdout.trim();
      };
      git(origin, 'init', '-q'); git(origin, 'config', 'user.name', 'Fixture');
      git(origin, 'config', 'user.email', 'fixture@example.invalid');
      git(origin, 'add', '.'); git(origin, 'commit', '-qm', 'requested head');
      const head = git(origin, 'rev-parse', 'HEAD');
      writeFileSync(join(origin, 'checkout-marker'), 'synthetic checkout\n');
      git(origin, 'add', '.'); git(origin, 'commit', '-qm', 'checkout');
      const cloned = spawnSync('git', ['clone', '-q', '--depth', '1', 'file://' + origin, clone], { encoding: 'utf8', timeout: 10000 });
      assert.equal(cloned.status, 0, cloned.stderr);
      assert.equal(git(clone, 'rev-parse', '--is-shallow-repository'), 'true');
      assert.equal(spawnSync('git', ['-C', clone, 'cat-file', '-e', head], { encoding: 'utf8' }).status, 1);
      const output = join(clone, 'web/test-results/search-transport/production');
      mkdirSync(output, { recursive: true });
      const result = spawnSync(process.execPath, ['--import', join(clone, 'diagnostics/preload.mjs'), '-e', ''], {
        cwd: clone, encoding: 'utf8', timeout: 10000,
        env: { ...process.env, CI: '1', GITHUB_SHA: git(clone, 'rev-parse', 'HEAD'),
          SOURCE_HEAD: matching ? head : '0'.repeat(40), BROWSER_MODE: 'production',
          TRANSPORT_PROBE_DIRECTORY: output }
      });
      if (matching) {
        assert.equal(result.status, 0, result.stderr);
        assert.deepEqual(read(output, 'context.json').checkedOutParents, [head]);
        assert.equal(read(output, 'context.json').requestedHead, head);
        assert.equal(read(output, 'probe-outcome.json').completion, 'beforeExit');
      } else {
        assert.notEqual(result.status, 0);
        assert.throws(() => read(output, 'context.json'));
      }
    } finally { rmSync(directory, { recursive: true, force: true }); }
  });
}
