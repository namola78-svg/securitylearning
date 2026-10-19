// @vitest-environment node
import { describe, expect, it } from "vitest";
import { NextRequest } from "next/server";
import { POST as create } from "@/app/api/demo/assessments/attempts/route";
import { GET as read } from "@/app/api/demo/assessments/attempts/[attemptId]/route";
import { POST as submit } from "@/app/api/demo/assessments/attempts/[attemptId]/submit/route";
import { createDemoAttemptStore } from "@/lib/server/demo-attempt-store";

const base = "https://demo.example";
const api = "/api/demo/assessments/attempts";
const globalCookie = "securitylearning-demo-session";
const scopedName = (id: string) => `securitylearning-demo-attempt-${id}`;
function request(cookie = "") {
  return new NextRequest(`${base}${api}`, { method: "POST", headers: { origin: base, "content-type": "application/json", cookie }, body: '{"assessmentId":"quiz-q-1"}' });
}
function cookieJar(...responses: Response[]) {
  const values = new Map<string, string>();
  for (const response of responses) for (const header of response.headers.getSetCookie()) {
    const pair = header.split(";")[0]; const equals = pair.indexOf("="); values.set(pair.slice(0, equals), pair.slice(equals + 1));
  }
  return values;
}
function cookieHeader(values: Map<string, string>) { return [...values].map(([key, value]) => `${key}=${value}`).join("; "); }
function get(id: string, cookies: Map<string, string>) {
  return read(new NextRequest(`${base}${api}/${id}`, { headers: { cookie: cookieHeader(cookies) } }), { params: Promise.resolve({ attemptId: id }) });
}
function post(id: string, cookies: Map<string, string>) {
  return submit(new NextRequest(`${base}${api}/${id}/submit`, {
    method: "POST", headers: { origin: base, "content-type": "application/json", cookie: cookieHeader(cookies) },
    body: '{"assessmentId":"quiz-q-1","answers":[{"itemId":"item-1","choice":1}]}',
  }), { params: Promise.resolve({ attemptId: id }) });
}
describe("attempt ownership across tabs", () => {
  it("keeps both attempts readable and submittable after two cookieless creations race and the last global cookie wins", async () => {
    const [first, second] = await Promise.all([create(request()), create(request())]);
    expect(first.status).toBe(201); expect(second.status).toBe(201);
    const a = await first.json(); const b = await second.json();
    const jar = cookieJar(first, second);
    expect(jar.get(scopedName(a.attemptId))).not.toBe(jar.get(globalCookie));
    expect(jar.get(scopedName(a.attemptId))).not.toBe(jar.get(scopedName(b.attemptId)));
    expect(JSON.stringify(a)).not.toContain(jar.get(scopedName(a.attemptId))!);
    expect((await get(a.attemptId, jar)).status).toBe(200);
    expect((await get(b.attemptId, jar)).status).toBe(200);
    expect((await post(a.attemptId, jar)).status).toBe(200);
    expect((await post(b.attemptId, jar)).status).toBe(200);
  });
  it("does not accept the global grouping cookie alone as read or submit authority", async () => {
    const response = await create(request()); const attempt = await response.json();
    const jar = cookieJar(response); const onlyGlobal = new Map([[globalCookie, jar.get(globalCookie)!]]);
    expect((await get(attempt.attemptId, onlyGlobal)).status).toBe(404);
    expect((await post(attempt.attemptId, onlyGlobal)).status).toBe(404);
  });
  it("does not fall back to another attempt's cookie when the required cookie is missing or malformed", async () => {
    const first = await create(request()); const a = await first.json();
    const second = await create(request(cookieHeader(cookieJar(first)))); const b = await second.json();
    const jar = cookieJar(first, second);
    // Even attempts in the same capacity group require distinct server-owned keys.
    jar.set(scopedName(a.attemptId), jar.get(scopedName(b.attemptId))!);
    expect((await get(a.attemptId, jar)).status).toBe(404);
    expect((await post(a.attemptId, jar)).status).toBe(404);
    jar.delete(scopedName(a.attemptId));
    expect(jar.has(scopedName(b.attemptId))).toBe(true);
    expect((await get(a.attemptId, jar)).status).toBe(404);
    expect((await post(a.attemptId, jar)).status).toBe(404);
    jar.set(scopedName(a.attemptId), "invalid-owner-key");
    expect((await get(a.attemptId, jar)).status).toBe(404);
  });
  it("keeps the attempt cookie HttpOnly/Strict, API-path scoped and limited to the server attempt TTL", async () => {
    const response = await create(request()); const attempt = await response.json();
    const header = response.headers.getSetCookie().find(value => value.startsWith(`${scopedName(attempt.attemptId)}=`));
    expect(header).toBeDefined(); expect(header).toMatch(/HttpOnly/i); expect(header).toMatch(/SameSite=strict/i);
    expect(header).toContain(`Path=${api}/${attempt.attemptId}`); expect(header).toContain("Max-Age=1800");
    expect(response.headers.get("cache-control")).toContain("no-store");
  });
  it("separates attempt access keys from the shared capacity group without bypassing its bound", () => {
    const store = createDemoAttemptStore({ perOwner: 1 });
    const attempt = store.create("quiz-q-1", "group", "attempt-key");
    expect(store.get(attempt.attemptId, "attempt-key").status).toBe("in-progress");
    expect(() => store.get(attempt.attemptId, "group")).toThrow("ATTEMPT_UNAVAILABLE");
    expect(() => store.submit(attempt.attemptId, "group", {})).toThrow("ATTEMPT_UNAVAILABLE");
    expect(() => store.create("quiz-q-1", "group", "another-key")).toThrow("DEMO_CAPACITY_REACHED");
  });
});
