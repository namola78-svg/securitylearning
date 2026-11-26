// @vitest-environment node
import { getEventListeners } from "node:events";
import { afterEach, describe, expect, it, vi } from "vitest";
import { createEligibilitySnapshotModel, REQUIRED_MODEL_EVIDENCE } from "@/lib/server/eligibility-snapshot-model";

const NOW = 1_792_800_000_000;
const USER = "00000000-0000-4000-8000-0000000000a1";
const target = Object.freeze({ contentId: "content:invented", contentVersionId: "revision:invented", conceptId: "concept:invented", programmeId: "cred:invented", programmeVersionId: "standard:invented" });
const principal = () => ({ userId: USER, expiresAt: NOW + 10_000 });
const snapshot = () => ({
  schemaVersion: "ELIGIBILITY_MODEL_V1", provenance: "SYNTHETIC_TEST", snapshotId: "snapshot:invented",
  capturedAt: NOW - 1, validUntil: NOW + 10_000, learnerId: USER, target,
  content: { dataLane: "OPERATIONAL", reviewState: "PUBLISHABLE", publicationStatus: "PUBLISHABLE", rightsStatus: "AUTHORIZED" },
  evidence: REQUIRED_MODEL_EVIDENCE.map(kind => ({
    kind, evidenceId: `assertion:${kind}`, sourceRef: `source:invented:${kind}`, authority: "SERVER_STUB",
    snapshotId: "snapshot:invented", learnerId: USER, target, checkedAt: NOW - 1,
    validFrom: NOW - 100, validUntil: NOW + 10_000, verdict: "ELIGIBLE",
  })),
});
type Ports = Parameters<typeof createEligibilitySnapshotModel>[0];
function model(overrides: Partial<Ports> = {}) {
  return createEligibilitySnapshotModel({ readPrincipal: async () => principal(), loadSnapshot: async () => snapshot(),
    now: Date.now, maxSnapshotAgeMs: 1000, evaluationTimeoutMs: 100, ...overrides });
}
function deferred() {
  let resolve!: (value: unknown) => void;
  let reject!: (error: Error) => void;
  const promise = new Promise<unknown>((yes, no) => { resolve = yes; reject = no; });
  return { promise, resolve, reject };
}
function blocked(value: Awaited<ReturnType<ReturnType<typeof model>>>) {
  expect(value).toMatchObject({ decision: "HOLD", reasons: ["MODEL_INTERRUPTED"],
    operationalAllowed: false, writeAllowed: false, projectionAllowed: false });
  for (const secret of [USER, target.contentId, "snapshot:invented", "secret abort reason"]) {
    expect(JSON.stringify(value)).not.toContain(secret);
  }
}
afterEach(() => { vi.useRealTimers(); });

describe("server-owned evaluation deadline and cancellation (synthetic only)", () => {
  it("does not start identity or snapshot work for an already-aborted request", async () => {
    vi.useFakeTimers({ now: NOW });
    const ac = new AbortController(); ac.abort("secret abort reason");
    const readPrincipal = vi.fn(async () => principal()); const loadSnapshot = vi.fn(async () => snapshot());
    blocked(await model({ readPrincipal, loadSnapshot })(target, ac.signal));
    expect(readPrincipal).not.toHaveBeenCalled(); expect(loadSnapshot).not.toHaveBeenCalled();
    expect(getEventListeners(ac.signal, "abort")).toHaveLength(0); expect(vi.getTimerCount()).toBe(0);
  });
  it.each(["identity", "snapshot"])("bounds a never-settling %s port and detaches listeners", async port => {
    vi.useFakeTimers({ now: NOW });
    let observed!: AbortSignal;
    const hang = (signal: AbortSignal) => { observed = signal; return new Promise<unknown>(() => {}); };
    const loadSnapshot = vi.fn(async (_target, _principal, signal: AbortSignal) => port === "snapshot" ? hang(signal) : snapshot());
    const evaluate = model({ readPrincipal: async signal => port === "identity" ? hang(signal) : principal(), loadSnapshot });
    const ac = new AbortController(); const pending = evaluate(target, ac.signal);
    await vi.advanceTimersByTimeAsync(100);
    blocked(await pending); expect(observed.aborted).toBe(true);
    expect(getEventListeners(observed, "abort")).toHaveLength(0);
    expect(getEventListeners(ac.signal, "abort")).toHaveLength(0); expect(vi.getTimerCount()).toBe(0);
    if (port === "identity") expect(loadSnapshot).not.toHaveBeenCalled();
  });
  it.each(["identity", "snapshot"])("cancels during %s and ignores a late positive value", async port => {
    vi.useFakeTimers({ now: NOW });
    const work = deferred(); const ac = new AbortController(); let observed!: AbortSignal;
    const loadSnapshot = vi.fn(async (_target, _principal, signal: AbortSignal) => {
      observed = signal; return port === "snapshot" ? work.promise : snapshot();
    });
    const pending = model({ readPrincipal: async signal => { observed = signal; return port === "identity" ? work.promise : principal(); }, loadSnapshot })(target, ac.signal);
    await vi.advanceTimersByTimeAsync(0); ac.abort("secret abort reason");
    const value = await pending; blocked(value); expect(observed.aborted).toBe(true);
    work.resolve(port === "identity" ? principal() : snapshot()); await vi.advanceTimersByTimeAsync(0);
    blocked(value); expect(vi.getTimerCount()).toBe(0);
    if (port === "identity") expect(loadSnapshot).not.toHaveBeenCalled();
  });
  it("observes a port rejection after timeout without an unhandled rejection", async () => {
    vi.useFakeTimers({ now: NOW });
    const work = deferred(); const pending = model({ loadSnapshot: () => work.promise })(target);
    await vi.advanceTimersByTimeAsync(100); blocked(await pending);
    work.reject(new Error("secret exception payload")); await vi.advanceTimersByTimeAsync(0);
    expect(vi.getTimerCount()).toBe(0);
  });
  it("uses one budget across identity and snapshot instead of resetting it for each read", async () => {
    vi.useFakeTimers({ now: NOW });
    const identity = deferred(); const loadSnapshot = vi.fn(() => new Promise<unknown>(() => {}));
    const pending = model({ readPrincipal: () => identity.promise, loadSnapshot })(target);
    await vi.advanceTimersByTimeAsync(60); identity.resolve(principal()); await vi.advanceTimersByTimeAsync(0);
    expect(loadSnapshot).toHaveBeenCalledOnce(); await vi.advanceTimersByTimeAsync(40);
    blocked(await pending); expect(vi.getTimerCount()).toBe(0);
  });
  it("contains abort concurrent with loader completion", async () => {
    vi.useFakeTimers({ now: NOW });
    const ac = new AbortController();
    const value = await model({ loadSnapshot: async () => { ac.abort(); return snapshot(); } })(target, ac.signal);
    blocked(value); expect(vi.getTimerCount()).toBe(0);
  });
  it("clears cancellation listeners and timer on a successful synthetic evaluation", async () => {
    vi.useFakeTimers({ now: NOW });
    const ac = new AbortController(); let internal!: AbortSignal;
    const value = await model({ loadSnapshot: async (_target, _principal, signal) => { internal = signal; return snapshot(); } })(target, ac.signal);
    expect(value).toMatchObject({ decision: "ELIGIBLE", operationalAllowed: false, writeAllowed: false, projectionAllowed: false });
    expect(getEventListeners(ac.signal, "abort")).toHaveLength(0); expect(getEventListeners(internal, "abort")).toHaveLength(0);
    expect(vi.getTimerCount()).toBe(0); ac.abort(); expect(internal.aborted).toBe(false);
  });
  it.each(["identity", "snapshot"])("cleans up after a synchronous %s fault", async port => {
    vi.useFakeTimers({ now: NOW });
    const fail = () => { throw new Error("private port exception"); }; const ac = new AbortController();
    const value = await model(port === "identity" ? { readPrincipal: fail } : { loadSnapshot: fail })(target, ac.signal);
    expect(value.decision).toBe("HOLD"); expect(JSON.stringify(value)).not.toContain("private port exception");
    expect(getEventListeners(ac.signal, "abort")).toHaveLength(0); expect(vi.getTimerCount()).toBe(0);
  });
  it.each([undefined, 0, -1, 0.5, Number.NaN, Number.POSITIVE_INFINITY, 2_147_483_648])("requires a valid explicit server read budget %s", evaluationTimeoutMs => {
    expect(() => model({ evaluationTimeoutMs })).toThrow("INVALID_MODEL_CONFIGURATION");
  });
});
