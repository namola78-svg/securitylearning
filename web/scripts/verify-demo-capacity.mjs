import assert from "node:assert/strict";
import { fork, spawnSync } from "node:child_process";
import { createHash, randomUUID } from "node:crypto";
import { once } from "node:events";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { request } from "node:http";
import { fileURLToPath } from "node:url";
import { isDeepStrictEqual } from "node:util";
import { setTimeout as delay } from "node:timers/promises";

// Bounded integration checks against a new, owned loopback Next process; not a load benchmark.
const webDir = fileURLToPath(new URL("../", import.meta.url));
const events = [], requests = new Set();
let log = "", base, sequence = 0;
const child = fork(fileURLToPath(new URL("verify-demo-body-lifecycle.mjs", import.meta.url)), ["--server"], {
  cwd: webDir, execArgv: [], env: { ...process.env, NODE_ENV: "production", NEXT_TELEMETRY_DISABLED: "1" }, silent: true,
});
child.on("message", event => events.push(event));
child.stdout.on("data", value => { log += value; }); child.stderr.on("data", value => { log += value; });
let startupError; child.on("error", error => { startupError = error; });
const report = { status: "FAIL", sourceHead: process.env.SOURCE_HEAD ?? null, checkoutHead: spawnSync("git", ["rev-parse", "HEAD"], { cwd: webDir, encoding: "utf8" }).stdout.trim(), fakeClock: false, checks: [], sourceSha256: {} };
const root = "/api/demo/assessments/attempts";
const payload = { assessmentId: "quiz-q-1" };
const groupCookie = group => `securitylearning-demo-session=${group}`;
async function waitFor(predicate, timeout = 5000) {
  const end = Date.now() + timeout;
  while (!predicate()) {
    if (startupError) throw startupError;
    assert.equal(child.exitCode, null, log);
    assert.ok(Date.now() < end, "capacity probe event deadline exceeded"); await delay(10);
  }
}
function prepare(path, body, cookie, gated = false) {
  const id = `capacity-${++sequence}`;
  const bytes = Buffer.from(JSON.stringify(body));
  let settled = false;
  const req = request(base + path, { method: "POST", headers: { origin: base, "content-type": "application/json", cookie,
    "content-length": bytes.length, "x-lifecycle-id": id, connection: "close" } });
  requests.add(req); req.once("close", () => requests.delete(req));
  req.setTimeout(12_000, () => req.destroy(new Error("capacity request exceeded deadline")));
  const pending = new Promise((resolve, reject) => {
    req.once("error", reject);
    req.once("response", response => {
      const chunks = []; let size = 0;
      response.on("data", chunk => { size += chunk.length; if (size > 32 * 1024) response.destroy(new Error("oversized fixture response")); else chunks.push(chunk); });
      response.once("error", reject);
      response.once("end", () => {
        try { resolve({ status: response.statusCode, body: JSON.parse(Buffer.concat(chunks).toString()), cookies: response.headers["set-cookie"] ?? [], errorCode: response.headers["x-demo-error"] }); }
        catch (error) { reject(error); }
      });
    });
  }).finally(() => { settled = true; });
  void pending.catch(() => {});
  if (gated) { req.flushHeaders(); req.write(bytes.subarray(0, -1)); } else req.end(bytes);
  return { id, pending, settled: () => settled, release() { req.end(bytes.subarray(-1)); } };
}
async function wave(path, bodies, cookie) {
  const items = bodies.map(body => prepare(path, body, cookie, true));
  await waitFor(() => items.every(item => events.some(event => event.id === item.id && event.event === "started")));
  assert.ok(items.every(item => !item.settled()), "partial bodies must not commit early");
  return items;
}
function rejected(response, status, code) {
  assert.equal(response.status, status);
  assert.ok(isDeepStrictEqual(response.body, { error: code }), "rejected response must retain its controlled error body");
  assert.equal(response.cookies.length, 0, "rejected response must not set a capability cookie");
  assert.equal(response.errorCode, code === "DEMO_CAPACITY_REACHED" ? code : undefined);
}
function capability(response) {
  return response.cookies.find(value => value.startsWith(`securitylearning-demo-attempt-${response.body.attemptId}=`)).split(";")[0];
}
async function owned(attempt) {
  const response = await fetch(`${base}${root}/${attempt.body.attemptId}`, { headers: { cookie: capability(attempt) }, signal: AbortSignal.timeout(5000) });
  assert.equal(response.status, 200); return response.json();
}
try {
  await waitFor(() => events.some(event => event.event === "ready"), 60_000);
  const ready = events.find(event => event.event === "ready"); report.runtime = ready; base = `http://localhost:${ready.port}`;
  for (const path of ["lib/server/demo-attempt-store.ts", "lib/server/demo-assessment-http.ts", "lib/server/demo-assessment-fixture.ts", "scripts/verify-demo-capacity.mjs", "tests/demo-capacity-lifecycle.test.ts"]) {
    report.sourceSha256[path] = createHash("sha256").update(await readFile(new URL("../" + path, import.meta.url))).digest("hex");
  }
  const warm = await prepare(root, {}, "").pending; rejected(warm, 400, "INVALID_ASSESSMENT");
  const sameGroup = randomUUID();
  const creates = await wave(root, Array.from({ length: 24 }, () => payload), groupCookie(sameGroup));
  creates.forEach(item => item.release()); const responses = await Promise.all(creates.map(item => item.pending));
  const accepted = responses.filter(item => item.status === 201);
  assert.equal(accepted.length, 16); assert.equal(new Set(accepted.map(item => item.body.attemptId)).size, 16);
  for (const response of responses) if (response.status !== 201) rejected(response, 503, "DEMO_CAPACITY_REACHED");
  report.checks.push({ name: "one-group overlapping creation", status: "PASS", startedBeforeRelease: 24, accepted: 16, capacityRejected: 8 });

  // Bring the process to 127 entries with seven additional bounded groups.
  const groups = Array.from({ length: 7 }, () => randomUUID());
  for (let index = 0; index < 111; index++) {
    const response = await prepare(root, payload, groupCookie(groups[Math.floor(index / 16)])).pending;
    assert.equal(response.status, 201); accepted.push(response);
  }
  assert.equal(accepted.length, 127);
  const pending = await wave(root, Array.from({ length: 8 }, () => payload), groupCookie(randomUUID()));
  const last = await prepare(root, payload, groupCookie(randomUUID())).pending;
  assert.equal(last.status, 201); accepted.push(last);
  assert.ok(pending.every(item => !item.settled()), "incomplete bodies must not reserve the last slot");
  pending.forEach(item => item.release());
  for (const response of await Promise.all(pending.map(item => item.pending))) rejected(response, 503, "DEMO_CAPACITY_REACHED");
  assert.ok(isDeepStrictEqual(await owned(accepted[0]), accepted[0].body), "first live attempt must remain unchanged");
  assert.ok(isDeepStrictEqual(await owned(last), last.body), "last admitted attempt must remain unchanged");
  rejected(await prepare(root, payload, groupCookie(randomUUID())).pending, 503, "DEMO_CAPACITY_REACHED");
  report.checks.push({ name: "last global slot and pending body admission", status: "PASS", liveAttempts: 128, pendingBeforeFastCreate: 8, fastAccepted: 1, pendingCapacityRejected: 8, existingAttemptsPreserved: true });

  const target = accepted[0];
  const path = `${root}/${target.body.attemptId}/submit`;
  const bodies = Array.from({ length: 12 }, (_, index) => ({ assessmentId: target.body.assessmentId,
    answers: target.body.items.map(item => ({ itemId: item.itemId, choice: index % 2 })) }));
  const submissions = await wave(path, bodies, capability(target));
  submissions.forEach(item => item.release());
  const results = await Promise.all(submissions.map(item => item.pending));
  const successful = results.filter(item => item.status === 200);
  assert.equal(successful.length, 6); assert.equal(results.filter(item => item.status === 409).length, 6);
  const stored = await owned(target);
  for (const result of results) {
    if (result.status === 200) assert.ok(isDeepStrictEqual(result.body, stored), "concurrent response must match the immutable stored result");
    else rejected(result, 409, "ALREADY_SUBMITTED");
  }
  assert.equal(stored.expiresAt, target.body.expiresAt);
  report.checks.push({ name: "conflicting submissions at full capacity", status: "PASS", pendingBeforeRelease: 12, matching: 6, conflicting: 6, identicalStoredResult: true, originalExpiry: true });
  await waitFor(() => submissions.every(item => events.some(event => event.id === item.id && event.event === "returned")));
  report.requests = sequence; report.status = "PASS";
} catch (error) { report.error = error.stack; report.serverLog = log; process.exitCode = 1; }
finally {
  for (const req of requests) req.destroy();
  if (child.exitCode === null && child.signalCode === null) {
    const done = once(child, "exit"); child.kill("SIGTERM"); const force = setTimeout(() => child.kill("SIGKILL"), 5000);
    await done; clearTimeout(force);
  }
  const folder = new URL("../test-results/lifecycle-review/", import.meta.url); await mkdir(folder, { recursive: true });
  await writeFile(new URL("capacity-wire.json", folder), JSON.stringify(report, null, 2) + "\n");
  console.log(JSON.stringify(report, null, 2));
}
