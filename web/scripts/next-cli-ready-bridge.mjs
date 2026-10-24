// Test-process preload only. Observe the real CLI's owned Next worker without
// changing its arguments, messages, application handlers or installed files.
import childProcess from "node:child_process";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
const expectedEntry = process.env.SECURITYLEARNING_NEXT_WORKER_ENTRY;
const expectedPort = Number(process.env.SECURITYLEARNING_NEXT_READY_PORT);

if (expectedEntry && Number.isInteger(expectedPort) && process.send) {
  const originalFork = childProcess.fork;
  childProcess.fork = function (...args) {
    const worker = originalFork.apply(this, args);
    const entry = args[0] instanceof URL ? fileURLToPath(args[0]) : resolve(args[0]);
    if (entry === resolve(expectedEntry)) {
      let forwarded = false;
      worker.on("message", message => {
        if (forwarded || message?.nextServerReady !== true
          || Number(message.port) !== expectedPort || typeof message.distDir !== "string"
          || !message.distDir || !process.connected) return;
        forwarded = true;
        process.send({
          event: "securitylearning-next-cli-ready-v1",
          cliPid: process.pid, workerPid: worker.pid,
          port: expectedPort, distDir: message.distDir,
        }, () => {});
      });
    }
    return worker;
  };
}
