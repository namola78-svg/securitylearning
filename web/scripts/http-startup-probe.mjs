import { mkdir, writeFile } from "node:fs/promises";
import { dirname } from "node:path";
import { performance } from "node:perf_hooks";
import { fileURLToPath } from "node:url";

// Test-harness evidence only. Never record URLs, headers, cookies or body text.
export function createStartupTrace(mode) {
  const start = performance.now();
  const report = { schema: "securitylearning.http-startup.v1", mode, probePath: "/", outcome: "RUNNING", source: null, events: [] };
  return {
    report,
    record(event, fields = {}) {
      report.events.push({ sequence: report.events.length + 1, elapsedMs: Number((performance.now() - start).toFixed(3)), observedAt: new Date().toISOString(), event, ...fields });
    },
    finish(outcome, error) {
      report.outcome = outcome;
      this.record(outcome === "PASS" ? "startup-pass" : "startup-fail", error ? { errorName: error.name } : {});
    },
  };
}

// The default is the existing request deadline. Shorter test deadlines are
// injected by the loopback regression tests; there is no environment override.
export async function requestStartupPage(url, trace, { fetchImpl = fetch, timeoutMs = 30_000 } = {}) {
  const signal = AbortSignal.timeout(timeoutMs);
  let phase = "await-headers";
  const aborted = () => trace.record("probe-abort", { phase, reasonName: signal.reason?.name ?? "Error" });
  signal.addEventListener("abort", aborted, { once: true });
  trace.record("probe-send", { timeoutMs });
  try {
    const response = await fetchImpl(url, { redirect: "manual", headers: { "accept-language": "ko" }, signal });
    phase = "await-body";
    trace.record("probe-headers", { status: response.status });
    const html = await response.text();
    trace.record("probe-body-complete");
    return { response, html };
  } catch (error) {
    trace.record("probe-error", { phase, errorName: error.name, aborted: signal.aborted });
    throw error;
  } finally {
    signal.removeEventListener("abort", aborted);
  }
}

export async function writeStartupTrace(file, trace) {
  const target = file instanceof URL ? fileURLToPath(file) : file;
  await mkdir(dirname(target), { recursive: true });
  await writeFile(target, `${JSON.stringify(trace.report, null, 2)}\n`, "utf8");
}
