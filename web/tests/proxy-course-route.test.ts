import { beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";

const { listCoursesMock } = vi.hoisted(() => ({ listCoursesMock: vi.fn() }));
vi.mock("@/lib/data", () => ({ listCourses: listCoursesMock }));

import { config, proxy } from "@/proxy";

const validCourses = [
  { id: "isms-p" },
  { id: "cppg" },
  { id: "security-engineer" },
  { id: "security-industrial" },
  { id: "sw-weakness" },
  { id: "information-engineer" },
  { id: "information-industrial" },
];

function request(path: string, acceptLanguage = "en,ko;q=0.9"): NextRequest {
  return new NextRequest(`http://localhost${path}`, {
    headers: { "accept-language": acceptLanguage },
  });
}

describe("course route Proxy coverage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    listCoursesMock.mockReturnValue(validCourses);
  });

  it("matches dotted course IDs before the generic asset exclusion", () => {
    expect(config.matcher).toContain("/courses/:courseId");
    expect(config.matcher).toContain("/((?!api(?:/|$)|_next(?:/|$)|locale(?:/|$)|favicon\\.ico$|robots\\.txt$|sitemap\\.xml$|.*\\.[^/]+$).*)");
  });

  it("applies locale negotiation errors to /flashcards too", () => {
    expect(proxy(request("/flashcards", "en-US;q=1,en;q=0")).status).toBe(400);
    expect(proxy(request("/flashcards", "*;q=0")).status).toBe(406);
  });

  it.each([
    ["plain unknown", "/courses/unknown.course"],
    ["encoded dot", "/courses/unknown%2Ecourse"],
    ["encoded slash", "/courses/unknown%2Fcourse"],
    ["malformed escape", "/courses/unknown%"],
  ])("returns a localized 404 for %s", (_label, path) => {
    const response = proxy(request(path));

    expect(response.status).toBe(404);
    expect(response.headers.get("content-type")).toContain("text/html");
    expect(response.headers.get("cache-control")).toBe("private, no-store");
    expect(response.headers.get("x-robots-tag")).toContain("noindex");
    expect(response.headers.get("content-security-policy")).toContain("default-src 'none'");
    expect(response.headers.get("x-content-type-options")).toBe("nosniff");
    expect(response.headers.get("referrer-policy")).toBe("same-origin");
  });

  it("preserves 406 locale precedence for unknown course paths", () => {
    const response = proxy(request("/courses/unknown.course", "*;q=0"));
    expect(response.status).toBe(406);
    expect(response.headers.get("cache-control")).toContain("no-store");
  });

  it("preserves 400 overlap precedence for unknown course paths", () => {
    const response = proxy(request("/courses/unknown.course", "en-US;q=1,en;q=0"));
    expect(response.status).toBe(400);
    expect(response.headers.get("cache-control")).toContain("no-store");
  });

  it("returns a no-store 503 when the live course registry diverges", () => {
    listCoursesMock.mockReturnValue([...validCourses, { id: "unmapped-course" }]);

    const response = proxy(request("/courses/isms-p"));

    expect(response.status).toBe(503);
    expect(response.headers.get("content-type")).toContain("text/plain");
    expect(response.headers.get("cache-control")).toBe("no-store");
    expect(response.headers.get("x-robots-tag")).toContain("noindex");
  });
});
