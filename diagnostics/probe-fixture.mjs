// Synthetic calibration process; never runs against the application or a DB.
import assert from 'node:assert/strict';
import http from 'node:http';
import fs from 'node:fs';
import { syncBuiltinESMExports } from 'node:module';
import { setImmediate as tick } from 'node:timers/promises';
import { join } from 'node:path';
import { installTransportProbe, withRequestScenario } from './http-transport.mjs';

const [directory, scenario] = process.argv.slice(2);
installTransportProbe(directory, { schema: 1, fixture: true }, scenario === 'limit' ? 2 : 5000);
const agent = new http.Agent({ keepAlive: true });
let count = 0;
const server = http.createServer((request, response) => {
  request.resume();
  request.once('end', () => {
    count++;
    if (scenario === 'reset' && count === 2) request.socket.destroy();
    else if (scenario === 'body-interrupted' && count === 1) {
      response.writeHead(200); response.flushHeaders(); response.write('{"partial":');
      setTimeout(() => response.socket.destroy(), 20);
    }
    else if (scenario === 'capacity' && count === 3) { response.writeHead(503); response.end('{"error":"DEMO_CAPACITY_REACHED"}'); }
    else { response.writeHead(201); response.end('{}'); }
  });
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const port = server.address().port;
const send = (path, scenarioTag = null) => {
  const perform = () => new Promise(resolve => {
  const request = http.request({ hostname: '127.0.0.1', port, path, method: 'POST', agent,
    headers: { cookie: 'PRIVATE_COOKIE_SENTINEL', authorization: 'PRIVATE_AUTH_SENTINEL' } });
  request.once('error', error => resolve({ code: error.code, reusedSocket: request.reusedSocket }));
  request.once('response', response => {
    response.resume();
    response.once('end', () => resolve({ status: response.statusCode }));
    response.once('aborted', () => resolve({ status: response.statusCode, aborted: true }));
  });
  request.end('PRIVATE_BODY_SENTINEL');
  });
  return scenarioTag ? withRequestScenario(scenarioTag, perform) : perform();
};
const originalWrite = fs.writeSync;
try {
  if (scenario === 'write-failure') {
    fs.writeSync = () => { throw new Error('PRIVATE_ERROR_SENTINEL'); };
    syncBuiltinESMExports();
  }
  if (scenario !== 'body-interrupted') {
    assert.deepEqual(await send('/api/demo/assessments/attempts?secret=PRIVATE_QUERY_SENTINEL'), { status: 201 });
    await tick();
  }
  if (scenario === 'reset') {
    assert.deepEqual(await send('/api/demo/assessments/attempts'), { code: 'ECONNRESET', reusedSocket: true });
    await tick();
  }
  if (scenario === 'capacity') {
    assert.deepEqual(await send('/api/demo/assessments/attempts', 'capacity-fill'), { status: 201 });
    assert.deepEqual(await send('/api/demo/assessments/attempts', 'capacity-overflow'), { status: 503 });
    await tick();
  }
  if (scenario === 'body-interrupted') {
    assert.deepEqual(await send('/api/demo/assessments/attempts', 'capacity-overflow'), { status: 200, aborted: true });
    await tick();
  }
  assert.deepEqual(await send('/outside-probe?secret=PRIVATE_PATH_SENTINEL'), { status: 201 });
} finally {
  fs.writeSync = originalWrite; syncBuiltinESMExports();
  agent.destroy(); server.closeAllConnections(); await new Promise(resolve => server.close(resolve));
  fs.writeFileSync(join(directory, 'fixture-cleaned.json'), '{"serverClosed":true,"agentDestroyed":true}\n');
}
if (scenario === 'summary-failure') fs.mkdirSync(join(directory, 'probe-outcome.json'));
if (scenario === 'runner-failure') process.exitCode = 7;
