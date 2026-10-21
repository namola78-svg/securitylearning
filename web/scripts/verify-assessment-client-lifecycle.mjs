import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { once } from "node:events";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { createServer, request as forward } from "node:http";
import { setTimeout as delay } from "node:timers/promises";
import ts from "typescript";
import { chromium } from "@playwright/test";

const upstream = new URL(process.env.BASE_URL ?? "http://localhost:3000");
assert.equal(upstream.protocol, "http:");
assert.ok(["localhost", "127.0.0.1"].includes(upstream.hostname), "owned loopback app only");
const root = "/api/demo/assessments/attempts";
const source = await readFile(new URL("../lib/demo-assessment-client.ts", import.meta.url), "utf8");
// Execute the actual client module in Chromium, erasing only TypeScript types.
const javascript = ts.transpileModule(source, { compilerOptions: { target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.ES2022 } }).outputText;
const creationSource = await readFile(new URL("../lib/demo-creation.ts", import.meta.url), "utf8");
const creationJavaScript = ts.transpileModule(creationSource, { compilerOptions: { target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.ES2022 } }).outputText;
const output = new URL(`../test-results/assessment-client-lifecycle-browser/${process.env.BROWSER_MODE ?? "production"}/`, import.meta.url);
const evidence = { clientSourceSha256: createHash("sha256").update(source).digest("hex"), executedJavaScriptSha256: createHash("sha256").update(javascript).digest("hex"), creationSourceSha256: createHash("sha256").update(creationSource).digest("hex"), executedCreationJavaScriptSha256: createHash("sha256").update(creationJavaScript).digest("hex"), typescript: ts.version, fakeClock: false, cases: [] };
const browser = await chromium.launch({ headless: true, args: ["--no-zygote", "--disable-gpu"], ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}) });
console.log(`BROWSER_VERSION ${browser.version()}`);

async function waitFor(predicate, timeout = 5000) {
  const deadline = Date.now() + timeout;
  while (!predicate()) { assert.ok(Date.now() < deadline, "expected lifecycle event did not occur"); await delay(20); }
}
async function bounded(promise) {
  let timer;
  try { return await Promise.race([promise, new Promise((_, reject) => { timer = setTimeout(() => reject(new Error("client lifecycle exceeded 40 seconds")), 40_000); })]); }
  finally { clearTimeout(timer); }
}
async function faultProxy() {
  const metrics = { requests: [], faults: [] };
  let rules = [];
  let origin;
  const outgoing = new Set();
  const server = createServer((req, res) => {
    if (req.url === "/client-fixture.html") { res.writeHead(200, { "content-type": "text/html", "cache-control": "no-store" }); res.end("<!doctype html><title>Client lifecycle fixture</title>"); return; }
    if (req.url === "/actual-demo-client.mjs") { res.writeHead(200, { "content-type": "text/javascript", "cache-control": "no-store" }); res.end(javascript); return; }
    if (req.url === "/demo-creation") { res.writeHead(200, { "content-type": "text/javascript", "cache-control": "no-store" }); res.end(creationJavaScript); return; }
    if (!/^\/api\/demo\/assessments\/attempts(?:\/[0-9a-f-]{36}(?:\/submit)?)?$/.test(req.url) || !["GET", "POST"].includes(req.method)) { res.writeHead(404); res.end(); return; }
    if (req.method === "POST" && req.headers.origin !== origin) { res.writeHead(403); res.end(); return; }
    metrics.requests.push({ method: req.method, path: req.url });
    const headers = { ...req.headers, host: upstream.host, "accept-encoding": "identity", connection: "close" };
    // This test bridge has its own loopback origin; the upstream still validates its own Origin.
    if (headers.origin) headers.origin = upstream.origin;
    const target = forward({ hostname: "127.0.0.1", port: upstream.port, method: req.method, path: req.url, headers }, response => {
      const chunks = []; let size = 0;
      response.on("data", chunk => { size += chunk.length; if (size > 128 * 1024) target.destroy(new Error("unexpected fixture response size")); else chunks.push(chunk); });
      response.on("error", error => res.destroy(error));
      response.on("end", () => {
        if (res.destroyed) return;
        const body = Buffer.concat(chunks);
        const responseHeaders = { ...response.headers, connection: "close", "content-length": body.length };
        delete responseHeaders["transfer-encoding"];
        const rule = rules.find(item => !item.used && item.method === req.method && item.path === req.url);
        if (!rule) { res.writeHead(response.statusCode, responseHeaders); res.end(body); return; }
        rule.used = true;
        const event = { method: req.method, status: response.statusCode, startedAt: Date.now(), closedAfterMs: null, writableFinished: null };
        metrics.faults.push(event);
        res.once("close", () => { event.closedAfterMs = Date.now() - event.startedAt; event.writableFinished = res.writableFinished; });
        res.writeHead(response.statusCode, responseHeaders); res.flushHeaders();
        res.write(body.subarray(0, Math.min(8, body.length - 1))); // Headers and a JSON prefix arrive; EOF deliberately never does.
      });
    });
    outgoing.add(target); target.once("close", () => outgoing.delete(target));
    target.setTimeout(10_000, () => target.destroy(new Error("upstream fixture timeout")));
    target.on("error", error => res.destroy(error));
    req.once("aborted", () => target.destroy());
    res.once("close", () => { if (!res.writableFinished) target.destroy(); });
    req.pipe(target);
  });
  server.listen(0, "127.0.0.1"); await once(server, "listening"); origin = `http://localhost:${server.address().port}`;
  return { origin, metrics, arm(next) { metrics.requests.length = 0; metrics.faults.length = 0; rules = next.map(rule => ({ ...rule, used: false })); }, async close() { for (const request of outgoing) request.destroy(); server.closeAllConnections(); await new Promise(resolve => server.close(resolve)); } };
}
async function session() {
  const proxy = await faultProxy();
  const context = await browser.newContext();
  try {
    const page = await context.newPage(); page.setDefaultTimeout(40_000);
    const errors = []; page.on("pageerror", error => errors.push(error.message));
    await page.goto(`${proxy.origin}/client-fixture.html`);
    await page.evaluate(async () => { globalThis.demoClient = await import("/actual-demo-client.mjs"); });
    const attempt = await page.evaluate(() => globalThis.demoClient.startDemoAttempt("quiz-q-1"));
    return { proxy, context, page, attempt, errors };
  } catch (error) { await context.close(); await proxy.close(); throw error; }
}
function count(session, method) { return session.proxy.metrics.requests.filter(row => row.method === method).length; }
async function beginSubmission(session) {
  const { page, proxy, attempt } = session;
  const received = page.waitForResponse(response => response.url() === `${proxy.origin}${root}/${attempt.attemptId}/submit`);
  await page.evaluate(attempt => {
    globalThis.pending = globalThis.demoClient.submitDemoAttempt(attempt, attempt.items.map(item => ({ itemId: item.itemId, choice: null })))
      .then(result => ({ ok: true, result }), error => ({ ok: false, message: error.message }));
  }, attempt);
  assert.equal((await received).status(), 200);
}
async function stored(session) { const response = await session.context.request.get(`${upstream.origin}${root}/${session.attempt.attemptId}`); assert.equal(response.status(), 200); return response.json(); }
function timed(value, lower, upper) { assert.ok(value >= lower && value < upper, `unexpected elapsed time ${value}ms`); }
async function run(name, check) {
  let current;
  const result = { name, status: "FAIL" };
  try { current = await session(); await check(current, result); assert.deepEqual(current.errors, []); result.status = "PASS"; console.log(`PASS ${name}`); }
  catch (error) { result.error = error.stack; process.exitCode = 1; console.error(`FAIL ${name}: ${error.message}`); }
  finally {
    // Snapshot before harness cleanup: closing a test context must never count as native client cleanup.
    if (current) result.observedBeforeCleanup = structuredClone(current.proxy.metrics);
    evidence.cases.push(result);
    if (current) { await current.context.close(); await current.proxy.close(); }
  }
}
try {
  await Promise.all([
    run("native response-body timeout recovers a committed result with one POST and one owned GET", async (session, result) => {
      session.proxy.arm([{ method: "POST", path: `${root}/${session.attempt.attemptId}/submit` }]);
      const start = Date.now(); await beginSubmission(session);
      const outcome = await bounded(session.page.evaluate(() => globalThis.pending));
      assert.equal(outcome.ok, true); assert.equal(outcome.result.status, "submitted");
      result.elapsedMs = Date.now() - start; timed(result.elapsedMs, 14_000, 20_000);
      await waitFor(() => typeof session.proxy.metrics.faults[0]?.closedAfterMs === "number");
      timed(session.proxy.metrics.faults[0].closedAfterMs, 13_000, 20_000);
      assert.equal(session.proxy.metrics.faults[0].writableFinished, false);
      assert.equal(count(session, "POST"), 1); assert.equal(count(session, "GET"), 1);
      assert.deepEqual(await stored(session), outcome.result);
    }),
    run("caller abort after response headers cancels the native JSON body read", async (session, result) => {
      const path = `${root}/${session.attempt.attemptId}`; session.proxy.arm([{ method: "GET", path }]);
      const received = session.page.waitForResponse(response => response.url() === session.proxy.origin + path);
      await session.page.evaluate(id => { globalThis.caller = new AbortController(); globalThis.pending = globalThis.demoClient.readDemoAttempt(id, globalThis.caller.signal).then(() => ({ ok: true }), error => ({ ok: false, name: error.name })); }, session.attempt.attemptId);
      assert.equal((await received).status(), 200);
      const start = Date.now(); await session.page.evaluate(() => globalThis.caller.abort());
      assert.deepEqual(await bounded(session.page.evaluate(() => globalThis.pending)), { ok: false, name: "AbortError" });
      await waitFor(() => typeof session.proxy.metrics.faults[0]?.closedAfterMs === "number");
      result.abortSettledMs = Date.now() - start; timed(result.abortSettledMs, 0, 3000);
      assert.equal(count(session, "POST"), 0); assert.equal(count(session, "GET"), 1);
      assert.equal(session.proxy.metrics.faults[0].writableFinished, false);
    }),
    run("a stalled recovery response also times out without a second POST or fabricated result", async (session, result) => {
      session.proxy.arm([{ method: "POST", path: `${root}/${session.attempt.attemptId}/submit` }, { method: "GET", path: `${root}/${session.attempt.attemptId}` }]);
      const start = Date.now(); await beginSubmission(session);
      const outcome = await bounded(session.page.evaluate(() => globalThis.pending));
      assert.equal(outcome.ok, false); assert.equal(Object.hasOwn(outcome, "result"), false);
      result.elapsedMs = Date.now() - start; timed(result.elapsedMs, 28_000, 38_000);
      assert.equal(count(session, "POST"), 1); assert.equal(count(session, "GET"), 1);
      await waitFor(() => session.proxy.metrics.faults.length === 2 && session.proxy.metrics.faults.every(row => row.closedAfterMs !== null));
      for (const fault of session.proxy.metrics.faults) { timed(fault.closedAfterMs, 13_000, 20_000); assert.equal(fault.writableFinished, false); }
      assert.equal((await stored(session)).status, "submitted");
    }),
    run("explicit HTTP rejection releases an unread native response body promptly", async (session, result) => {
      const id = "00000000-0000-4000-8000-000000000001", path = `${root}/${id}`;
      session.proxy.arm([{ method: "GET", path }]);
      const start = Date.now();
      const outcome = await session.page.evaluate(async id => { try { await globalThis.demoClient.readDemoAttempt(id); return { ok: true }; } catch (error) { return { ok: false, message: error.message }; } }, id);
      assert.equal(outcome.ok, false); assert.match(outcome.message, /찾을 수 없습니다/);
      result.clientSettledMs = Date.now() - start; timed(result.clientSettledMs, 0, 3000);
      await waitFor(() => typeof session.proxy.metrics.faults[0]?.closedAfterMs === "number", 3000);
      timed(session.proxy.metrics.faults[0].closedAfterMs, 0, 3000);
      assert.equal(session.proxy.metrics.faults[0].status, 404); assert.equal(session.proxy.metrics.faults[0].writableFinished, false);
      assert.equal(count(session, "GET"), 1); assert.equal(count(session, "POST"), 0);
    }),
    run("creation capacity feedback rejects from headers and releases an incomplete 503 body promptly", async (session, result) => {
      // This context already owns one entry. Fill its actual sixteen-entry group.
      await session.page.evaluate(async () => { for (let index = 0; index < 15; index++) await globalThis.demoClient.startDemoAttempt("quiz-q-1"); });
      session.proxy.arm([{ method: "POST", path: root }]);
      const start = Date.now();
      const outcome = await session.page.evaluate(async () => {
        try { await globalThis.demoClient.startDemoAttempt("quiz-q-1"); return { ok: true }; }
        catch (error) { return { ok: false, message: error.message }; }
      });
      assert.equal(outcome.ok, false); assert.match(outcome.message, /한도에 도달/);
      result.clientSettledMs = Date.now() - start; timed(result.clientSettledMs, 0, 3000);
      await waitFor(() => typeof session.proxy.metrics.faults[0]?.closedAfterMs === "number", 3000);
      timed(session.proxy.metrics.faults[0].closedAfterMs, 0, 3000);
      assert.equal(session.proxy.metrics.faults[0].status, 503); assert.equal(session.proxy.metrics.faults[0].writableFinished, false);
      assert.equal(count(session, "POST"), 1); assert.equal(count(session, "GET"), 0);
    }),
  ]);
} finally {
  await browser.close(); await mkdir(output, { recursive: true });
  await writeFile(new URL("client-lifecycle.json", output), JSON.stringify(evidence, null, 2) + "\n");
}
