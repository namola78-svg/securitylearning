import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';

const root = fileURLToPath(new URL('../', import.meta.url));
const mode = process.env.BROWSER_MODE ?? 'production';
assert.ok(['production', 'development'].includes(mode));
const parent = join(root, 'web/test-results/search-transport');
mkdirSync(parent, { recursive: true });
const directory = join(parent, mode);
mkdirSync(directory); // Refuse stale evidence rather than overwriting a previous run.
const child = spawn(process.execPath, ['--import', join(root, 'diagnostics/preload.mjs'),
  join(root, 'web/scripts/verify-search-quiz-recovery.mjs')], {
  cwd: join(root, 'web'), stdio: 'inherit', env: { ...process.env, TRANSPORT_PROBE_DIRECTORY: directory }
});
// Preserve the original runner exit and its own browser/Next CLI cleanup.
const [code, signal] = await once(child, 'exit');
let evidenceValid = false;
try {
  const summary = JSON.parse(readFileSync(join(directory, 'probe-outcome.json')));
  const hash = name => createHash('sha256').update(readFileSync(join(directory, name))).digest('hex');
  assert.equal(summary.schema, 1);
  assert.equal(summary.completion, 'beforeExit');
  assert.equal(summary.storageFailed, false);
  assert.equal(summary.limitReached, false);
  assert.equal(summary.serverLifecycle?.enabled, true);
  for (const field of ['created', 'spawned', 'exited', 'closed']) assert.equal(summary.serverLifecycle[field], 1, 'owned Next CLI lifecycle incomplete');
  assert.equal(summary.serverLifecycle.errors, 0);
  assert.equal(summary.eventsSha256, hash('events.jsonl'));
  assert.equal(summary.contextSha256, hash('context.json'));
  const events = readFileSync(join(directory, 'events.jsonl'), 'utf8').trim().split('\n').map(line => JSON.parse(line));
  for (const event of ['server-created', 'server-spawn', 'server-exit', 'server-close']) {
    const matching = events.filter(item => item.event === event);
    assert.equal(matching.length, 1, 'owned server lifecycle events incomplete');
    assert.equal(matching[0].serverId, 1);
  }
  assert.ok(events.every((event, index) => Number.isFinite(event.atMs)
    && (index === 0 || event.atMs >= events[index - 1].atMs)), 'monotonic event clock required');
  assert.equal(events.length, summary.events);
  assert.equal(readFileSync(join(directory, 'events.jsonl')).length, summary.bytes);
  assert.ok(summary.requests > 0, 'must observe actual API requests');
  assert.equal(events.filter(event => event.event === 'request').length, summary.requests);
  const context = JSON.parse(readFileSync(join(directory, 'context.json')));
  for (const [path, digest] of Object.entries(context.sourceSha256)) {
    assert.equal(createHash('sha256').update(readFileSync(join(root, path))).digest('hex'), digest, 'source changed during run');
  }
  const report = JSON.parse(readFileSync(join(root, 'web/test-results/search-quiz-recovery-browser', mode, 'results.json')));
  assert.equal(report.mode, context.mode);
  assert.equal(report.checkoutHead, context.checkedOutCommit);
  assert.equal(report.checkoutTree, context.checkedOutTree);
  if (code === 0) { assert.equal(report.passed, true); assert.equal(report.checks.length, 6); }
  evidenceValid = true;
} catch { console.error('Transport evidence validation failed; retain partial artifacts and runner result.'); }
const outcome = { schema: 1, mode, runnerExitCode: code, runnerSignal: signal,
  evidenceValid, passed: code === 0 && signal === null && evidenceValid };
writeFileSync(join(directory, 'runner-outcome.json'), JSON.stringify(outcome, null, 2) + '\n', { flag: 'wx' });
if (!outcome.passed) process.exitCode = 1;
