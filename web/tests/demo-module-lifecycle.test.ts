// @vitest-environment node
import { afterEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";
const id = "00000000-0000-4000-8000-000000000001";
const request = () => new NextRequest(`https://demo.example/api/demo/assessments/attempts/${id}`);
afterEach(() => { vi.restoreAllMocks(); vi.resetModules(); });
describe("demo error identity across route module reevaluation", () => {
  it("preserves the process-local store's controlled error after the HTTP module reloads", async () => {
    const original = await import("@/lib/server/demo-attempt-store");
    vi.resetModules();
    const reloaded = await import("@/lib/server/demo-attempt-store");
    const { getAttempt } = await import("@/lib/server/demo-assessment-http");
    expect(reloaded.demoAttemptStore).toBe(original.demoAttemptStore);
    const response = await getAttempt(request(), id);
    expect(response.status).toBe(404);
    expect(await response.json()).toEqual({ error: "ATTEMPT_UNAVAILABLE" });
    expect(response.headers.has("set-cookie")).toBe(false);
    expect(response.headers.get("cache-control")).toContain("no-store");
  });
  it("keeps an unknown error with matching public fields classified as unavailable", async () => {
    const { demoAttemptStore } = await import("@/lib/server/demo-attempt-store");
    const { getAttempt } = await import("@/lib/server/demo-assessment-http");
    vi.spyOn(demoAttemptStore, "get").mockImplementation(() => { throw Object.assign(new Error("unknown internal failure"), { status: 404, code: "ATTEMPT_UNAVAILABLE" }); });
    const response = await getAttempt(request(), id);
    expect(response.status).toBe(503);
    expect(await response.json()).toEqual({ error: "DEMO_UNAVAILABLE" });
  });
});
