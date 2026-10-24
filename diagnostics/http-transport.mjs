import http from 'node:http';
import { syncBuiltinESMExports } from 'node:module';
import { closeSync, openSync, writeSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { performance } from 'node:perf_hooks';
import { join } from 'node:path';

// Observation only: never read response data or alter requests, agents or retries.
export function installTransportProbe(directory, context, limit = 5000) {
  const contextBytes = JSON.stringify(context, null, 2) + '\n';
  writeFileSync(join(directory, 'context.json'), contextBytes, { flag: 'wx' });
  const fd = openSync(join(directory, 'events.jsonl'), 'wx');
  const digest = createHash('sha256'), start = performance.now(), sockets = new WeakMap();
  const original = http.request;
  const allowedCodes = new Set(['ECONNRESET', 'ECONNREFUSED', 'EPIPE', 'ETIMEDOUT', 'ABORT_ERR']);
  const errorCode = error => allowedCodes.has(error?.code) ? error.code : 'OTHER';
  const at = () => Math.round((performance.now() - start) * 10) / 10;
  let requests = 0, socketSequence = 0, events = 0, bytes = 0;
  let storageFailed = false, limitReached = false, finalized = false;
  function record(event, data = {}) {
    if (finalized || storageFailed || limitReached) return;
    if (events >= limit) { limitReached = true; process.exitCode = 1; return; }
    const line = JSON.stringify({ atMs: at(), event, ...data }) + '\n';
    try {
      // Handle short writes; event callbacks must not throw past runner cleanup.
      const buffer = Buffer.from(line);
      let offset = 0;
      while (offset < buffer.length) {
        const written = writeSync(fd, buffer, offset, buffer.length - offset);
        if (written === 0) throw new Error('zero write');
        offset += written;
      }
      digest.update(buffer); bytes += buffer.length; events++;
    } catch { storageFailed = true; process.exitCode = 1; }
  }
  http.request = function (...args) {
    const request = original.apply(this, args);
    const options = args[0];
    let host, path;
    if (typeof options === 'string' || options instanceof URL) {
      try { const url = new URL(options); host = url.hostname; path = url.pathname; } catch { return request; }
    } else { host = options?.hostname ?? options?.host; path = options?.path?.split('?')[0]; }
    const root = '/api/demo/assessments/attempts';
    if (!['localhost', '127.0.0.1', '::1', '[::1]'].includes(host)
      || !(path === root || path?.startsWith(root + '/'))) return request;
    const id = ++requests;
    const endpoint = path === root ? 'create' : path.endsWith('/submit') ? 'submit' : 'attempt';
    let socketId = null, headersSeen = false, responseEnded = false, requestFinished = false;
    record('request', { requestId: id, endpoint, method: ['GET', 'POST'].includes(request.method) ? request.method : 'OTHER' });
    request.once('socket', socket => {
      let state = sockets.get(socket);
      if (!state) {
        state = { id: ++socketSequence, uses: 0, endedAt: null };
        sockets.set(socket, state);
        socket.once('connect', () => record('socket-connect', { socketId: state.id }));
        socket.once('end', () => record('socket-end', { socketId: state.id }));
        socket.once('close', hadError => record('socket-close', { socketId: state.id, hadError }));
        socket.on('error', error => record('socket-error', { socketId: state.id, code: errorCode(error) }));
      }
      socketId = state.id; state.uses++;
      record('socket-assigned', { requestId: id, socketId, connecting: socket.connecting,
        destroyed: socket.destroyed, reusedSocket: request.reusedSocket, observedUses: state.uses,
        idleSinceResponseEndMs: state.endedAt === null ? null : Math.round((at() - state.endedAt) * 10) / 10 });
    });
    request.once('finish', () => { requestFinished = true; record('request-finish', { requestId: id, socketId }); });
    request.once('response', response => {
      headersSeen = true; record('response', { requestId: id, socketId, status: response.statusCode });
      response.once('end', () => {
        responseEnded = true;
        const state = sockets.get(request.socket); if (state) state.endedAt = at();
        record('response-end', { requestId: id, socketId });
      });
      response.once('aborted', () => record('response-aborted', { requestId: id, socketId }));
      response.once('error', error => record('response-error', { requestId: id, socketId, code: errorCode(error) }));
    });
    request.once('error', error => record('request-error', { requestId: id, socketId, code: errorCode(error),
      headersSeen, responseEnded, requestFinished, reusedSocket: request.reusedSocket }));
    return request;
  };
  syncBuiltinESMExports();
  record('probe-ready', { nodeVersion: process.version });
  function finalize(completion = 'beforeExit') {
    if (finalized) return;
    finalized = true;
    http.request = original; syncBuiltinESMExports();
    try { closeSync(fd); } catch { storageFailed = true; }
    if (storageFailed || limitReached) process.exitCode = 1;
    const summary = { schema: 1, completion, events, requests, bytes, storageFailed, limitReached,
      eventsSha256: digest.digest('hex'), contextSha256: createHash('sha256').update(contextBytes).digest('hex') };
    try { writeFileSync(join(directory, 'probe-outcome.json'), JSON.stringify(summary, null, 2) + '\n', { flag: 'wx' }); }
    catch { process.exitCode = 1; console.error('Transport evidence could not be finalized.'); }
    return summary;
  }
  process.once('beforeExit', () => finalize());
  process.once('exit', () => finalize('exit'));
  return { finalize };
}
