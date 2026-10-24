// @vitest-environment node
import { randomBytes, randomUUID } from "node:crypto";
import { describe, expect, it } from "vitest";
import { NextRequest } from "next/server";
import { createDemoAttemptStore } from "@/lib/server/demo-attempt-store";
import { getDemoDefinition } from "@/lib/server/demo-assessment-fixture";
import { createAttempt, getAttempt } from "@/lib/server/demo-assessment-http";

const token = () => randomBytes(32).toString("hex");
const base = "https://creation.example";
function request(key: string | undefined, assessmentId = "quiz-q-1", headers: Record<string, string> = {}) {
  return new NextRequest(`${base}/api/demo/assessments/attempts`, {
    method: "POST", headers: { origin: base, "content-type": "application/json", ...(key === undefined ? {} : { "X-Demo-Creation-Token": key }), ...headers },
    body: JSON.stringify({ assessmentId }),
  });
}
const capability = (response: Response, id: string) => response.headers.getSetCookie()
  .find(value => value.startsWith(`securitylearning-demo-attempt-${id}=`))!.split(";")[0];

describe("bounded creation recovery store", () => {
  it("replays the exact creation and original capability before capacity checks without extending expiry", () => {
    let now = 1000;
    const store = createDemoAttemptStore({ capacity: 1, perOwner: 1, now: () => now });
    const key = token();
    const first = store.createRecoverable("quiz-q-1", "owner-a", "access-a", key);
    now += 60_000;
    const replay = store.createRecoverable("quiz-q-1", "lost-or-replaced-group", "unused-new-access", key);
    expect(replay).toEqual({ ...first, replayed: true });
    expect(replay.attempt.expiresAt).toBe(first.attempt.expiresAt);
    expect(() => store.create("quiz-q-1", "other")).toThrow("DEMO_CAPACITY_REACHED");
    expect(store.get(first.attempt.attemptId, "access-a")).toEqual(first.attempt);
    expect(() => store.get(first.attempt.attemptId, "unused-new-access")).toThrow("ATTEMPT_UNAVAILABLE");
  });
  it("binds a token to its original assessment and never reveals a result on a creation replay", () => {
    const store = createDemoAttemptStore(), key = token();
    const first = store.createRecoverable("quiz-q-1", "owner", "access", key);
    const result = store.submit(first.attempt.attemptId, "access", { assessmentId: "quiz-q-1", answers: [{ itemId: "item-1", choice: 0 }] });
    expect(() => store.createRecoverable("demo-foundations", "owner", "unused", key)).toThrow("DEMO_CREATION_CONFLICT");
    const replay = store.createRecoverable("quiz-q-1", "owner", "unused", key);
    expect(replay.attempt).toEqual(first.attempt);
    expect(JSON.stringify(replay.attempt)).not.toMatch(/correctChoice|explanation|selectedChoice/);
    expect(store.get(first.attempt.attemptId, "access")).toEqual(result);
  });
  it("rechecks current eligibility before replaying and does not issue an alternative attempt", () => {
    let eligible = true;
    const store = createDemoAttemptStore({ definition: id => eligible ? getDemoDefinition(id) : undefined, capacity: 1 });
    const key = token(), first = store.createRecoverable("quiz-q-1", "owner", "access", key);
    eligible = false;
    expect(() => store.createRecoverable("quiz-q-1", "other", "other", key)).toThrow("DEMO_DATA_UNAVAILABLE");
    eligible = true;
    expect(store.createRecoverable("quiz-q-1", "other", "other", key).attempt).toEqual(first.attempt);
    expect(() => store.create("quiz-q-1", "other")).toThrow("DEMO_CAPACITY_REACHED");
  });
  it("prunes recovery indexes with attempts and does not resurrect expired IDs", () => {
    let now = 1000;
    const store = createDemoAttemptStore({ capacity: 1, perOwner: 1, ttlMs: 1000, now: () => now });
    const key = token(), first = store.createRecoverable("quiz-q-1", "owner", "access", key);
    now += 1001;
    const next = store.createRecoverable("quiz-q-1", "owner", "new-access", key);
    expect(next.replayed).toBe(false);expect(next.attempt.attemptId).not.toBe(first.attempt.attemptId);
    expect(() => store.get(first.attempt.attemptId, "access")).toThrow("ATTEMPT_UNAVAILABLE");
  });
});

describe("creation recovery HTTP boundary", () => {
  it("recovers a committed creation even when all first-response cookies were lost", async () => {
    const key = token(), first = await createAttempt(request(key));
    expect(first.status).toBe(201);const attempt = await first.json();
    const replay = await createAttempt(request(key));
    expect(replay.status).toBe(200);expect(await replay.json()).toEqual(attempt);
    expect(capability(replay, attempt.attemptId)).toBe(capability(first, attempt.attemptId));
    const header = replay.headers.getSetCookie().find(value => value.startsWith(`securitylearning-demo-attempt-${attempt.attemptId}=`))!;
    expect(header).toMatch(/HttpOnly/i);expect(header).toMatch(/SameSite=strict/i);
    expect(header).toContain(`Path=/api/demo/assessments/attempts/${attempt.attemptId}`);
    expect(replay.headers.get("cache-control")).toContain("no-store");
    expect(JSON.stringify(attempt)).not.toContain(key);
    const url = `${base}/api/demo/assessments/attempts/${attempt.attemptId}`;
    expect((await getAttempt(new NextRequest(url), attempt.attemptId)).status).toBe(404);
    const owned = await getAttempt(new NextRequest(url, { headers: { cookie: capability(replay, attempt.attemptId) } }), attempt.attemptId);
    expect(owned.status).toBe(200);expect(await owned.json()).toEqual(attempt);
  });
  it("concurrent identical requests create exactly one attempt and distinct tokens remain independent", async () => {
    const key = token();
    const responses = await Promise.all(Array.from({ length: 6 }, () => createAttempt(request(key))));
    expect(responses.map(r => r.status).sort()).toEqual([200, 200, 200, 200, 200, 201]);
    const attempts = await Promise.all(responses.map(r => r.json()));
    expect(new Set(attempts.map(a => a.attemptId)).size).toBe(1);
    const other = await createAttempt(request(token()));expect(other.status).toBe(201);
    expect((await other.json()).attemptId).not.toBe(attempts[0].attemptId);
  });
  it.each(["", "a".repeat(63), "A".repeat(64), "a".repeat(65), "a".repeat(64) + ", " + "a".repeat(64)])("rejects malformed tokens without issuing cookies", async key => {
    const response = await createAttempt(request(key));
    expect(response.status).toBe(400);expect(await response.json()).toEqual({ error: "INVALID_CREATION_TOKEN" });
    expect(response.headers.has("set-cookie")).toBe(false);
  });
  it("rejects cross-origin replay and token/assessment conflicts without capability disclosure", async () => {
    const key = token();expect((await createAttempt(request(key))).status).toBe(201);
    const foreign = await createAttempt(request(key, "quiz-q-1", { origin: "https://foreign.invalid" }));
    expect(foreign.status).toBe(403);expect(foreign.headers.has("set-cookie")).toBe(false);
    const conflict = await createAttempt(request(key, "demo-foundations"));
    expect(conflict.status).toBe(409);expect(await conflict.json()).toEqual({ error: "DEMO_CREATION_CONFLICT" });
    expect(conflict.headers.has("set-cookie")).toBe(false);
  });
  it("retains legacy no-token semantics and group cookies alone cannot select an existing creation", async () => {
    const headers = { cookie: `securitylearning-demo-session=${randomUUID()}` };
    const first = await createAttempt(request(undefined, "quiz-q-1", headers));
    const second = await createAttempt(request(undefined, "quiz-q-1", headers));
    expect(first.status).toBe(201);expect(second.status).toBe(201);
    expect((await first.json()).attemptId).not.toBe((await second.json()).attemptId);
  });
});
