import assert from "node:assert/strict";
import { once } from "node:events";
import { mkdtemp, readFile, rm } from "node:fs/promises";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { setTimeout as delay } from "node:timers/promises";
import { test } from "node:test";
import { pathToFileURL } from "node:url";
import { createStartupTrace, requestStartupPage, writeStartupTrace } from "./http-startup-probe.mjs";

async function loopback(t, handler) {
  const server = createServer(handler);
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  t.after(async () => {
    const closed = once(server, "close");
    server.close();
    server.closeAllConnections();
    await closed;
  });
  return `http://127.0.0.1:${server.address().port}/`;
}
const events = trace => trace.report.events.map(e => e.event);

test("real headers precede delayed body completion; evidence excludes response secrets", async t => {
  let release;
  const gate = new Promise(resolve => { release = resolve; });
  let requests = 0;
  const url = await loopback(t, async (req, res) => {
    requests++;
    assert.equal(req.headers["accept-language"], "ko");
    res.writeHead(200, { "set-cookie": "private-cookie=sentinel", "x-private": "private-header-sentinel" });
    res.flushHeaders();
    await gate;
    res.end("private-body-sentinel");
  });
  const trace = createStartupTrace("development");
  const pending = requestStartupPage(url, trace);
  try {
    const deadline = Date.now() + 3000;
    while (!events(trace).includes("probe-headers")) {
      assert.ok(Date.now() < deadline, "headers should be observed before body release");
      await delay(5);
    }
    assert.deepEqual(events(trace), ["probe-send", "probe-headers"]);
  } finally { release(); }
  const result = await pending;
  assert.equal(result.html, "private-body-sentinel");
  trace.finish("PASS");
  assert.deepEqual(events(trace), ["probe-send", "probe-headers", "probe-body-complete", "startup-pass"]);
  assert.equal(trace.report.events[0].timeoutMs, 30_000);
  assert.equal(requests, 1);
  assert.doesNotMatch(JSON.stringify(trace.report), /sentinel|127\.0\.0\.1|set-cookie|x-private/);
  for (let i = 1; i < trace.report.events.length; i++) {
    assert.ok(trace.report.events[i].elapsedMs >= trace.report.events[i - 1].elapsedMs);
    assert.equal(trace.report.events[i].sequence, i + 1);
  }
});

test("real stalled headers record abort in await-headers without retry", async t => {
  let requests = 0;
  const url = await loopback(t, () => { requests++; });
  const trace = createStartupTrace("development");
  await assert.rejects(requestStartupPage(url, trace, { timeoutMs: 150 }), { name: "TimeoutError" });
  assert.deepEqual(events(trace), ["probe-send", "probe-abort", "probe-error"]);
  assert.equal(trace.report.events[1].phase, "await-headers");
  assert.equal(trace.report.events[2].aborted, true);
  assert.equal(requests, 1);
});

test("real stalled body records headers then abort in await-body", async t => {
  const url = await loopback(t, (_req, res) => { res.writeHead(200); res.flushHeaders(); res.write("partial-private-body"); });
  const trace = createStartupTrace("development");
  await assert.rejects(requestStartupPage(url, trace, { timeoutMs: 150 }));
  assert.deepEqual(events(trace), ["probe-send", "probe-headers", "probe-abort", "probe-error"]);
  assert.equal(trace.report.events[2].phase, "await-body");
  assert.equal(trace.report.events[3].aborted, true);
  assert.doesNotMatch(JSON.stringify(trace.report), /partial-private-body/);
});

test("transport failure remains distinct from deadline abort", async t => {
  const url = await loopback(t, req => req.socket.destroy());
  const trace = createStartupTrace("production");
  await assert.rejects(requestStartupPage(url, trace));
  assert.deepEqual(events(trace), ["probe-send", "probe-error"]);
  assert.equal(trace.report.events[1].aborted, false);
});

test("redirect is not followed and HTTP status is preserved for the existing assertion", async t => {
  let requests = 0;
  const url = await loopback(t, (_req, res) => { requests++; res.writeHead(302, { location: "/elsewhere" }); res.end(); });
  const trace = createStartupTrace("production");
  const { response } = await requestStartupPage(url, trace);
  assert.equal(response.status, 302);
  assert.equal(requests, 1);
  const error = new assert.AssertionError({ message: "startup probe must return HTTP 200" });
  trace.finish("FAIL", error);
  assert.equal(trace.report.events.at(-1).errorName, "AssertionError");
  assert.equal(trace.report.outcome, "FAIL");
});

test("failed startup report survives serialization and retains source binding", async t => {
  const dir = await mkdtemp(join(tmpdir(), "http-startup-evidence-"));
  t.after(() => rm(dir, { recursive: true, force: true }));
  const trace = createStartupTrace("development");
  trace.report.source = { sourceHead: "requested", checkoutHead: "actual", sourceSha256: { "scripts/example.mjs": "hash" } };
  trace.record("spawn", { cliPid: 123, port: 456 });
  trace.finish("FAIL", new Error("do-not-record-error-message"));
  const file = join(dir, "nested/results.json");
  await writeStartupTrace(pathToFileURL(file), trace);
  const text = await readFile(file, "utf8");
  assert.deepEqual(JSON.parse(text), trace.report);
  assert.doesNotMatch(text, /do-not-record-error-message/);
  assert.equal(trace.report.events.at(-1).event, "startup-fail");
});

test("report write failure is surfaced rather than reported as successful persistence", async t => {
  const dir = await mkdtemp(join(tmpdir(), "http-startup-write-failure-"));
  t.after(() => rm(dir, { recursive: true, force: true }));
  await assert.rejects(writeStartupTrace(dir, createStartupTrace("production")), { code: "EISDIR" });
});
