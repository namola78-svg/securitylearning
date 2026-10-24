import assert from "node:assert/strict";
import { spawn, spawnSync } from "node:child_process";
import { developmentCliEnvironment, observeNextCliReadiness } from "./next-cli-readiness.mjs";
import { createHash } from "node:crypto";
import { once } from "node:events";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { createRequire } from "node:module";
import { createServer } from "node:net";
import { fileURLToPath } from "node:url";
import { setTimeout as delay } from "node:timers/promises";

// Run the existing UI/Axe assertions against an owned, synthetic loopback app.
const mode = process.env.BROWSER_MODE ?? "production";
const suite = process.argv[2] ?? process.env.BROWSER_SUITE ?? "ui";
const scripts = { "recovery-guidance": "verify-recovery-guidance.mjs", "creation-recovery": "verify-creation-recovery.mjs", flashcards: "verify-p1-browser.mjs", "learning-search": "verify-learning-search.mjs", ui: "verify-browser.mjs", assessment: "verify-assessment-browser.mjs", "assessment-recovery": "verify-assessment-recovery.mjs", "assessment-client-lifecycle": "verify-assessment-client-lifecycle.mjs", "assessment-capacity-feedback": "verify-assessment-capacity-feedback.mjs", "assessment-tabs": "verify-assessment-tabs.mjs", "assessment-history": "verify-assessment-history.mjs", "assessment-review": "verify-assessment-review.mjs", "assessment-answer-check": "verify-assessment-answer-check.mjs", "assessment-resume": "verify-assessment-resume.mjs" };
assert.ok(Object.hasOwn(scripts, suite), "invalid BROWSER_SUITE");
assert.ok(["production", "development"].includes(mode), "invalid BROWSER_MODE");
const webDir = fileURLToPath(new URL("../", import.meta.url));
const require = createRequire(import.meta.url);
const outputDir = new URL(`../test-results/${suite}-browser/${mode}/`, import.meta.url);
const evidence = { mode, suite, requestedHead: process.env.SOURCE_HEAD ?? null, passed: false, phase: "source", checks: [] };
let server, serverError;
let serverLog = "";
let browserLog = "";

try {
  const head = spawnSync("git", ["rev-parse", "HEAD"], { cwd: webDir, encoding: "utf8" });
  evidence.checkedOutCommit = head.status === 0 ? head.stdout.trim() : null;
  const tracked = spawnSync("git", ["ls-files", "-z"], { cwd: webDir, encoding: "utf8" });
  if (process.env.CI) assert.equal(tracked.status, 0, "CI source manifest requires git-tracked web files");
  const paths = tracked.status === 0 ? tracked.stdout.split("\0").filter(Boolean)
    : ["scripts/run-browser-ci.mjs", "scripts/verify-browser.mjs", "package.json"];
  evidence.manifestScope = tracked.status === 0 ? "git-tracked web files" : "local runner inputs";
  evidence.sourceSha256 = Object.fromEntries(await Promise.all(paths.map(async path =>
    [path, createHash("sha256").update(await readFile(new URL(`../${path}`, import.meta.url))).digest("hex")])));

  evidence.phase = "server-startup";
  const probe = createServer();
  probe.listen(0, "127.0.0.1");
  await once(probe, "listening");
  const port = probe.address().port;
  await new Promise((resolve, reject) => probe.close(error => error ? reject(error) : resolve()));
  const base = `http://localhost:${port}`;
  const args = mode === "development" ? ["dev", "--webpack"] : ["start"];
  const nextBin = require.resolve("next/dist/bin/next");
  const baseEnv = { ...process.env, NODE_ENV: mode, NEXT_TELEMETRY_DISABLED: "1" };
  server = spawn(process.execPath, [nextBin, ...args, "--hostname", "127.0.0.1", "--port", String(port)], {
    cwd: webDir, env: mode === "development" ? developmentCliEnvironment(nextBin, port, baseEnv) : baseEnv,
    stdio: ["ignore", "pipe", "pipe", ...(mode === "development" ? ["ipc"] : [])],
  });
  const readiness = observeNextCliReadiness(server, mode, port);
  server.on("error", error => { serverError = error; });
  const captureServer = data => { serverLog = (serverLog + data.toString()).slice(-50_000); };
  server.stdout.on("data", captureServer);
  server.stderr.on("data", captureServer);
  const deadline = Date.now() + 90_000;
  while (!readiness.isReady(serverLog)) {
    if (serverError) throw serverError;
    assert.equal(server.exitCode, null, "owned server exited before readiness");
    assert.equal(server.signalCode, null, "owned server terminated before readiness");
    assert.ok(Date.now() < deadline, "owned server startup timed out");
    await delay(100);
  }
  evidence.startupReadiness = readiness.snapshot();

  evidence.phase = "browser-ui";
  const child = spawn(process.execPath, [fileURLToPath(new URL(`./${scripts[suite]}`, import.meta.url))], {
    cwd: webDir, env: { ...process.env, BASE_URL: base }, stdio: ["ignore", "pipe", "pipe"],
  });
  const captureBrowser = (data, stream) => {
    browserLog = (browserLog + data.toString()).slice(-200_000);
    stream.write(data);
  };
  child.stdout.on("data", data => captureBrowser(data, process.stdout));
  child.stderr.on("data", data => captureBrowser(data, process.stderr));
  const childExit = await new Promise((resolve, reject) => {
    child.once("error", reject);
    child.once("close", (code, signal) => resolve({ code, signal }));
  });
  evidence.exitCode = childExit.code;
  evidence.signal = childExit.signal;
  evidence.checks = browserLog.split(/\r?\n/).filter(line => line.startsWith("PASS "));
  evidence.browserVersion = browserLog.match(/^BROWSER_VERSION (.+)$/m)?.[1] ?? null;
  assert.equal(childExit.code, 0, `UI/Axe verification failed (signal: ${childExit.signal ?? "none"}); see browser.log`);
  evidence.passed = true;
  evidence.phase = "complete";
} catch (error) {
  evidence.error = error.stack ?? error.message;
  console.error(`${evidence.phase.toUpperCase()}_FAILURE: ${error.message}`);
  process.exitCode = 1;
} finally {
  try {
    if (server && server.exitCode === null && server.signalCode === null && !serverError) {
      const exited = once(server, "exit");
      server.kill("SIGTERM");
      const timer = setTimeout(() => server.kill("SIGKILL"), 10_000);
      try { await exited; } finally { clearTimeout(timer); }
    }
  } finally {
    await mkdir(outputDir, { recursive: true });
    await writeFile(new URL("results.json", outputDir), JSON.stringify(evidence, null, 2));
    await writeFile(new URL("server.log", outputDir), serverLog);
    await writeFile(new URL("browser.log", outputDir), browserLog);
  }
}
