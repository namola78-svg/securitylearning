// Synthetic owned CLI calibration, never the application or a production endpoint.
import assert from 'node:assert/strict';
import http from 'node:http';
import childProcess from 'node:child_process';
import { spawn as namedSpawn } from 'node:child_process';
import { once } from 'node:events';
import fs from 'node:fs';
import { syncBuiltinESMExports } from 'node:module';
import { join } from 'node:path';
import { installTransportProbe } from './http-transport.mjs';

const [directory, scenario, mode = 'production'] = process.argv.slice(2);
const cli = join(directory, 'PRIVATE_PROCESS_PATH', 'next');
fs.mkdirSync(join(directory, 'PRIVATE_PROCESS_PATH'));
fs.writeFileSync(cli, `
const http = require('node:http');
const server = http.createServer((request, response) => {
  request.resume();
  if (process.env.PRIVATE_SCENARIO === 'after-headers') {
    response.writeHead(200); response.write('PRIVATE_RESPONSE_SENTINEL');
  }
  process.send({ event: 'request' });
  if (process.env.PRIVATE_SCENARIO === 'natural-exit') setTimeout(() => process.exit(7), 30);
});
server.listen(0, '127.0.0.1', () => process.send({ event: 'ready', port: server.address().port }));
`);
const originalRequest = http.request, originalSpawn = childProcess.spawn;
const probe = installTransportProbe(directory, { schema: 1, fixture: true, mode },
  scenario === 'limit' ? 2 : 5000, { cwd: directory, nextCli: cli });
const flags = mode === 'development' ? ['dev', '--webpack'] : ['start'];
const child = namedSpawn(process.execPath, [cli, ...flags, '--hostname', '127.0.0.1', '--port', '43117'], {
  cwd: directory, stdio: ['ignore', 'pipe', 'pipe', 'ipc'],
  env: { ...process.env, PRIVATE_SCENARIO: scenario, PRIVATE_ENV: 'PRIVATE_ENV_SENTINEL' },
});
const closed = once(child, 'close');
let request, outcome, postExitOutcome = null, killAccepted = null, invalidSignalCode = null;
const originalWrite = fs.writeSync;
try {
  const [ready] = await once(child, 'message');
  assert.equal(ready.event, 'ready');
  // Unrelated processes and their argv/stdout must remain outside the trace.
  const unrelated = childProcess.spawn(process.execPath, ['-e', 'process.stdout.write("PRIVATE_ARG_SENTINEL")']);
  unrelated.stdout.resume(); unrelated.stderr.resume(); await once(unrelated, 'close');
  if (scenario === 'matching-guards') {
    for (const mismatch of ['mode', 'cwd', 'port', 'extra-argument']) {
      const args = [cli, ...flags, '--hostname', '127.0.0.1', '--port', '43117'];
      if (mismatch === 'mode') args[1] = 'PRIVATE_WRONG_MODE';
      if (mismatch === 'port') args[args.length - 1] = 'PRIVATE_NOT_A_PORT';
      if (mismatch === 'extra-argument') args.push('PRIVATE_EXTRA_ARGUMENT');
      const other = namedSpawn(process.execPath, args, { cwd: mismatch === 'cwd' ? join(directory, 'PRIVATE_PROCESS_PATH') : directory,
        stdio: ['ignore', 'pipe', 'pipe', 'ipc'], env: { ...process.env, PRIVATE_SCENARIO: 'before-headers' } });
      const otherClosed = once(other, 'close');
      await once(other, 'message'); other.kill('SIGTERM'); await otherClosed;
    }
  }
  if (scenario === 'write-failure') {
    fs.writeSync = () => { throw new Error('PRIVATE_WRITE_SENTINEL'); };
    syncBuiltinESMExports();
  }
  const received = once(child, 'message');
  let resolveHeaders;
  const headers = new Promise(resolve => { resolveHeaders = resolve; });
  const pending = new Promise(resolve => {
    request = http.request({ hostname: '127.0.0.1', port: ready.port,
      path: '/api/demo/assessments/attempts/PRIVATE_ID?secret=PRIVATE_QUERY', method: 'POST',
      headers: { cookie: 'PRIVATE_COOKIE', authorization: 'PRIVATE_AUTH' } });
    request.once('error', error => resolve({ requestCode: error.code, headersSeen: false }));
    request.once('response', response => {
      resolveHeaders(); response.resume();
      response.once('error', error => resolve({ responseCode: error.code, headersSeen: true }));
      response.once('end', () => resolve({ ended: true, headersSeen: true }));
    });
    request.end('PRIVATE_REQUEST_BODY');
  });
  assert.equal((await received)[0].event, 'request');
  if (scenario === 'after-headers') await headers;
  if (scenario === 'invalid-signal') {
    try { child.kill('PRIVATE_INVALID_SIGNAL'); } catch (error) { invalidSignalCode = error.code; }
    assert.equal(invalidSignalCode, 'ERR_UNKNOWN_SIGNAL');
  }
  if (scenario !== 'natural-exit') killAccepted = child.kill('SIGTERM');
  outcome = await pending;
  const [exitCode, exitSignal] = await closed;
  if (scenario === 'natural-exit') { assert.equal(exitCode, 7); assert.equal(exitSignal, null); }
  else { assert.equal(killAccepted, true); assert.equal(exitCode, null); assert.equal(exitSignal, 'SIGTERM'); }
  assert.equal(outcome.headersSeen, scenario === 'after-headers');
  assert.equal(outcome.requestCode ?? outcome.responseCode, 'ECONNRESET');
  if (scenario === 'post-exit-error') {
    postExitOutcome = await new Promise(resolve => {
      const request = http.request({ hostname: '127.0.0.1', port: ready.port,
        path: '/api/demo/assessments/attempts', method: 'POST' });
      request.once('error', error => resolve(error.code)); request.end('PRIVATE_POST_EXIT_BODY');
    });
    assert.equal(postExitOutcome, 'ECONNREFUSED');
  }
  const killedAfterClose = child.kill('SIGTERM');
  assert.equal(killedAfterClose, false);
  fs.writeSync = originalWrite; syncBuiltinESMExports();
  if (scenario === 'restore-hooks') {
    probe.finalize();
    assert.equal(http.request, originalRequest);
    assert.equal(childProcess.spawn, originalSpawn);
    assert.equal(namedSpawn, originalSpawn);
    assert.equal(child.kill, childProcess.ChildProcess.prototype.kill);
  }
  fs.writeFileSync(join(directory, 'fixture-cleaned.json'), JSON.stringify({ serverClosed: true,
    exitCode, exitSignal, killAccepted, killedAfterClose, invalidSignalCode, outcome, postExitOutcome }) + '\n');
} finally {
  fs.writeSync = originalWrite; syncBuiltinESMExports(); request?.destroy();
  if (child.exitCode === null && child.signalCode === null) { child.kill('SIGKILL'); await closed; }
}
