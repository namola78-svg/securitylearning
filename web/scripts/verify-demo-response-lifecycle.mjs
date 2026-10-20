import assert from "node:assert/strict";
import { fork, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { once } from "node:events";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { createServer } from "node:http";
import { connect } from "node:net";
import { setTimeout as delay } from "node:timers/promises";
import { fileURLToPath } from "node:url";

// Test-only loopback server. No diagnostic routes or response gates enter the app.
const self = fileURLToPath(import.meta.url);
const webDir = fileURLToPath(new URL("../", import.meta.url));
const mode = process.env.HTTP_MODE ?? "production";
const frameworkControl = process.argv.includes("--framework-control");
assert.ok(["production", "development"].includes(mode), "invalid HTTP_MODE");
const chunkBytes = 64 * 1024;
const maxChunks = 256; // Bound even a failed backpressure probe to 16 MiB.

if (process.argv.includes("--server")) {
  const { default: next } = await import("next");
  const { pipeToNodeResponse } = await import("next/dist/server/pipe-readable.js");
  const states = new Map();
  const send = value => process.send?.(value);
  let handle;
  const server = createServer(async (req, res) => {
    const id = req.headers["x-response-id"];
    if (typeof id !== "string") { await handle(req, res); return; }
    const state = { id, pulls: 0, cancels: 0, writes: 0, backpressure: 0, bytes: 0, finished: false, closed: false, returned: false };
    states.set(id, state);
    const emit = event => send({ ...state, event, at: Date.now() });
    res.once("finish", () => { state.finished = true; emit("finish"); });
    res.once("close", () => {
      state.closed = true; state.writableFinished = res.writableFinished;
      emit("close");
    });
    const write = res.write.bind(res);
    const gated = req.headers["x-response-gate"] === "prefix";
    res.write = (chunk, ...args) => {
      state.writes++;
      if (gated) {
        // Deliberately hold the writer after a real, incomplete JSON prefix.
        // This is fault injection, not a claim that small API JSON stalls naturally.
        assert.equal(state.writes, 1, "gated writer must not advance before disconnect");
        const prefix = Buffer.from(chunk).subarray(0, 64);
        write(prefix, ...args); state.bytes += prefix.length; state.backpressure++;
        emit("gated"); return false;
      }
      state.bytes += chunk.length;
      const ok = write(chunk, ...args);
      if (!ok) state.backpressure++;
      return ok;
    };
    let body;
    Object.defineProperty(state, "locked", { enumerable: true, get: () => body?.locked });
    let releasePull;
    try {
      if (req.url.startsWith("/__response-lifecycle/")) {
        const kind = req.url.split("/").at(-1);
        assert.ok(["finite", "pending", "bulk", "single-bulk"].includes(kind));
        body = new ReadableStream({
          pull(controller) {
            state.pulls++;
            if (kind === "pending" && state.pulls > 1) {
              return new Promise(resolve => { releasePull = resolve; });
            }
            controller.enqueue(new Uint8Array(kind === "single-bulk" ? 8 * 1024 * 1024 : kind === "bulk" ? chunkBytes : 64).fill(120));
            if (kind === "single-bulk" || (kind === "finite" && state.pulls === 2) || (kind === "bulk" && state.pulls === maxChunks)) controller.close();
          },
          cancel(reason) {
            state.cancels++; state.cancelReason = reason?.name ?? typeof reason;
            releasePull?.();
          },
        });
        res.setHeader("Content-Type", "application/octet-stream");
        res.setHeader("Cache-Control", "no-store");
        await pipeToNodeResponse(body, res);
      } else {
        await handle(req, res);
      }
    } catch (error) {
      state.error = error.stack; res.destroy();
    } finally {
      // Observe cleanup before parent harness teardown can mask a stuck pipe.
      await new Promise(resolve => setImmediate(resolve));
      state.returned = true;
      state.drainListeners = res.listenerCount("drain");
      emit("returned");
    }
  });
  process.on("message", message => {
    if (message.event === "snapshot") send({ ...states.get(message.id), event: "snapshot", at: Date.now() });
  });
  server.listen(0, "127.0.0.1"); await once(server, "listening");
  const port = server.address().port;
  const app = next({ dir: webDir, dev: mode === "development", hostname: "localhost", port });
  await app.prepare(); handle = app.getRequestHandler();
  send({ event: "ready", port, mode, node: process.version, next: (await import("next/package.json", { with: { type: "json" } })).default.version });
} else {
  const report = { mode, frameworkControl, sourceHead: process.env.SOURCE_HEAD ?? null, checkoutHead: spawnSync("git", ["rev-parse", "HEAD"], { cwd: webDir, encoding: "utf8" }).stdout.trim(), cases: [], startedAt: new Date().toISOString() };
  const sourcePaths = ["lib/server/demo-assessment-http.ts", "lib/server/demo-attempt-store.ts", "lib/demo-assessment-client.ts", "scripts/verify-demo-response-lifecycle.mjs", "package-lock.json"];
  const nextPaths = ["server/pipe-readable.js", "server/send-response.js", "server/web/spec-extension/adapters/next-request.js"];
  report.sourceSha256 = Object.fromEntries(await Promise.all(sourcePaths.map(async path => [path, createHash("sha256").update(await readFile(new URL(`../${path}`, import.meta.url))).digest("hex")])));
  report.nextSha256 = Object.fromEntries(await Promise.all(nextPaths.map(async path => [path, createHash("sha256").update(await readFile(new URL(`../node_modules/next/dist/${path}`, import.meta.url))).digest("hex")])));
  const child = fork(self, ["--server"], { cwd: webDir, env: { ...process.env, NODE_ENV: mode, NEXT_TELEMETRY_DISABLED: "1" }, silent: true });
  let log = "", startupError;
  child.on("error", error => { startupError = error; });
  const capture = bytes => { log = (log + bytes.toString()).slice(-50_000); };
  child.stdout.on("data", capture); child.stderr.on("data", capture);
  const events = [], sockets = new Set(), controllers = new Set();
  child.on("message", message => events.push(message));
  async function waitFor(predicate, ms = 5000) {
    const end = Date.now() + ms;
    while (!predicate()) {
      if (startupError) throw startupError;
      assert.equal(child.exitCode, null, log);
      assert.equal(child.signalCode, null, log);
      assert.ok(Date.now() < end, `response probe deadline exceeded\n${log}`);
      await delay(20);
    }
  }
  const last = (id, event) => events.findLast(entry => entry.id === id && entry.event === event);
  async function snapshot(id) {
    const count = events.length; child.send({ id, event: "snapshot" });
    await waitFor(() => events.slice(count).some(entry => entry.id === id && entry.event === "snapshot"));
    return last(id, "snapshot");
  }
  async function settled(id, interruptedAt, fixture = false, interrupted = true) {
    await waitFor(() => last(id, "returned") && last(id, "close"));
    const result = last(id, "returned"), closed = last(id, "close");
    assert.equal(result.error, undefined, JSON.stringify(result));
    assert.equal(result.drainListeners, 0, "response drain listener must be removed");
    assert.equal(closed.writableFinished, !interrupted);
    assert.equal(result.finished, !interrupted);
    if (interrupted) assert.ok(result.at - interruptedAt < 2500, "pipe must settle before harness cleanup");
    if (fixture) { assert.equal(result.locked, false); assert.equal(result.cancels, interrupted ? 1 : 0); }
    return { ...result, settledAfterInterruptMs: interrupted ? result.at - interruptedAt : null };
  }
  function raw(port, id, path, { paused = false, method = "GET", cookie = "", body = "", gate = false } = {}) {
    const socket = connect(port, "127.0.0.1"); sockets.add(socket);
    let bytes = 0;
    socket.on("data", value => { bytes += value.length; });
    socket.on("error", () => {}); socket.on("close", () => sockets.delete(socket));
    if (paused) socket.pause();
    socket.on("connect", () => socket.write(`${method} ${path} HTTP/1.1\r\nHost: localhost:${port}\r\nOrigin: http://localhost:${port}\r\nContent-Type: application/json\r\nContent-Length: ${Buffer.byteLength(body)}\r\nCookie: ${cookie}\r\nX-Response-Id: ${id}\r\n${gate ? "X-Response-Gate: prefix\r\n" : ""}Accept-Encoding: identity\r\nConnection: close\r\n\r\n${body}`));
    return { socket, received: () => bytes };
  }
  try {
    await waitFor(() => events.some(entry => entry.event === "ready"), 60_000);
    report.runtime = events.find(entry => entry.event === "ready");
    const { port } = report.runtime, base = `http://localhost:${port}`, root = "/api/demo/assessments/attempts";
    if (frameworkControl) {
      // Optional failing reproducer of the unmodified Next adapter, independent
      // of app JSON serialization and without the artificial response gate.
      const peer = raw(port, "framework-finite-backpressure", "/__response-lifecycle/single-bulk", { paused: true });
      await delay(200); const state = await snapshot("framework-finite-backpressure");
      assert.ok(state.backpressure > 0); assert.equal(state.returned, false);
      peer.socket.resetAndDestroy();
      const result = await settled("framework-finite-backpressure", Date.now());
      assert.equal(result.locked, false);
      report.cases.push(result);
    } else {
    const create = await fetch(base + root, { method: "POST", headers: { origin: base, "content-type": "application/json", connection: "close" }, body: '{"assessmentId":"demo-foundations"}', signal: AbortSignal.timeout(30_000) });
    assert.equal(create.status, 201); const attempt = await create.json();
    const cookie = create.headers.getSetCookie().map(value => value.split(";")[0]).join("; ");
    const owned = root + "/" + attempt.attemptId;
    const headers = id => ({ cookie, "x-response-id": id, "accept-encoding": "identity", connection: "close" });

    const normal = await fetch(base + owned, { headers: headers("demo-normal"), signal: AbortSignal.timeout(5000) });
    assert.equal(normal.status, 200); assert.equal((await normal.json()).attemptId, attempt.attemptId);
    report.cases.push(await settled("demo-normal", null, false, false));

    const controller = new AbortController(); controllers.add(controller);
    const partial = await fetch(base + owned, { headers: { ...headers("demo-get-abort"), "x-response-gate": "prefix" }, signal: controller.signal });
    assert.equal(partial.status, 200);
    const reading = partial.json(); const rejected = assert.rejects(reading, { name: "AbortError" });
    await waitFor(() => last("demo-get-abort", "gated"));
    assert.equal(last("demo-get-abort", "returned"), undefined);
    const abortAt = Date.now(); controller.abort(); await rejected;
    report.cases.push(await settled("demo-get-abort", abortAt));

    const submission = JSON.stringify({ assessmentId: attempt.assessmentId, answers: attempt.items.map(item => ({ itemId: item.itemId, choice: null })) });
    const lost = raw(port, "demo-submit-reset", owned + "/submit", { method: "POST", cookie, body: submission, gate: true });
    await waitFor(() => last("demo-submit-reset", "gated") && lost.received() > 0);
    assert.equal(last("demo-submit-reset", "returned"), undefined);
    const resetAt = Date.now(); lost.socket.resetAndDestroy();
    const committed = await settled("demo-submit-reset", resetAt);
    const lookup = await fetch(base + owned, { headers: { cookie, connection: "close" }, signal: AbortSignal.timeout(5000) });
    assert.equal(lookup.status, 200); assert.equal((await lookup.json()).status, "submitted");
    report.cases.push({ ...committed, committedResultReadable: true, retryPostCount: 0 });

    const finite = await fetch(base + "/__response-lifecycle/finite", { headers: headers("fixture-normal"), signal: AbortSignal.timeout(5000) });
    assert.equal((await finite.arrayBuffer()).byteLength, 128);
    report.cases.push(await settled("fixture-normal", null, true, false));

    const pending = raw(port, "fixture-reset", "/__response-lifecycle/pending");
    await waitFor(() => pending.received() > 0);
    assert.ok((await snapshot("fixture-reset")).pulls >= 2);
    const pendingAt = Date.now(); pending.socket.resetAndDestroy();
    report.cases.push(await settled("fixture-reset", pendingAt, true));

    const cancelResponse = await fetch(base + "/__response-lifecycle/pending", { headers: headers("fixture-reader-cancel"), signal: AbortSignal.timeout(5000) });
    const reader = cancelResponse.body.getReader(); await reader.read();
    const cancelAt = Date.now(); await reader.cancel(); reader.releaseLock();
    report.cases.push(await settled("fixture-reader-cancel", cancelAt, true));

    for (const resume of [false, true]) {
      const id = resume ? "fixture-slow-resume" : "fixture-backpressure-reset";
      const peer = raw(port, id, "/__response-lifecycle/bulk", { paused: true });
      let stalled, previous;
      const end = Date.now() + 5000;
      do {
        await delay(200); const current = await snapshot(id);
        if (current.backpressure > 0 && previous?.pulls === current.pulls && !current.returned) stalled = current;
        previous = current;
        assert.ok(Date.now() < end, "bounded bulk source did not encounter natural TCP backpressure");
      } while (!stalled);
      assert.ok(stalled.pulls < maxChunks, "bulk source must stop pulling before its bounded end");
      await delay(250); const stable = await snapshot(id);
      assert.equal(stable.pulls, stalled.pulls, "paused receiver must stop source pulls");
      assert.equal(stable.returned, false); assert.equal(stable.cancels, 0);
      const actionAt = Date.now();
      if (resume) peer.socket.resume(); else peer.socket.resetAndDestroy();
      const result = await settled(id, actionAt, true, !resume);
      if (resume) assert.equal(result.bytes, chunkBytes * maxChunks);
      report.cases.push({ ...result, pullsWhilePaused: stable.pulls, pauseObservationMs: 250, naturalBackpressure: true });
    }
    }
    report.status = "PASS";
  } catch (error) {
    report.status = "FAIL"; report.error = error.stack; process.exitCode = 1;
    if (frameworkControl && child.exitCode === null && child.signalCode === null) {
      try { report.frameworkSnapshot = await snapshot("framework-finite-backpressure"); }
      catch { /* Preserve the original failure if the child is unavailable. */ }
    }
  }
  finally {
    // Assertions and snapshots above precede all harness-driven teardown.
    report.events = events; report.serverLog = log;
    for (const controller of controllers) controller.abort();
    for (const socket of sockets) socket.destroy();
    if (child.exitCode === null && child.signalCode === null && !startupError) {
      const exited = once(child, "exit"); child.kill("SIGTERM");
      const force = setTimeout(() => child.kill("SIGKILL"), 5000);
      await exited; clearTimeout(force);
    }
    await mkdir(new URL("../test-results/response-lifecycle/", import.meta.url), { recursive: true });
    await writeFile(new URL(`../test-results/response-lifecycle/${frameworkControl ? "framework-control-" : ""}${mode}.json`, import.meta.url), JSON.stringify(report, null, 2) + "\n");
    console.log(JSON.stringify({ status: report.status, mode, cases: report.cases, error: report.error }, null, 2));
  }
}
