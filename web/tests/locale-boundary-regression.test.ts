// @vitest-environment node
import { beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";
// Next 16.4.0 still exports this helper under its Middleware name.
import { unstable_doesMiddlewareMatch } from "next/experimental/testing/server";
import { POST } from "@/app/locale/route";
import { safeRelativeReturnPath } from "@/lib/safe-return-path";

const { listCoursesMock, getConceptMock } = vi.hoisted(() => ({ listCoursesMock: vi.fn(), getConceptMock: vi.fn() }));
vi.mock("@/lib/data", () => ({ listCourses: listCoursesMock, getConcept: getConceptMock }));
import { canonicalCourseAliases } from "@/lib/canonical/course-route-aliases";
import { config, proxy } from "@/proxy";

const origin = "http://localhost:54091";
const localeFailures = [
  ["*;q=0", 406],
  ["en-US;q=1,en;q=0", 400],
] as const;

function localePost(headers: Record<string, string>, returnTo = "/courses/isms-p") {
  return new NextRequest(`${origin}/locale`, {
    method: "POST", headers,
    body: new URLSearchParams({ locale: "en", returnTo }),
  });
}

describe("uncovered locale boundaries", () => {
  beforeEach(() => {
    listCoursesMock.mockReturnValue(canonicalCourseAliases.map(([id]) => ({ id })));
    getConceptMock.mockReturnValue(undefined);
  });

  it.each(["ko", "en"])("returns a pre-stream 404 for unknown concepts in %s", async (locale) => {
    const response = proxy(new NextRequest(`${origin}/concepts/unknown-concept`, {
      headers: { "accept-language": locale },
    }));
    expect(response.status).toBe(404);
    expect(await response.text()).toContain(locale === "en" ? "Learning material not found" : "학습 자료를 찾을 수 없어요");
  });

  it.each(["/concepts/unknown.concept", "/concepts/unknown%2Fconcept", "/concepts/unknown%"])(
    "rejects an invalid concept route before rendering: %s", (path) => {
      expect(proxy(new NextRequest(`${origin}${path}`)).status).toBe(404);
    },
  );

  it("leaves a known encoded concept to the existing page access boundary", () => {
    getConceptMock.mockReturnValue({ id: "least-privilege" });
    const response = proxy(new NextRequest(`${origin}/concepts/%6ceast-privilege`));
    expect(getConceptMock).toHaveBeenCalledWith("least-privilege");
    expect(response.headers.get("x-middleware-next")).toBe("1");
  });

  it.each(localeFailures)("preserves %s before the concept lookup", (language, status) => {
    const response = proxy(new NextRequest(`${origin}/concepts/unknown.concept`, {
      headers: { "accept-language": language },
    }));
    expect(response.status).toBe(status);
    expect(getConceptMock).not.toHaveBeenCalled();
  });

  it("marks unsupported locale errors no-store without setting preference or redirect", async () => {
    const response = await POST(new NextRequest(`${origin}/locale`, {
      method: "POST", headers: { origin }, body: new URLSearchParams({ locale: "fr" }),
    }));
    expect(response.status).toBe(400);
    expect(response.headers.get("cache-control")).toBe("no-store");
    expect(response.headers.has("set-cookie")).toBe(false);
    expect(response.headers.has("location")).toBe(false);
  });

  it.each([
    ["opaque Origin without Referer", { origin: "null" }, 403],
    ["opaque Origin with foreign Referer", { origin: "null", referer: "https://attacker.example/" }, 403],
    ["opaque Origin with same-origin Referer", { origin: "null", referer: `${origin}/courses/isms-p` }, 303],
    ["no origin evidence", {}, 403],
    ["hostile Origin despite trusted Referer", { origin: "https://attacker.example", referer: `${origin}/` }, 403],
  ] as const)("checks %s", async (_label, headers, expected) => {
    const response = await POST(localePost(headers));
    expect(response.status).toBe(expected);
    expect(response.headers.get("cache-control")).toBe("no-store");
    if (expected === 403) {
      expect(response.headers.has("set-cookie")).toBe(false);
      expect(response.headers.has("location")).toBe(false);
    }
  });

  it.each([
    ["unsupported content type", "text/plain", "locale=en"],
    ["missing multipart boundary", "multipart/form-data", "locale=en"],
    ["truncated multipart", "multipart/form-data; boundary=example", "--example\r\n"],
  ])("returns a controlled 400 for %s", async (_label, contentType, body) => {
    const response = await POST(new NextRequest(`${origin}/locale`, {
      method: "POST", headers: { origin, "content-type": contentType }, body,
    }));
    expect(response.status).toBe(400);
    expect(response.headers.get("cache-control")).toBe("no-store");
    expect(response.headers.has("set-cookie")).toBe(false);
    expect(response.headers.has("location")).toBe(false);
    expect(await response.text()).not.toContain(body);
  });

  it("checks origin before reading malformed form data", async () => {
    const response = await POST(new NextRequest(`${origin}/locale`, {
      method: "POST", headers: { origin: "https://attacker.example", "content-type": "text/plain" },
      body: "locale=en",
    }));
    expect(response.status).toBe(403);
  });

  it.each(["/concepts/unknown.concept", "/missing.page", "/courses/isms-p/missing.page"])(
    "applies locale policy to dotted page path %s", (url) => {
      expect(unstable_doesMiddlewareMatch({ config, nextConfig: {}, url })).toBe(true);
    },
  );

  it.each(["/_next/static/chunk.js", "/api/private.json", "/locale", "/icon.svg", "/favicon.ico", "/robots.txt", "/sitemap.xml"])(
    "keeps the recovery endpoint and known non-page path outside Proxy: %s", (url) => {
      expect(unstable_doesMiddlewareMatch({ config, nextConfig: {}, url })).toBe(false);
    },
  );

  it.each(localeFailures)("preserves locale failure %s before a mismatched registry", (acceptLanguage, status) => {
    listCoursesMock.mockReturnValue([{ id: "unmapped-course" }]);
    const response = proxy(new NextRequest(`${origin}/courses/unknown.course`, {
      headers: { "accept-language": acceptLanguage },
    }));
    expect(response.status).toBe(status);
    expect(listCoursesMock).not.toHaveBeenCalled();
  });

  it("returns 503 before unknown-course 404 when the registry is inconsistent", () => {
    listCoursesMock.mockReturnValue([{ id: "unmapped-course" }]);
    expect(proxy(new NextRequest(`${origin}/courses/unknown.course`, {
      headers: { "accept-language": "en" },
    })).status).toBe(503);
  });

  it.each(localeFailures)("recovers from %s through the native form and cookie without looping", async (acceptLanguage, status) => {
    const response = proxy(new NextRequest(`${origin}/courses/isms-p`, {
      headers: { "accept-language": acceptLanguage },
    }));
    expect(response.status).toBe(status);
    const html = await response.text();
    expect(html).toContain('method="POST" action="/locale"');
    expect(html).toContain('name="locale" value="ko"');
    expect(html).toContain('name="locale" value="en"');
    expect(html).toContain('name="returnTo" value="/courses/isms-p"');
    expect(html).not.toContain("<script");
    expect(html).not.toContain(acceptLanguage);
    expect(response.headers.get("cache-control")).toContain("no-store");
    expect(response.headers.get("x-robots-tag")).toBe("noindex, nofollow");

    const posted = await POST(localePost({ origin, "accept-language": acceptLanguage }));
    expect(posted.status).toBe(303);
    expect(posted.headers.get("location")).toBe("/courses/isms-p");
    const preference = posted.cookies.get("securitylearning-locale")!;
    const recovered = proxy(new NextRequest(`${origin}${posted.headers.get("location")}`, {
      headers: { "accept-language": acceptLanguage, cookie: `${preference.name}=${preference.value}` },
    }));
    expect(recovered.headers.get("x-middleware-next")).toBe("1");
  });

  it.each(["/locale", "/LOCALE/extra", "/_next/static", "/healthz", "/%256cocale", "/courses/isms-p#fragment", "/courses/isms-p\n"])(
    "rejects recovery-loop, internal or non-narrow return path %j", async (path) => {
      expect(safeRelativeReturnPath(path)).toBeUndefined();
      const response = await POST(localePost({ origin }, path));
      expect(response.status).toBe(303);
      expect(response.headers.get("location")).toBe("/");
    },
  );
});
