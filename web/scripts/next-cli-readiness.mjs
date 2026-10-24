import assert from "node:assert/strict";
import { dirname, resolve } from "node:path";

export function developmentCliEnvironment(nextBin, port, env = process.env) {
  const bridge = new URL("./next-cli-ready-bridge.mjs", import.meta.url).href;
  return {
    ...env,
    NODE_OPTIONS: `${env.NODE_OPTIONS ?? ""} --import ${JSON.stringify(bridge)}`.trim(),
    SECURITYLEARNING_NEXT_WORKER_ENTRY: resolve(dirname(nextBin), "../server/lib/start-server.js"),
    SECURITYLEARNING_NEXT_READY_PORT: String(port),
  };
}

export function observeNextCliReadiness(server, mode, port) {
  let ready = null, invalid = null;
  if (mode === "development") server.on("message", message => {
    if (message?.event !== "securitylearning-next-cli-ready-v1") return;
    try {
      assert.equal(message.cliPid, server.pid, "readiness must belong to the owned CLI process");
      assert.equal(message.port, port, "readiness must name the reserved loopback port");
      assert.ok(Number.isInteger(message.workerPid) && message.workerPid > 0, "readiness requires an owned worker PID");
      assert.ok(typeof message.distDir === "string" && message.distDir.length > 0, "readiness requires the initialized worker distDir");
      assert.equal(ready, null, "duplicate worker readiness is not a new startup");
      ready = { ...message, channel: "owned-cli-ipc" };
    } catch (error) { invalid = error; }
  });
  return {
    isReady(log) {
      if (invalid) throw invalid;
      return mode === "development" ? ready !== null : /Ready in/.test(log);
    },
    snapshot() { return ready; },
  };
}
