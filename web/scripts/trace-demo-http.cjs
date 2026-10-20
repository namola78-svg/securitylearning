// Test-only observer, enabled only for the loopback lifecycle child process.
// Do not register clientError listeners: that would suppress Node's default reply.
const { Server } = require('node:http');
const { appendFileSync, readFileSync } = require('node:fs');
const { createHash } = require('node:crypto');
const traceFile = process.env.SECURITYLEARNING_EOF_TRACE;
if (traceFile) {
  const originalEmit = Server.prototype.emit;
  const sockets = new WeakMap();
  const servers = new WeakMap();
  let nextServer = 0;
  function record(value) {
    try { appendFileSync(traceFile, JSON.stringify({ pid: process.pid, observedAt: Date.now(), ...value }) + '\n'); }
    catch (error) { process.stderr.write(`EOF_TRACE_WRITE_FAILED ${error.code ?? 'UNKNOWN'}\n`); }
  }
  record({ event: 'hook-ready', node: process.version, hookSourceSha256: createHash('sha256').update(readFileSync(__filename)).digest('hex') });
  Server.prototype.emit = function (event, ...args) {
    if (event === 'request') {
      const [req, res] = args;
      let marker;
      try { marker = new URL(req.url, 'http://localhost').searchParams.get('lifecycle_probe'); } catch { /* Let the original handler decide malformed URL policy. */ }
      if (marker && /^[0-9a-f-]{36}$/i.test(marker) && req.headers['x-lifecycle-id'] === marker) {
        if (!servers.has(this)) servers.set(this, ++nextServer);
        const state = { requestId: marker, serverId: servers.get(this), localPort: req.socket.localPort, remotePort: req.socket.remotePort, res };
        sockets.set(req.socket, state);
        const snapshot = () => ({ requestId: marker, serverId: state.serverId, localPort: state.localPort, remotePort: state.remotePort, statusCode: res.statusCode, headersSent: res.headersSent, writableFinished: res.writableFinished });
        record({ event: 'request', ...snapshot(), clientErrorListeners: this.listenerCount('clientError') });
        res.once('finish', () => record({ event: 'response-finish', ...snapshot() }));
        res.once('close', () => record({ event: 'response-close', ...snapshot() }));
      }
    }
    if (event === 'clientError') {
      const [error, socket] = args;
      const state = sockets.get(socket);
      if (state) {
        const handled = Reflect.apply(originalEmit, this, [event, ...args]);
        record({ event: 'client-error', requestId: state.requestId, serverId: state.serverId, localPort: state.localPort, remotePort: state.remotePort, code: error.code, handled, statusCode: state.res.statusCode, headersSent: state.res.headersSent, socketWritable: socket.writable });
        return handled;
      }
    }
    return Reflect.apply(originalEmit, this, [event, ...args]);
  };
}
