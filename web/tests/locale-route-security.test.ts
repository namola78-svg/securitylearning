import { describe, expect, it } from "vitest";
import { NextRequest } from "next/server";
import { POST } from "@/app/locale/route";
import { isSameOriginReferer, safeRelativeReturnPath, safeSameOriginRefererPath } from "@/lib/safe-return-path";

function localePost(fields: Record<string, string>, headers: Record<string, string> = {}) {
  const form = new FormData();
  for (const [key, value] of Object.entries(fields)) form.set(key, value);
  return new NextRequest("http://localhost:54091/locale", { method: "POST", headers, body: form });
}

describe("locale preference route security", () => {
  it("accepts only same-origin Origin or Referer evidence", async () => {
    const foreignOrigin = await POST(localePost({ locale: "en" }, { origin: "https://attacker.example" }));
    expect(foreignOrigin.status).toBe(403);

    const foreignReferer = await POST(localePost({ locale: "en" }, { referer: "https://attacker.example/" }));
    expect(foreignReferer.status).toBe(403);

    const sameOriginReferer = await POST(localePost({ locale: "en" }, { referer: "http://localhost:54091/courses/isms-p" }));
    expect(sameOriginReferer.status).toBe(303);
  });

  it("allows only narrow same-origin return paths and falls back safely", async () => {
    expect(safeRelativeReturnPath("/courses/isms-p")).toBe("/courses/isms-p");
    for (const path of ["https://attacker.example/", "//attacker.example/", "/\\attacker", "/%2f%2fattacker", "/courses/../admin", "/api/private", "/courses/isms-p?next=/"]) {
      expect(safeRelativeReturnPath(path)).toBeUndefined();
    }
    expect(isSameOriginReferer("http://localhost:54091/courses/isms-p", "http://localhost:54091")).toBe(true);
    expect(safeSameOriginRefererPath("https://attacker.example/courses/isms-p", "http://localhost:54091")).toBeUndefined();

    const response = await POST(localePost({ locale: "en", returnTo: "https://attacker.example/" }, { origin: "http://localhost:54091" }));
    expect(response.status).toBe(303);
    expect(response.headers.get("location")).toBe("/");
    expect(response.headers.get("cache-control")).toBe("no-store");
    expect(response.cookies.get("securitylearning-locale")?.value).toBe("en");
  });

  it("rejects unsupported locale preferences", async () => {
    const response = await POST(localePost({ locale: "fr" }, { origin: "http://localhost:54091" }));
    expect(response.status).toBe(400);
  });
});
