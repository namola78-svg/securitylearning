// @vitest-environment node
import { describe, expect, it } from "vitest";
import { NextRequest } from "next/server";
import { POST as create } from "@/app/api/demo/assessments/attempts/route";
import { GET as read } from "@/app/api/demo/assessments/attempts/[attemptId]/route";
import { POST as submit } from "@/app/api/demo/assessments/attempts/[attemptId]/submit/route";
import { DEMO_SESSION_COOKIE } from "@/lib/server/demo-assessment-http";
const base = "https://demo.example";
function request(body: string, extra: Record<string, string> = {}) {
  return new NextRequest(`${base}/api/demo/assessments/attempts`, { method: "POST", headers: { origin: base, "content-type": "application/json", ...extra }, body });
}
describe("demo attempt HTTP boundary", () => {
  it.each([
    ["opaque origin", { origin: "null", referer: `${base}/exams` }, 403],
    ["foreign origin with same-origin Referer", { origin: "https://attacker.example", referer: `${base}/exams` }, 403],
    ["credentials in origin", { origin: "https://user@demo.example" }, 403],
    ["origin path", { origin: `${base}/exams` }, 403],
    ["form content type", { "content-type": "application/x-www-form-urlencoded" }, 415],
    ["oversized declared body", { "content-length": "4097" }, 413],
  ])("rejects %s before creating a capability", async (_name, headers, status) => {
    const response = await create(request('{"assessmentId":"demo-foundations"}', headers as Record<string, string>));
    expect(response.status).toBe(status); expect(response.headers.has("set-cookie")).toBe(false);
    expect(response.headers.get("cache-control")).toContain("no-store");
  });
  it("rejects absent source headers, malformed/oversized JSON and extra creation fields", async () => {
    const missing = request("{}"); missing.headers.delete("origin");
    expect((await create(missing)).status).toBe(403);
    for (const [body, status] of [["{", 400], ["null", 400], ['{"assessmentId":"demo-foundations","answer":1}', 400], ['{"assessmentId":"official-exam"}', 404], [" ".repeat(4097), 413]] as const) {
      const response = await create(request(body)); expect(response.status).toBe(status); expect(response.headers.has("set-cookie")).toBe(false);
    }
  });
  it("permits a trusted Referer only when Origin is absent, and does not expose results before submission", async () => {
    const req = request('{"assessmentId":"quiz-q-1"}', { referer: `${base}/quiz` }); req.headers.delete("origin");
    const created = await create(req); expect(created.status).toBe(201);
    const cookie = created.headers.getSetCookie().map(header => header.split(";")[0]).join("; ");
    const setCookie = created.headers.getSetCookie().join("; ");
    expect(cookie).toContain(`${DEMO_SESSION_COOKIE}=`); expect(setCookie).toMatch(/HttpOnly/i); expect(setCookie).toMatch(/SameSite=strict/i); expect(setCookie).toContain("Path=/");
    const attempt = await created.json(); const context = { params: Promise.resolve({ attemptId: attempt.attemptId }) };
    const owned = new NextRequest(`${base}/api/demo/assessments/attempts/${attempt.attemptId}`, { headers: { cookie } });
    const before = await read(owned, context); expect(before.status).toBe(200);
    expect(await before.json()).toEqual(attempt); expect(JSON.stringify(attempt)).not.toMatch(/correctChoice|explanation/);
    expect((await read(new NextRequest(owned.url), context)).status).toBe(404);
    const wrongCookie = new NextRequest(owned.url, { headers: { cookie: `securitylearning-demo-attempt-${attempt.attemptId}=b93b2235-14b1-411e-bd72-ef4ec7106d09` } });
    expect((await read(wrongCookie, context)).status).toBe(404);
    const submission = request(JSON.stringify({ assessmentId: attempt.assessmentId, answers: [{ itemId: "item-1", choice: 0 }] }), { cookie });
    const after = await submit(submission, context); expect(after.status).toBe(200);
    const result = await after.json(); expect(result.correct).toBe(0); expect(result.items[0].correctChoice).toBe(1);
    expect(after.headers.get("cache-control")).toContain("no-store");
    expect(await (await read(owned, context)).json()).toEqual(result);
    const changed = request(JSON.stringify({ assessmentId: attempt.assessmentId, answers: [{ itemId: "item-1", choice: 1 }] }), { cookie });
    expect((await submit(changed, context)).status).toBe(409);
  });
});
