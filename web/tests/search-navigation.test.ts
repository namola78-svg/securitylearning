import { describe, expect, it } from "vitest";
import { makeSearchHref, readSearchReturn, withSearchReturn } from "@/lib/search-navigation";

const courses = ["security-engineer", "isms-p", "sw-weakness"];
describe("search return navigation", () => {
  it("round-trips the query and combined course filter, including empty browsing", () => {
    const href = makeSearchHref(" 비밀번호 ", "security-engineer");
    expect(readSearchReturn(href, courses)).toBe(href);
    expect(new URL(href, "https://example.test").searchParams.get("q")).toBe("비밀번호");
    expect(readSearchReturn("/search", courses)).toBe("/search");
    expect(readSearchReturn("/search?q=&course=", courses)).toBe("/search");
    expect(readSearchReturn(makeSearchHref("", "isms-p"), courses)).toBe("/search?course=isms-p");
  });
  it("keeps literal markup, reserved characters and Unicode inside an encoded filter", () => {
    const query = '<img src=x> & # / ? ｉｓｍｓ－ｐ';
    const href = readSearchReturn(makeSearchHref(query, ""), courses)!;
    expect(new URL(href, "https://example.test").pathname).toBe("/search");
    expect(new URL(href, "https://example.test").searchParams.get("q")).toBe(query);
  });
  it("refuses foreign, ambiguous or non-search destinations instead of using a fallback", () => {
    for (const value of [undefined, ["/search"], "https://attacker.test/search", "//attacker.test/search", "javascript:alert(1)", "/api/private", "/locale", "/search/../search", "/search#fragment", "/search\\anything", "/search?q=x\ny", "/search?next=https://attacker.test", "/search?search=%2Fsearch"]) {
      expect(readSearchReturn(value, courses)).toBeUndefined();
    }
  });
  it("rejects repeated filters, unavailable courses and overlong raw or normalized queries", () => {
    for (const value of ["/search?q=x&q=y", "/search?course=isms-p&course=sw-weakness", "/search?course=unknown", makeSearchHref("a".repeat(101), ""), makeSearchHref("㍿".repeat(26), ""), "/search?" + "x".repeat(2048)]) {
      expect(readSearchReturn(value, courses)).toBeUndefined();
    }
    expect(readSearchReturn(makeSearchHref("", "isms-p"), [])).toBeUndefined();
  });
  it("preserves the question selector through a single context value without changing direct links", () => {
    const search = makeSearchHref("비밀번호", "security-engineer");
    const quiz = new URL(withSearchReturn("/quiz?question=q-2", search), "https://example.test");
    expect(quiz.searchParams.get("question")).toBe("q-2");
    expect(readSearchReturn(quiz.searchParams.get("search"), courses)).toBe(search);
    expect(withSearchReturn("/concepts/identity-authentication")).toBe("/concepts/identity-authentication");
    expect(new URL(withSearchReturn("/concepts/identity-authentication", search), "https://example.test").searchParams.getAll("search")).toEqual([search]);
  });
});
