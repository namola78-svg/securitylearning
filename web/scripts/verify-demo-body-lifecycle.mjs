import assert from "node:assert/strict";
import { fork, spawnSync } from "node:child_process";
import { createServer } from "node:http";
import { connect } from "node:net";
import { once } from "node:events";
import { fileURLToPath } from "node:url";
import { setTimeout as delay } from "node:timers/promises";
import { mkdir, writeFile } from "node:fs/promises";

const self = fileURLToPath(import.meta.url);
const webDir = fileURLToPath(new URL("../", import.meta.url));
const baseline = process.argv.includes("--baseline");
if (process.argv.includes("--server")) {
  // Test-only custom Next server exposes handler completion without adding diagnostics to the product.
  const { default: next } = await import("next");
  let handle;
  const send = value => process.send?.(value);
  const server = createServer(async (req, res) => {
    const id = req.headers["x-lifecycle-id"];
    if (id) {
      send({ id, event: "started" });
      req.once("aborted", () => send({ id, event: "aborted" }));
      res.once("close", () => send({ id, event: "closed" }));
    }
    try { await handle(req, res); } finally { if (id) send({ id, event: "returned" }); }
  });
  server.listen(0, "127.0.0.1"); await once(server, "listening");
  const port = server.address().port;
  const app = next({ dir: webDir, dev: false, hostname: "localhost", port });
  await app.prepare(); handle = app.getRequestHandler();
  send({ event: "ready", port, node: process.version, next: (await import("next/package.json", { with: { type: "json" } })).default.version,
    defaults: Object.fromEntries(["requestTimeout", "headersTimeout", "timeout", "keepAliveTimeout", "connectionsCheckingInterval"].map(key => [key, server[key]])) });
} else {
  let log = "";
  const child = fork(self, ["--server"], { cwd: webDir, env: { ...process.env, NODE_ENV: "production", NEXT_TELEMETRY_DISABLED: "1" }, silent: true });
  child.stdout.on("data", bytes => { log += bytes; }); child.stderr.on("data", bytes => { log += bytes; });
  const events = [];
  child.on("message", message => events.push({ ...message, observedAt: Date.now() }));
  const sockets = new Set();
  const report = { baseline, sourceHead: process.env.SOURCE_HEAD ?? null, checkoutHead: spawnSync("git", ["rev-parse", "HEAD"], { cwd: webDir, encoding: "utf8" }).stdout?.trim(), cases: [], startedAt: new Date().toISOString() };
  async function waitFor(predicate, milliseconds = 5000) {
    const end = Date.now() + milliseconds;
    while (!predicate()) { assert.equal(child.exitCode, null, log); assert.ok(Date.now() < end, `event deadline exceeded: ${JSON.stringify(events)}\n${log}`); await delay(20); }
  }
  try {
    await waitFor(() => events.some(event => event.event === "ready"), 60_000);
    const ready = events.find(event => event.event === "ready"); report.runtime = ready;
    const base = `http://localhost:${ready.port}`;
    const root = "/api/demo/assessments/attempts";
    // Warm the actual route before timing slow requests.
    const warm = await fetch(base + root, { method: "POST", headers: { origin: base, "content-type": "application/json" }, body: '{}' });
    assert.equal(warm.status, 400);
    function open(id, path = root, chunked = false) {
      const socket = connect(ready.port, "127.0.0.1"); sockets.add(socket);
      const start = Date.now(); let wire = ""; let closed = false;
      socket.setEncoding("utf8"); socket.on("data", value => { wire += value; }); socket.on("error", () => {});
      socket.on("close", () => { closed = true; sockets.delete(socket); });
      socket.on("connect", () => socket.write(`POST ${path} HTTP/1.1\r\nHost: localhost:${ready.port}\r\nOrigin: ${base}\r\nContent-Type: application/json\r\nX-Lifecycle-Id: ${id}\r\n${chunked ? "Transfer-Encoding: chunked" : "Content-Length: 4096"}\r\nConnection: close\r\n\r\n${chunked ? "1\r\n{\r\n" : "{"}`));
      return { socket, result: () => ({ id, startedAt: start, elapsedMs: Date.now() - start, returnedAfterMs: events.find(event => event.id === id && event.event === "returned")?.observedAt - start || null, closed, wire, events: events.filter(event => event.id === id) }) };
    }
    async function slow(id, path, trickle = false) {
      const test = open(id, path, trickle); await waitFor(() => events.some(event => event.id === id && event.event === "started"));
      const tick = trickle ? setInterval(() => { if (!test.socket.destroyed) test.socket.write("1\r\n \r\n"); }, 1000) : undefined;
      try {
        await delay(11_500);
        const result = test.result(); report.cases.push(result);
        if (baseline) { assert.equal(result.closed, false); assert.equal(result.wire, ""); assert.ok(!result.events.some(event => event.event === "returned")); }
        else {
          assert.equal(result.closed, true, JSON.stringify(result)); assert.match(result.wire, /HTTP\/1\.1 408/);
          assert.match(result.wire, /BODY_READ_TIMEOUT/); assert.doesNotMatch(result.wire, /set-cookie:/i);
          assert.ok(result.returnedAfterMs > 9000 && result.returnedAfterMs < 11_000, JSON.stringify(result));
        }
      } finally { clearInterval(tick); test.socket.destroy(); }
    }
    await Promise.all([
      slow("stalled-create", root),
      slow("stalled-submit", root + "/00000000-0000-4000-8000-000000000001/submit"),
      slow("trickled-create", root, true),
    ]);
    // An actual disconnected client may release a read through Node's stream error even without an explicit signal listener.
    const disconnected = open("client-disconnect");
    await waitFor(() => events.some(event => event.id === "client-disconnect" && event.event === "started"));
    await delay(100); disconnected.socket.resetAndDestroy();
    await waitFor(() => events.some(event => event.id === "client-disconnect" && event.event === "returned"));
    report.cases.push(disconnected.result());
    const incomplete = open("premature-eof");
    await waitFor(() => events.some(event => event.id === "premature-eof" && event.event === "started"));
    incomplete.socket.end();
    await waitFor(() => events.some(event => event.id === "premature-eof" && event.event === "returned"));
    report.cases.push(incomplete.result());
    // Fetch cancellation is distinct from merely timing out a Promise in the UI.
    const controller = new AbortController();
    const upload = new ReadableStream({ start(source) { source.enqueue(new TextEncoder().encode("{")); } });
    const pending = fetch(base + root, { method: "POST", headers: { origin: base, "content-type": "application/json", "x-lifecycle-id": "fetch-abort" }, body: upload, duplex: "half", signal: controller.signal });
    await waitFor(() => events.some(event => event.id === "fetch-abort" && event.event === "started"));
    controller.abort(); await assert.rejects(pending, { name: "AbortError" });
    await waitFor(() => events.some(event => event.id === "fetch-abort" && event.event === "returned"));
    report.cases.push({ id: "fetch-abort", events: events.filter(event => event.id === "fetch-abort") });
    const healthy = await fetch(base + root, { method: "POST", headers: { origin: base, "content-type": "application/json" }, body: '{"assessmentId":"quiz-q-1"}' });
    assert.equal(healthy.status, 201); report.cases.push({ id: "healthy-after", status: healthy.status });
    // Demonstrate Node's independent HTTP request timeout with shortened test-only values; do not wait five minutes or change the app's server configuration.
    const nodeServer = createServer({ requestTimeout: 200, headersTimeout: 200, connectionsCheckingInterval: 20 }, req => { req.on("error", () => {}); req.resume(); });
    nodeServer.listen(0, "127.0.0.1"); await once(nodeServer, "listening");
    const raw = connect(nodeServer.address().port, "127.0.0.1"); let wire = ""; raw.setEncoding("utf8"); raw.on("data", value => { wire += value; }); raw.on("error", () => {});
    raw.write("POST / HTTP/1.1\r\nHost: localhost\r\nContent-Length: 20\r\n\r\n{");
    try { await Promise.race([once(raw, "close"), delay(3000).then(() => { throw new Error("Node timeout control stalled"); })]); assert.match(wire, /HTTP\/1\.1 408/); }
    finally { raw.destroy(); nodeServer.closeAllConnections(); nodeServer.close(); }
    report.cases.push({ id: "node-timeout-control", requestTimeout: 200, connectionsCheckingInterval: 20, wire });
    report.status = "PASS";
  } catch (error) { report.status = "FAIL"; report.error = error.stack; process.exitCode = 1; }
  finally {
    report.events = events; report.serverLog = log;
    await mkdir(new URL("../test-results/lifecycle-review/", import.meta.url), { recursive: true });
    await writeFile(new URL(`../test-results/lifecycle-review/${baseline ? "before" : "after"}-wire.json`, import.meta.url), JSON.stringify(report, null, 2) + "\n");
    for (const socket of sockets) socket.destroy();
    if (child.exitCode === null && child.signalCode === null) {
      const exited = once(child, "exit"); child.kill("SIGTERM"); const force = setTimeout(() => child.kill("SIGKILL"), 5000);
      await exited; clearTimeout(force);
    }
    console.log(JSON.stringify({ status: report.status, baseline, cases: report.cases.map(item => ({ id: item.id, closed: item.closed, elapsedMs: item.elapsedMs, returnedAfterMs: item.returnedAfterMs, status: item.status, wire: item.wire?.slice(0, 100) })), error: report.error }, null, 2));
  }
}
