import assert from "node:assert/strict";
import { classifyEofTransportLog, classifyHealthyResponseLog, EOF_LOG_CONTRACT, HEALTHY_LOG_CONTRACT } from "./demo-eof-log-contract.mjs";
import { createHash, randomUUID } from "node:crypto";
import { fork, spawn, spawnSync } from "node:child_process";
import { createServer } from "node:http";
import { connect } from "node:net";
import { once } from "node:events";
import { fileURLToPath } from "node:url";
import { stripVTControlCharacters } from "node:util";
import { setTimeout as delay } from "node:timers/promises";
import { mkdir, readFile, writeFile } from "node:fs/promises";

const self = fileURLToPath(import.meta.url);
const webDir = fileURLToPath(new URL("../", import.meta.url));
const contractSource = fileURLToPath(new URL("./demo-eof-log-contract.mjs", import.meta.url));
const baseline = process.argv.includes("--baseline");
const cli = process.argv.includes("--cli");
const mode = process.env.HTTP_MODE ?? "production";
assert.ok(["production", "development"].includes(mode), "HTTP_MODE must be production or development");
assert.ok(cli || mode === "production", "The custom handler probe uses Production mode");
assert.ok(!cli || !baseline, "--baseline is restricted to the custom pre-patch probe");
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
  let port;
  if (cli) {
    const probe = createServer(); probe.listen(0, "127.0.0.1"); await once(probe, "listening"); port = probe.address().port;
    await new Promise((resolve, reject) => probe.close(error => error ? reject(error) : resolve()));
  }
  const traceEnabled = cli && mode === "development";
  const traceHook = fileURLToPath(new URL("./trace-demo-http.mjs", import.meta.url));
  const tracePath = fileURLToPath(new URL(`../test-results/lifecycle-review/eof-trace-${randomUUID()}.ndjson`, import.meta.url));
  if (traceEnabled) await mkdir(new URL("../test-results/lifecycle-review/", import.meta.url), { recursive: true });
  const childEnv = { ...process.env, NODE_ENV: mode, NEXT_TELEMETRY_DISABLED: "1", ...(traceEnabled ? { NODE_OPTIONS: `${process.env.NODE_OPTIONS ?? ""} --import ${JSON.stringify(traceHook)}`, SECURITYLEARNING_EOF_TRACE: tracePath } : {}) };
  const cliArgs = mode === "production" ? ["start"] : ["dev", "--webpack"];
  const child = cli
    ? spawn(process.execPath, [fileURLToPath(import.meta.resolve("next/dist/bin/next")), ...cliArgs, "--hostname", "127.0.0.1", "--port", String(port)], { cwd: webDir, env: childEnv, stdio: ["ignore", "pipe", "pipe"] })
    : fork(self, ["--server"], { cwd: webDir, env: childEnv, silent: true });
  let startupError;
  child.on("error", error => { startupError = error; });
  child.stdout.on("data", bytes => { log += bytes; }); child.stderr.on("data", bytes => { log += bytes; });
  const events = [];
  child.on("message", message => events.push({ ...message, observedAt: Date.now() }));
  const sockets = new Set();
  const report = { entry: cli ? "next-cli" : "custom", mode, observability: cli ? "transport only" : "handler return and transport", baseline, sourceHead: process.env.SOURCE_HEAD ?? null, checkoutHead: spawnSync("git", ["rev-parse", "HEAD"], { cwd: webDir, encoding: "utf8" }).stdout?.trim(), eofContractSourceSha256: createHash("sha256").update(await readFile(contractSource)).digest("hex"), probeSourceSha256: createHash("sha256").update(await readFile(self)).digest("hex"), runId: process.env.GITHUB_RUN_ID ?? null, runAttempt: process.env.GITHUB_RUN_ATTEMPT ?? null, nodeHttpTrace: { enabled: traceEnabled, hookSourceSha256: createHash("sha256").update(await readFile(traceHook)).digest("hex"), events: [] }, cases: [], startedAt: new Date().toISOString() };
  async function captureNodeTrace() {
    report.nodeHttpTrace.events = (await readFile(tracePath, "utf8")).trim().split("\n").filter(Boolean).map(line => JSON.parse(line));
    report.nodeHttpTrace.captureStatus = "CAPTURED";
  }
  async function waitFor(predicate, milliseconds = 5000) {
    const end = Date.now() + milliseconds;
    while (!predicate()) { if (startupError) throw startupError; assert.equal(child.exitCode, null, log); assert.ok(Date.now() < end, `event deadline exceeded: ${JSON.stringify(events)}\n${log}`); await delay(20); }
  }
  try {
    if (cli) {
      await waitFor(() => /Ready in/.test(log), 60_000);
      const localPort = stripVTControlCharacters(log).match(/- Local:\s+http:\/\/127\.0\.0\.1:(\d+)/)?.[1];
      assert.equal(Number(localPort), port, "CLI must bind the reserved loopback port");
      events.push({ event: "ready", entry: "next-cli", mode, port, node: process.version, next: (await import("next/package.json", { with: { type: "json" } })).default.version, observedAt: Date.now() });
    } else { await waitFor(() => events.some(event => event.event === "ready"), 60_000); }
    const ready = events.find(event => event.event === "ready"); report.runtime = ready;
    const base = `http://localhost:${ready.port}`;
    const root = "/api/demo/assessments/attempts";
    const submitPath = root + "/00000000-0000-4000-8000-000000000001/submit";
    // Compile both mutation routes before measuring the application body deadline.
    for (const [path, status, error] of [[root, 400, "INVALID_ASSESSMENT"], [submitPath, 404, "ATTEMPT_UNAVAILABLE"]]) {
      const warm = await fetch(base + path, { method: "POST", headers: { origin: base, "content-type": "application/json" }, body: '{}', signal: AbortSignal.timeout(30_000) });
      const body = await warm.json(); assert.equal(warm.status, status); assert.deepEqual(body, { error });
      (report.warmups ??= []).push({ path, status: warm.status, body });
    }
    function open(id, path = root, chunked = false, requestId = id) {
      const socket = connect(ready.port, "127.0.0.1"); sockets.add(socket);
      const start = Date.now(); let wire = ""; let closed = false; let connected = false; let closedAfterMs = null;
      socket.setEncoding("utf8"); socket.on("data", value => { wire += value; }); socket.on("error", () => {});
      socket.on("close", () => { closed = true; closedAfterMs = Date.now() - start; sockets.delete(socket); });
      socket.on("connect", () => { connected = true; socket.write(`POST ${path} HTTP/1.1\r\nHost: localhost:${ready.port}\r\nOrigin: ${base}\r\nContent-Type: application/json\r\nX-Lifecycle-Id: ${requestId}\r\n${chunked ? "Transfer-Encoding: chunked" : "Content-Length: 4096"}\r\nConnection: close\r\n\r\n${chunked ? "1\r\n{\r\n" : "{"}`); });
      return { socket, started: () => cli ? connected : events.some(event => event.id === requestId && event.event === "started"), result: () => ({ id, closedAfterMs, startedAt: start, elapsedMs: Date.now() - start, returnedAfterMs: events.find(event => event.id === requestId && event.event === "returned")?.observedAt - start || null, closed, wire, events: events.filter(event => event.id === requestId) }) };
    }
    async function slow(id, path, trickle = false) {
      const test = open(id, path, trickle); await waitFor(test.started);
      const tick = trickle ? setInterval(() => { if (!test.socket.destroyed) test.socket.write("1\r\n \r\n"); }, 1000) : undefined;
      try {
        await delay(11_500);
        const result = test.result(); report.cases.push(result);
        if (baseline) { assert.equal(result.closed, false); assert.equal(result.wire, ""); assert.ok(!result.events.some(event => event.event === "returned")); }
        else {
          assert.equal(result.closed, true, JSON.stringify(result)); assert.match(result.wire, /HTTP\/1\.1 408/);
          assert.match(result.wire, /BODY_READ_TIMEOUT/); assert.doesNotMatch(result.wire, /set-cookie:/i);
          assert.ok(result.closedAfterMs > 9000 && result.closedAfterMs < 11_000, JSON.stringify(result));
          if (!cli) assert.ok(result.returnedAfterMs > 9000 && result.returnedAfterMs < 11_000, JSON.stringify(result));
        }
      } finally { clearInterval(tick); test.socket.destroy(); }
    }
    await Promise.all([
      slow("stalled-create", root),
      slow("stalled-submit", submitPath),
      slow("trickled-create", root, true),
    ]);
    // An actual disconnected client may release a read through Node's stream error even without an explicit signal listener.
    if (!cli) {
      const disconnected = open("client-disconnect");
      await waitFor(() => events.some(event => event.id === "client-disconnect" && event.event === "started"));
      await delay(100); disconnected.socket.resetAndDestroy();
      await waitFor(() => events.some(event => event.id === "client-disconnect" && event.event === "returned"));
      report.cases.push(disconnected.result());
    }
    // Trace the EOF independently: a transport rejection may differ from the Next request log.
    const incompleteId = randomUUID();
    const incompleteUrl = new URL(root, base);
    incompleteUrl.searchParams.set("lifecycle_probe", incompleteId);
    const incomplete = open("premature-eof", incompleteUrl.pathname + incompleteUrl.search, false, incompleteId);
    await waitFor(incomplete.started);
    incomplete.socket.end();
    await waitFor(() => cli ? incomplete.result().closed : events.some(event => event.id === incompleteId && event.event === "returned"));
    const incompleteResult = { ...incomplete.result(), requestId: incompleteId, requestUrl: incompleteUrl.toString() };
    incompleteResult.status = Number(incompleteResult.wire.match(/^HTTP\/1\.[01] (\d{3})(?:\s|$)/)?.[1]) || null;
    report.cases.push(incompleteResult);
    report.prematureEofLogCorrelation = { required: cli && mode === "development", requestId: incompleteId, clientStatus: incompleteResult.status, status: cli && mode === "development" ? "PENDING" : "NOT_OBSERVED", logMatches: [] };
    report.prematureEofVerification = { contract: EOF_LOG_CONTRACT, verification: cli && mode === "development" ? "PENDING" : "NOT_OBSERVED" };
    if (cli) assert.match(incompleteResult.wire, /HTTP\/1\.1 400/);
    // Fetch cancellation is distinct from merely timing out a Promise in the UI.
    if (!cli) {
      const controller = new AbortController();
      const upload = new ReadableStream({ start(source) { source.enqueue(new TextEncoder().encode("{")); } });
      const pending = fetch(base + root, { method: "POST", headers: { origin: base, "content-type": "application/json", "x-lifecycle-id": "fetch-abort" }, body: upload, duplex: "half", signal: controller.signal });
      await waitFor(() => events.some(event => event.id === "fetch-abort" && event.event === "started"));
      controller.abort(); await assert.rejects(pending, { name: "AbortError" });
      await waitFor(() => events.some(event => event.id === "fetch-abort" && event.event === "returned"));
      report.cases.push({ id: "fetch-abort", events: events.filter(event => event.id === "fetch-abort") });
    }
    // A query marker is observable in both the client URL and the standard Next dev log.
    // It contains no session, account, answer or result data.
    const requestId = randomUUID();
    const healthyUrl = new URL(root, base);
    healthyUrl.searchParams.set("lifecycle_probe", requestId);
    const healthyResult = { id: "healthy-after", requestId, requestUrl: healthyUrl.toString(), startedAt: Date.now(), status: null, responseUrl: null, receivedAt: null, bodyComplete: false };
    report.cases.push(healthyResult);
    const correlation = report.clientLogCorrelation = { required: cli && mode === "development", requestId, clientStatus: null, status: cli && mode === "development" ? "PENDING" : "NOT_OBSERVED", logMatches: [] };
    report.healthyResponseVerification = { contract: HEALTHY_LOG_CONTRACT, verification: correlation.required ? "PENDING" : "NOT_OBSERVED" };
    const healthy = await fetch(healthyUrl, { method: "POST", headers: { origin: base, "content-type": "application/json", "x-lifecycle-id": requestId }, body: '{"assessmentId":"quiz-q-1"}', redirect: "error", signal: AbortSignal.timeout(5000) });
    Object.assign(healthyResult, { status: healthy.status, responseUrl: healthy.url, receivedAt: Date.now() });
    correlation.clientStatus = healthy.status;
    await healthy.text();
    healthyResult.bodyComplete = true;
    assert.equal(healthy.status, 201);
    assert.equal(new URL(healthy.url).searchParams.get("lifecycle_probe"), requestId);
    async function correlateLog(requestUrl, correlation, { requireParity = true } = {}) {
      if (correlation.required) {
        const requestPath = requestUrl.pathname + requestUrl.search;
        const escapedPath = requestPath.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
        const logPattern = new RegExp(`^\\s*POST ${escapedPath} (\\d{3})(?:\\s|$)`);
        const findLogMatches = () => stripVTControlCharacters(log).split("\n").flatMap(line => {
          const match = logPattern.exec(line);
          return match ? [{ line, status: Number(match[1]) }] : [];
        });
        try {
          await waitFor(() => findLogMatches().length > 0);
        } catch (error) {
          correlation.status = "MISSING_LOG";
          correlation.logMatches = findLogMatches();
          throw error;
        }
        correlation.logMatches = findLogMatches();
        if (correlation.logMatches.length !== 1) {
          correlation.status = "AMBIGUOUS_LOG";
          assert.equal(correlation.logMatches.length, 1, JSON.stringify(correlation));
        }
        const loggedStatus = correlation.logMatches[0].status;
        correlation.status = loggedStatus === correlation.clientStatus ? "MATCH" : "MISMATCH";
        // Completed healthy responses require parity. EOF is verified against its transport contract.
        if (requireParity) assert.equal(loggedStatus, correlation.clientStatus, `Correlated client/log status disagreement: ${JSON.stringify(correlation)}`);
      }
    }
    await correlateLog(healthyUrl, correlation);
    await correlateLog(incompleteUrl, report.prematureEofLogCorrelation, { requireParity: false });
    if (report.prematureEofLogCorrelation.required) {
      await captureNodeTrace();
      report.healthyResponseVerification = classifyHealthyResponseLog({ correlation, testCase: healthyResult, trace: report.nodeHttpTrace, expectedHookSha256: report.nodeHttpTrace.hookSourceSha256, runtimeNode: report.runtime.node });
      assert.equal(report.healthyResponseVerification.verification, "PASS", JSON.stringify(report.healthyResponseVerification));
      report.prematureEofVerification = classifyEofTransportLog({ correlation: report.prematureEofLogCorrelation, testCase: incompleteResult, trace: report.nodeHttpTrace, expectedHookSha256: report.nodeHttpTrace.hookSourceSha256, runtimeNode: report.runtime.node });
      assert.equal(report.prematureEofVerification.verification, "PASS", JSON.stringify(report.prematureEofVerification));
    }
    // Demonstrate Node's independent HTTP request timeout with shortened test-only values; do not wait five minutes or change the app's server configuration.
    if (!cli) {
      const nodeServer = createServer({ requestTimeout: 200, headersTimeout: 200, connectionsCheckingInterval: 20 }, req => { req.on("error", () => {}); req.resume(); });
      nodeServer.listen(0, "127.0.0.1"); await once(nodeServer, "listening");
      const raw = connect(nodeServer.address().port, "127.0.0.1"); let wire = ""; raw.setEncoding("utf8"); raw.on("data", value => { wire += value; }); raw.on("error", () => {});
      raw.write("POST / HTTP/1.1\r\nHost: localhost\r\nContent-Length: 20\r\n\r\n{");
      try { await Promise.race([once(raw, "close"), delay(3000).then(() => { throw new Error("Node timeout control stalled"); })]); assert.match(wire, /HTTP\/1\.1 408/); }
      finally { raw.destroy(); nodeServer.closeAllConnections(); nodeServer.close(); }
      report.cases.push({ id: "node-timeout-control", requestTimeout: 200, connectionsCheckingInterval: 20, wire });
    }
    report.status = "PASS";
  } catch (error) { report.status = "FAIL"; report.error = error.stack; process.exitCode = 1; }
  finally {
    report.events = events; report.serverLog = log;
    if (traceEnabled && report.nodeHttpTrace.captureStatus !== "CAPTURED") {
      try {
        await captureNodeTrace();
      } catch (error) {
        report.nodeHttpTrace.captureStatus = "FAIL";
        report.nodeHttpTrace.error = error.stack;
        report.status = "FAIL"; process.exitCode = 1;
      }
    }
    await mkdir(new URL("../test-results/lifecycle-review/", import.meta.url), { recursive: true });
    await writeFile(new URL(`../test-results/lifecycle-review/${cli ? `cli-${mode}` : baseline ? "before" : "after"}-wire.json`, import.meta.url), JSON.stringify(report, null, 2) + "\n");
    for (const socket of sockets) socket.destroy();
    if (child.exitCode === null && child.signalCode === null) {
      const exited = once(child, "exit"); child.kill("SIGTERM"); const force = setTimeout(() => child.kill("SIGKILL"), 5000);
      await exited; clearTimeout(force);
    }
    console.log(JSON.stringify({ status: report.status, entry: report.entry, mode, baseline, cases: report.cases.map(item => ({ id: item.id, closed: item.closed, closedAfterMs: item.closedAfterMs, elapsedMs: item.elapsedMs, returnedAfterMs: item.returnedAfterMs, status: item.status, wire: item.wire?.slice(0, 100) })), error: report.error }, null, 2));
  }
}

