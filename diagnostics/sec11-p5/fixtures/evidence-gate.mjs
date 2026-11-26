// P5-O-25 isolated prototype. No DB writes; no eligibility resolver wired.
const reply = (status, code) => new Response(JSON.stringify({ error: code }), {
  status, headers: {'content-type':'application/json; charset=utf-8','cache-control':'no-store','x-robots-tag':'noindex, nofollow'}
});
const ID_KEY = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
const EVENTS = new Set(['ATTEMPT','RESPONSE','CONFIDENCE_SELF_REPORT','REVIEW']);
export function createEvidenceHandler({verifyJwt, eligibility}) {
  if (typeof verifyJwt !== 'function' || typeof eligibility !== 'function') throw new TypeError('missing gate');
  return async function handle(request) {
    if (request.method !== 'POST') return reply(405,'METHOD_NOT_ALLOWED');
    const origin = request.headers.get('origin');
    if (origin) {
      let normalized;
      try { normalized = new URL(origin); } catch { return reply(403,'ORIGIN_REJECTED'); }
      if (normalized.origin !== new URL(request.url).origin || normalized.pathname !== '/' ||
          normalized.search || normalized.hash || normalized.username || normalized.password) return reply(403,'ORIGIN_REJECTED');
    }
    const tokenHeader = request.headers.get('authorization') ?? '';
    const match = /^Bearer ([A-Za-z0-9_.-]+)$/.exec(tokenHeader);
    if (!match) return reply(401,'AUTH_REQUIRED');
    let user;
    try { user = await verifyJwt(match[1]); } catch { return reply(401,'AUTH_INVALID'); }
    if (!user || typeof user.id !== 'string' || !ID_KEY.test(user.id)) return reply(401,'AUTH_INVALID');
    const ct = request.headers.get('content-type') ?? '';
    if (ct.split(';')[0].trim().toLowerCase() !== 'application/json') return reply(415,'JSON_REQUIRED');
    // Fail before consuming if size known, then stream with hard byte limit and deadline.
    const len = request.headers.get('content-length');
    if (len !== null && (!/^\d+$/.test(len) || Number(len) > 4096)) return reply(413,'BODY_TOO_LARGE');
    let raw;
    try {
      const reader = request.body?.getReader();
      if (!reader) return reply(400,'REQUEST_INVALID');
      const chunks = [];
      let bytes = 0;
      const deadline = AbortSignal.timeout(5000);
      try {
        for (;;) {
          const read = reader.read();
          const {done,value} = await Promise.race([
            read,
            new Promise((_,reject) => {
              if (request.signal.aborted || deadline.aborted) return reject(Error('ABORTED'));
              const onAbort = () => reject(Error('ABORTED'));
              request.signal.addEventListener('abort',onAbort,{once:true});
              deadline.addEventListener('abort',onAbort,{once:true});
              read.finally(() => {
                request.signal.removeEventListener('abort',onAbort);
                deadline.removeEventListener('abort',onAbort);
              }).catch(()=>{});
            })
          ]);
          if (done) break;
          bytes += value.byteLength;
          if (bytes > 4096) return reply(413,'BODY_TOO_LARGE');
          chunks.push(value);
        }
      } finally {
        // Do not await cancellation of uncooperative request streams.
        // The pending read may remain unresolved after deadline; the response must not.
        try { void reader.cancel().catch(() => {}); } catch {}
        try { reader.releaseLock(); } catch {}
      }
      const joined = new Uint8Array(bytes);
      let offset = 0;
      for (const chunk of chunks) { joined.set(chunk,offset); offset+=chunk.byteLength; }
      raw = new TextDecoder('utf-8',{fatal:true}).decode(joined);
    } catch { return reply(400,'REQUEST_INVALID'); }
    let data;
    try { data = JSON.parse(raw); } catch { return reply(400,'REQUEST_INVALID'); }
    if (!data || Array.isArray(data) || typeof data !== 'object') return reply(400,'REQUEST_INVALID');
    const keys = Object.keys(data).sort().join(',');
    if (keys !== 'conceptId,eventData,eventKind,idempotencyKey,learningContentId') return reply(400,'REQUEST_INVALID');
    if (!ID_KEY.test(data.idempotencyKey) || !EVENTS.has(data.eventKind) ||
      typeof data.learningContentId !== 'string' || !/^content:[a-zA-Z0-9_:-]{1,100}$/.test(data.learningContentId) ||
      typeof data.conceptId !== 'string' || !/^concept:[a-zA-Z0-9_:-]{1,100}$/.test(data.conceptId) ||
      !data.eventData || typeof data.eventData !== 'object' || Array.isArray(data.eventData)) return reply(400,'REQUEST_INVALID');
    // No caller-provided learnerId, authority, lane, or eligibility decision is accepted.
    let decision;
    try { decision = await eligibility({userId:user.id, contentId:data.learningContentId, conceptId:data.conceptId}); }
    catch { return reply(503,'ELIGIBILITY_UNAVAILABLE'); }
    if (decision === 'REJECT') return reply(403,'EVIDENCE_REJECTED');
    if (decision !== 'ELIGIBLE') return reply(503,'ELIGIBILITY_HOLD');
    // Even a future ELIGIBLE answer cannot trigger a write without the audited writer.
    return reply(503,'EVIDENCE_WRITER_NOT_IMPLEMENTED');
  };
}
