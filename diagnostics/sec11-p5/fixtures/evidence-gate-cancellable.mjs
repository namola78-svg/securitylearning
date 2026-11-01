// Independent follow-up to the pinned P5 fixture. Diagnostic only: no DB writer
// or production route is connected. The original evidence-gate.mjs is unchanged.
const reply = (status, code) => new Response(JSON.stringify({ error: code }), {
  status,
  headers: {
    'content-type': 'application/json; charset=utf-8',
    'cache-control': 'no-store',
    'x-robots-tag': 'noindex, nofollow',
  },
});
const ID_KEY = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
const EVENTS = new Set(['ATTEMPT', 'RESPONSE', 'CONFIDENCE_SELF_REPORT', 'REVIEW']);
const INTERRUPTED = Symbol('INTERRUPTED');

function interrupted(signal) {
  if (signal.aborted) throw INTERRUPTED;
}

// Race every async port against the shared request/deadline signal. Keep a
// rejection observer on the original work so a late failure cannot be unhandled.
async function throughSignal(operation, signal) {
  interrupted(signal);
  let onAbort;
  const stopped = new Promise((_, reject) => {
    onAbort = () => reject(INTERRUPTED);
    signal.addEventListener('abort', onAbort, { once: true });
    if (signal.aborted) onAbort();
  });
  const work = Promise.resolve().then(() => {
    interrupted(signal);
    return operation(signal);
  });
  work.catch(() => {});
  try {
    const value = await Promise.race([work, stopped]);
    interrupted(signal);
    return value;
  } finally {
    signal.removeEventListener('abort', onAbort);
  }
}

function validatePayload(data) {
  if (!data || Array.isArray(data) || typeof data !== 'object') return false;
  if (Object.keys(data).sort().join(',') !== 'conceptId,eventData,eventKind,idempotencyKey,learningContentId') return false;
  return ID_KEY.test(data.idempotencyKey) && EVENTS.has(data.eventKind) &&
    typeof data.learningContentId === 'string' && /^content:[a-zA-Z0-9_:-]{1,100}$/.test(data.learningContentId) &&
    typeof data.conceptId === 'string' && /^concept:[a-zA-Z0-9_:-]{1,100}$/.test(data.conceptId) &&
    !!data.eventData && typeof data.eventData === 'object' && !Array.isArray(data.eventData);
}

/**
 * @param {{verifyJwt:(token:string, signal:AbortSignal)=>Promise<unknown>, eligibility:(target:Readonly<{userId:string,contentId:string,conceptId:string}>, signal:AbortSignal)=>Promise<unknown>, timeoutMs?:number}} deps
 */
export function createCancellableEvidenceHandler({ verifyJwt, eligibility, timeoutMs = 5000 }) {
  if (typeof verifyJwt !== 'function' || typeof eligibility !== 'function' ||
      !Number.isSafeInteger(timeoutMs) || timeoutMs < 1 || timeoutMs > 2_147_483_647) {
    throw new TypeError('INVALID_HANDLER_CONFIGURATION');
  }

  return async function handle(request) {
    if (request.method !== 'POST') return reply(405, 'METHOD_NOT_ALLOWED');
    const origin = request.headers.get('origin');
    if (origin) {
      let normalized;
      try { normalized = new URL(origin); } catch { return reply(403, 'ORIGIN_REJECTED'); }
      if (normalized.origin !== new URL(request.url).origin || normalized.pathname !== '/' ||
          normalized.search || normalized.hash || normalized.username || normalized.password) return reply(403, 'ORIGIN_REJECTED');
    }

    const tokenHeader = request.headers.get('authorization') ?? '';
    const match = /^Bearer ([A-Za-z0-9_.-]+)$/.exec(tokenHeader);
    if (!match) return reply(401, 'AUTH_REQUIRED');
    const ct = request.headers.get('content-type') ?? '';
    if (ct.split(';')[0].trim().toLowerCase() !== 'application/json') return reply(415, 'JSON_REQUIRED');
    const len = request.headers.get('content-length');
    if (len !== null && (!/^\d+$/.test(len) || Number(len) > 4096)) return reply(413, 'BODY_TOO_LARGE');

    const controller = new AbortController();
    let cause;
    const stop = (why) => {
      if (controller.signal.aborted) return;
      cause = why;
      controller.abort(why);
    };
    const onRequestAbort = () => stop('REQUEST_CANCELLED');
    request.signal.addEventListener('abort', onRequestAbort, { once: true });
    if (request.signal.aborted) onRequestAbort();
    const timer = setTimeout(() => stop('REQUEST_TIMEOUT'), timeoutMs);
    timer.unref?.();

    try {
      interrupted(controller.signal);
      let raw;
      try {
        raw = await throughSignal(async signal => {
          const reader = request.body?.getReader();
          if (!reader) throw new Error('REQUEST_BODY_MISSING');
          const chunks = [];
          let bytes = 0;
          try {
            for (;;) {
              const { done, value } = await throughSignal(() => reader.read(), signal);
              if (done) break;
              bytes += value.byteLength;
              if (bytes > 4096) throw new Error('REQUEST_BODY_TOO_LARGE');
              chunks.push(value);
            }
          } finally {
            try { void reader.cancel().catch(() => {}); } catch {}
            try { reader.releaseLock(); } catch {}
          }
          const joined = new Uint8Array(bytes);
          let offset = 0;
          for (const chunk of chunks) { joined.set(chunk, offset); offset += chunk.byteLength; }
          return new TextDecoder('utf-8', { fatal: true }).decode(joined);
        }, controller.signal);
      } catch (error) {
        if (error === INTERRUPTED) throw error;
        return reply(400, 'REQUEST_INVALID');
      }

      let data;
      try { data = JSON.parse(raw); } catch { return reply(400, 'REQUEST_INVALID'); }
      if (!validatePayload(data)) return reply(400, 'REQUEST_INVALID');

      let user;
      try {
        user = await throughSignal(signal => verifyJwt(match[1], signal), controller.signal);
      } catch (error) {
        if (error === INTERRUPTED) throw error;
        return reply(401, 'AUTH_INVALID');
      }
      if (!user || typeof user.id !== 'string' || !ID_KEY.test(user.id)) return reply(401, 'AUTH_INVALID');

      const target = Object.freeze({ userId: user.id, contentId: data.learningContentId, conceptId: data.conceptId });
      let decision;
      try {
        decision = await throughSignal(signal => eligibility(target, signal), controller.signal);
      } catch (error) {
        if (error === INTERRUPTED) throw error;
        return reply(503, 'ELIGIBILITY_UNAVAILABLE');
      }
      if (decision === 'REJECT') return reply(403, 'EVIDENCE_REJECTED');
      if (decision !== 'ELIGIBLE') return reply(503, 'ELIGIBILITY_HOLD');
      // A synthetic positive still cannot write or accept an Evidence event.
      return reply(503, 'EVIDENCE_WRITER_NOT_IMPLEMENTED');
    } catch (error) {
      if (error === INTERRUPTED || controller.signal.aborted) {
        return reply(cause === 'REQUEST_TIMEOUT' ? 503 : 503, cause ?? 'REQUEST_CANCELLED');
      }
      return reply(503, 'REQUEST_UNAVAILABLE');
    } finally {
      clearTimeout(timer);
      request.signal.removeEventListener('abort', onRequestAbort);
    }
  };
}
