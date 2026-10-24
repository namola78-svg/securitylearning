// @vitest-environment node
import { randomUUID } from "node:crypto";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";
import { createAttempt, submitAttempt } from "@/lib/server/demo-assessment-http";
import { createDemoAttemptStore, demoAttemptStore, DEMO_TTL_MS } from "@/lib/server/demo-attempt-store";
import type { DemoAttempt, DemoResult } from "@/lib/demo-assessment";

const base = "https://demo.example";
const root = "/api/demo/assessments/attempts";
const epoch = Date.parse("2026-10-20T00:00:00Z");
const group = "00000000-0000-4000-8000-000000000001";
const otherGroup = "00000000-0000-4000-8000-000000000002";
const createBody = { assessmentId: "quiz-q-1" };
const controllers: ReadableStreamDefaultController<Uint8Array>[] = [];
let time: number;
let store: ReturnType<typeof createDemoAttemptStore>;
beforeEach(() => {
  time = epoch;
  store = createDemoAttemptStore({ now: () => time });
  // Isolate this file's route calls without changing product capacity, TTL or fixtures.
  vi.spyOn(demoAttemptStore, "create").mockImplementation(store.create);
  vi.spyOn(demoAttemptStore, "get").mockImplementation(store.get);
  vi.spyOn(demoAttemptStore, "submit").mockImplementation(store.submit);
});
afterEach(() => {
  for (const controller of controllers.splice(0)) {
    try { controller.error(new Error("test cleanup")); } catch { /* Already closed. */ }
  }
  vi.restoreAllMocks();
});
function held(body: unknown, cookie = `securitylearning-demo-session=${group}`, path = root) {
  let input!: ReadableStreamDefaultController<Uint8Array>;
  const bytes = new TextEncoder().encode(JSON.stringify(body));
  const stream = new ReadableStream<Uint8Array>({ start(controller) { input = controller; controllers.push(controller); } });
  const request = new NextRequest(base + path, {
    method: "POST", headers: { origin: base, "content-type": "application/json", cookie }, body: stream,
    ...{ duplex: "half" as const },
  });
  input.enqueue(bytes.subarray(0, -1));
  return { request, finish() { input.enqueue(bytes.subarray(-1)); input.close(); } };
}
function answers(attempt: DemoAttempt, choice: number | null = null) {
  return { assessmentId: attempt.assessmentId, answers: attempt.items.map(item => ({ itemId: item.itemId, choice })) };
}
function fill(count: number) {
  return Array.from({ length: count }, (_, index) => {
    const accessKey = randomUUID();
    return { attempt: store.create("quiz-q-1", index < 16 ? group : `seed-group-${Math.floor(index / 16)}`, accessKey), accessKey };
  });
}
async function capacityFailure(response: Response) {
  expect(response.status).toBe(503);
  expect(await response.json()).toEqual({ error: "DEMO_CAPACITY_REACHED" });
  expect(response.headers.get("X-Demo-Error")).toBe("DEMO_CAPACITY_REACHED");
  expect(response.headers.has("set-cookie")).toBe(false);
}
function key(response: Response, attempt: DemoAttempt) {
  return response.headers.getSetCookie().find(value => value.startsWith(`securitylearning-demo-attempt-${attempt.attemptId}=`))!.split(";")[0].split("=")[1];
}

describe("default demo capacity and overlapping body completion", () => {
  it("admits exactly sixteen of twenty-four pending creates in one group", async () => {
    const wave = Array.from({ length: 24 }, () => held(createBody));
    const pending = wave.map(item => createAttempt(item.request));
    expect(demoAttemptStore.create).not.toHaveBeenCalled();
    wave.forEach(item => item.finish());
    const responses = await Promise.all(pending);
    expect(responses.filter(response => response.status === 201)).toHaveLength(16);
    const ids = new Set<string>();
    for (const response of responses) {
      if (response.status !== 201) { await capacityFailure(response); continue; }
      const attempt = await response.json() as DemoAttempt;
      ids.add(attempt.attemptId);
      expect(store.get(attempt.attemptId, key(response, attempt))).toEqual(attempt);
    }
    expect(ids.size).toBe(16);
  });

  it("admits exactly one concurrent create for the last global slot without evicting live entries", async () => {
    const seeded = fill(127);
    const wave = Array.from({ length: 12 }, () => held(createBody, `securitylearning-demo-session=${otherGroup}`));
    const pending = wave.map(item => createAttempt(item.request));
    wave.forEach(item => item.finish());
    const responses = await Promise.all(pending);
    expect(responses.filter(response => response.status === 201)).toHaveLength(1);
    for (const response of responses) if (response.status !== 201) await capacityFailure(response);
    for (const { attempt, accessKey } of seeded) expect(store.get(attempt.attemptId, accessKey)).toEqual(attempt);
    expect(() => store.create("quiz-q-1", "another-group")).toThrow("DEMO_CAPACITY_REACHED");
  });

  it("does not reserve the last slot for a partial body that finishes after another create", async () => {
    fill(127);
    const slow = held(createBody, `securitylearning-demo-session=${otherGroup}`); const pending = createAttempt(slow.request);
    const accepted = store.create("quiz-q-1", "fast-group", "fast-access-key");
    slow.finish(); await capacityFailure(await pending);
    expect(store.get(accepted.attemptId, "fast-access-key")).toEqual(accepted);
  });

  it("serializes conflicting submissions while full and keeps all matching responses identical", async () => {
    const [{ attempt, accessKey }] = fill(128);
    const cookie = `securitylearning-demo-attempt-${attempt.attemptId}=${accessKey}`;
    const wave = Array.from({ length: 12 }, (_, index) => held(answers(attempt, index % 2), cookie, `${root}/${attempt.attemptId}/submit`));
    const pending = wave.map(item => submitAttempt(item.request, attempt.attemptId));
    expect(demoAttemptStore.submit).not.toHaveBeenCalled();
    wave.forEach(item => item.finish());
    const responses = await Promise.all(pending);
    expect(responses.filter(response => response.status === 200)).toHaveLength(6);
    expect(responses.filter(response => response.status === 409)).toHaveLength(6);
    const stored = store.get(attempt.attemptId, accessKey) as DemoResult;
    for (const response of responses) expect(await response.json()).toEqual(response.status === 200 ? stored : { error: "ALREADY_SUBMITTED" });
    expect(stored.expiresAt).toBe(attempt.expiresAt);
    expect(() => store.create("quiz-q-1", "another-group")).toThrow("DEMO_CAPACITY_REACHED");
  });

  it("reclaims global and group capacity at exact expiry when queued bodies complete, preserving a younger entry", async () => {
    const seeded = fill(127);
    // The first seed group is already full before expiry.
    time = epoch + DEMO_TTL_MS - 1;
    const younger = store.create("quiz-q-1", "younger", "younger-key");
    const wave = Array.from({ length: 12 }, () => held(createBody, "securitylearning-demo-session=" + group));
    const pending = wave.map(item => createAttempt(item.request));
    time = epoch + DEMO_TTL_MS;
    wave.forEach(item => item.finish());
    const responses = await Promise.all(pending);
    expect(responses.every(response => response.status === 201)).toBe(true);
    expect(store.get(younger.attemptId, "younger-key")).toEqual(younger);
    for (const { attempt, accessKey } of seeded) expect(() => store.get(attempt.attemptId, accessKey)).toThrow("ATTEMPT_UNAVAILABLE");
  });

  it("does not extend creation TTL through reads, submission or matching retries", () => {
    const attempt = store.create("quiz-q-1", group, "key");
    time = epoch + DEMO_TTL_MS - 2;
    const result = store.submit(attempt.attemptId, "key", answers(attempt));
    time++;
    expect(store.get(attempt.attemptId, "key")).toEqual(result);
    expect(store.submit(attempt.attemptId, "key", answers(attempt))).toEqual(result);
    time++;
    expect(() => store.get(attempt.attemptId, "key")).toThrow("ATTEMPT_UNAVAILABLE");
    expect(() => store.submit(attempt.attemptId, "key", answers(attempt))).toThrow("ATTEMPT_UNAVAILABLE");
  });

  it("rechecks expiry after a pending submission body completes", async () => {
    const accessKey = randomUUID();
    const attempt = store.create("quiz-q-1", group, accessKey);
    time = epoch + DEMO_TTL_MS - 1;
    const younger = store.create("quiz-q-1", "younger", "younger-key");
    const upload = held(answers(attempt), `securitylearning-demo-attempt-${attempt.attemptId}=${accessKey}`, `${root}/${attempt.attemptId}/submit`);
    const pending = submitAttempt(upload.request, attempt.attemptId);
    time++;
    upload.finish(); const response = await pending;
    expect(response.status).toBe(404); expect(await response.json()).toEqual({ error: "ATTEMPT_UNAVAILABLE" });
    expect(response.headers.has("set-cookie")).toBe(false);
    expect(store.get(younger.attemptId, "younger-key")).toEqual(younger);
  });
});
