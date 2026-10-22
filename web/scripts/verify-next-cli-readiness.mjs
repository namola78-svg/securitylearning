import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { EventEmitter, once } from "node:events";
import { mkdtempSync, mkdirSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { developmentCliEnvironment, observeNextCliReadiness } from "./next-cli-readiness.mjs";

const valid = { event: "securitylearning-next-cli-ready-v1", cliPid: 101, workerPid: 102, port: 12345, distDir: ".next/dev" };
function observed(mode = "development") {
  const child = new EventEmitter(); child.pid = 101;
  return { child, observer: observeNextCliReadiness(child, mode, 12345) };
}

test("the early Ready banner cannot authorize a Development request", () => {
  const { child, observer } = observed();
  child.emit("message", { nextWorkerReady: true });
  child.emit("message", { nextServerReady: true });
  assert.equal(observer.isReady("Ready in 1ms"), false); assert.equal(observer.snapshot(), null);
  child.emit("message", valid);
  assert.equal(observer.isReady(""), true); assert.equal(observer.snapshot().channel, "owned-cli-ipc");
});

for (const [label, change] of [
  ["foreign CLI PID", { cliPid: 999 }],
  ["wrong loopback port", { port: 23456 }],
  ["string port", { port: "12345" }],
  ["missing worker PID", { workerPid: undefined }],
  ["zero worker PID", { workerPid: 0 }],
  ["missing distDir", { distDir: undefined }],
  ["empty distDir", { distDir: "" }],
]) test(`rejects ${label} even with an early Ready banner`, () => {
  const { child, observer } = observed(); child.emit("message", { ...valid, ...change });
  assert.throws(() => observer.isReady("Ready in 1ms"));
});

test("duplicate worker readiness fails instead of mixing process identities", () => {
  const { child, observer } = observed(); child.emit("message", valid); child.emit("message", valid);
  assert.throws(() => observer.isReady("Ready in 1ms"), /duplicate/);
});

test("Production keeps the existing CLI startup contract", () => {
  const { observer } = observed("production");
  assert.equal(observer.isReady("starting"), false); assert.equal(observer.isReady("Ready in 20ms"), true);
});

test("preload environment preserves existing Node options and targets one worker path", () => {
  const env = developmentCliEnvironment("/fixture/next/dist/bin/next", 12345, { NODE_OPTIONS: "--no-warnings", SENTINEL: "kept" });
  assert.ok(env.NODE_OPTIONS.startsWith("--no-warnings --import "));
  assert.equal(env.SENTINEL, "kept"); assert.equal(env.SECURITYLEARNING_NEXT_READY_PORT, "12345");
  assert.ok(env.SECURITYLEARNING_NEXT_WORKER_ENTRY.endsWith("server/lib/start-server.js"));
});

test("real CLI preload forwards only the owned worker's completed initialization", async t => {
  const root = mkdtempSync(join(tmpdir(), "next ready fixture "));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  const bin = join(root, "dist/bin/next.cjs"); mkdirSync(join(root, "dist/bin"), { recursive: true }); mkdirSync(join(root, "dist/server/lib"), { recursive: true });
  const wrong = join(root, "unrelated.cjs"), right = join(root, "dist/server/lib/start-server.js");
  writeFileSync(wrong, 'process.send({nextServerReady:true,port:process.env.SECURITYLEARNING_NEXT_READY_PORT,distDir:"wrong"});process.disconnect();');
  writeFileSync(right, 'setTimeout(()=>{process.send({nextServerReady:true,port:process.env.SECURITYLEARNING_NEXT_READY_PORT,distDir:".next/dev"});process.disconnect();},150);');
  writeFileSync(bin, `const cp=require('node:child_process');console.log('Ready in 1ms');const wrong=cp.fork(${JSON.stringify(wrong)});wrong.on('message',()=>{console.log('UNRELATED_WORKER_READY');cp.fork(${JSON.stringify(right)});});`);
  const child = spawn(process.execPath, [bin], { env: developmentCliEnvironment(bin, 12345), stdio: ["ignore", "pipe", "pipe", "ipc"] });
  const observer = observeNextCliReadiness(child, "development", 12345);
  t.after(async () => { if (child.exitCode === null && child.signalCode === null) { const ended = once(child, "exit"); child.kill(); await ended; } });
  let log = "", stderr = ""; child.stdout.on("data", b => { log += b; }); child.stderr.on("data", b => { stderr += b; });
  await once(child.stdout, "data"); assert.match(log, /Ready in/); assert.equal(observer.isReady(log), false);
  const ended = once(child, "exit"); await ended;
  assert.equal(child.exitCode, 0, stderr); assert.match(log, /UNRELATED_WORKER_READY/);
  assert.equal(observer.isReady(log), true); assert.equal(observer.snapshot().cliPid, child.pid);
  assert.equal(observer.snapshot().distDir, ".next/dev");
});
