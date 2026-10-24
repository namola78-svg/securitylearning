// @vitest-environment node
import { randomBytes } from "node:crypto";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";
import { createAttempt, getAttempt, submitAttempt } from "@/lib/server/demo-assessment-http";
import { DEMO_TTL_MS } from "@/lib/server/demo-attempt-store";

// Keep the real store implementation; only its clock is indirect so the HTTP
// handler and store observe the same controlled Date without mocking replies.
vi.mock("@/lib/server/demo-attempt-store", async importOriginal => {
  const actual = await importOriginal<typeof import("@/lib/server/demo-attempt-store")>();
  return { ...actual, demoAttemptStore: actual.createDemoAttemptStore({ now: () => Date.now() }) };
});

const base = "https://cookie-ttl.example";
const root = `${base}/api/demo/assessments/attempts`;
const started = Date.parse("2026-10-22T00:00:00Z");
function createRequest(token: string) {
  return new NextRequest(root, {
    method: "POST", headers: { origin: base, "content-type": "application/json", "X-Demo-Creation-Token": token },
    body: JSON.stringify({ assessmentId: "quiz-q-1" }),
  });
}
function accessCookie(response: Response, id: string) {
  const value = response.headers.getSetCookie().find(header => header.startsWith(`securitylearning-demo-attempt-${id}=`));
  expect(value).toBeDefined();
  return value!;
}
function maxAge(cookie: string) {
  const value = /(?:^|;\s*)Max-Age=(\d+)(?:;|$)/i.exec(cookie);
  expect(value).not.toBeNull();
  return Number(value![1]);
}
function ownedRequest(id: string, cookie: string) {
  return new NextRequest(`${root}/${id}`, { headers: { cookie: cookie.split(";")[0] } });
}
function submitRequest(id: string, cookie: string) {
  return new NextRequest(`${root}/${id}/submit`, {
    method: "POST", headers: { origin: base, "content-type": "application/json", cookie: cookie.split(";")[0] },
    body: JSON.stringify({ assessmentId: "quiz-q-1", answers: [{ itemId: "item-1", choice: 0 }] }),
  });
}
beforeEach(() => { vi.useFakeTimers({ toFake: ["Date"] }); vi.setSystemTime(started); });
afterEach(() => { vi.useRealTimers(); vi.unstubAllEnvs(); });

describe("HTTP creation replay cookie lifetime", () => {
  it.each(["production", "development"])("%s: repeated replay cannot prolong an owned result or resurrect an expired ID", async mode => {
    vi.stubEnv("NODE_ENV", mode);
    const key = randomBytes(32).toString("hex");
    const first = await createAttempt(createRequest(key));
    expect(first.status).toBe(201);
    const attempt = await first.json();
    const originalCookie = accessCookie(first, attempt.attemptId);
    expect(maxAge(originalCookie)).toBe(DEMO_TTL_MS / 1000);
    const expires = Date.parse(attempt.expiresAt);
    expect(expires).toBe(started + DEMO_TTL_MS);

    vi.setSystemTime(started + 1000);
    const submitted = await submitAttempt(submitRequest(attempt.attemptId, originalCookie), attempt.attemptId);
    expect(submitted.status).toBe(200);
    const result = await submitted.json();

    // Fractional seconds exercise the wire cookie's whole-second precision.
    vi.setSystemTime(started + 19 * 60 * 1000 + 250);
    const replay = await createAttempt(createRequest(key)); // No original cookies supplied.
    expect(replay.status).toBe(200);
    expect(replay.headers.get("X-Demo-Creation-Replayed")).toBe("1");
    expect(await replay.json()).toEqual(attempt); // No submitted answers/result in creation replay.
    const restoredCookie = accessCookie(replay, attempt.attemptId);
    expect(restoredCookie.split(";")[0]).toBe(originalCookie.split(";")[0]);
    const remaining = (expires - Date.now()) / 1000;
    expect(maxAge(restoredCookie)).toBeGreaterThanOrEqual(Math.floor(remaining));
    expect(maxAge(restoredCookie)).toBeLessThanOrEqual(Math.ceil(remaining));
    expect(maxAge(restoredCookie)).toBeLessThan(maxAge(originalCookie));
    expect(restoredCookie).toMatch(/;\s*HttpOnly(?:;|$)/i);
    expect(restoredCookie).toMatch(/;\s*SameSite=Strict(?:;|$)/i);
    expect(restoredCookie).toContain(`Path=/api/demo/assessments/attempts/${attempt.attemptId}`);
    expect(/;\s*Secure(?:;|$)/i.test(restoredCookie)).toBe(mode === "production");
    const owned = await getAttempt(ownedRequest(attempt.attemptId, restoredCookie), attempt.attemptId);
    expect(owned.status).toBe(200); expect(await owned.json()).toEqual(result);

    vi.setSystemTime(expires - 1000);
    const finalReplay = await createAttempt(createRequest(key));
    expect(finalReplay.status).toBe(200); expect(await finalReplay.json()).toEqual(attempt);
    const finalCookie = accessCookie(finalReplay, attempt.attemptId);
    expect(maxAge(finalCookie)).toBe(1);

    // Even forcibly replaying a stale cookie cannot outlive server authority.
    vi.setSystemTime(expires);
    for (const response of [
      await getAttempt(ownedRequest(attempt.attemptId, finalCookie), attempt.attemptId),
      await submitAttempt(submitRequest(attempt.attemptId, finalCookie), attempt.attemptId),
    ]) {
      expect(response.status).toBe(404); expect(await response.json()).toEqual({ error: "ATTEMPT_UNAVAILABLE" });
      expect(response.headers.has("set-cookie")).toBe(false);
    }
    // The documented retention boundary permits a new creation, never the old ID.
    const fresh = await createAttempt(createRequest(key));
    expect(fresh.status).toBe(201); expect(fresh.headers.has("X-Demo-Creation-Replayed")).toBe(false);
    const next = await fresh.json();
    expect(next.attemptId).not.toBe(attempt.attemptId);
    expect(Date.parse(next.createdAt)).toBe(expires); expect(Date.parse(next.expiresAt)).toBe(expires + DEMO_TTL_MS);
    const freshCookie = accessCookie(fresh, next.attemptId);
    expect(freshCookie.split(";")[0].split("=")[1]).not.toBe(finalCookie.split(";")[0].split("=")[1]);
    expect(maxAge(freshCookie)).toBe(DEMO_TTL_MS / 1000);
  });
});
