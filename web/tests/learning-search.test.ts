import { describe, expect, it } from "vitest";
import { loadCanonicalProgrammeCatalog, loadCanonicalUiData } from "@/lib/canonical/adapter";
import { buildLearningSearch, type LearningSearchParams } from "@/lib/learning-search";

function search(params: LearningSearchParams = {}) {
  const result = buildLearningSearch(loadCanonicalUiData(), loadCanonicalProgrammeCatalog(), params);
  if (result.status !== "ready") throw new Error("Validated synthetic search unavailable");
  return result;
}

describe("validated course and concept search", () => {
  it("browses all seven programmes and nine concepts without indexing questions or learning records", () => {
    const result = search();
    expect(result.options).toHaveLength(7);
    expect(result.courses).toHaveLength(7);
    expect(result.concepts).toHaveLength(9);
    expect(result.courses[4].canonicalId).toBe("prog:sw_weakness_diagnostician");
    expect([...result.courses, ...result.concepts].every(item => !Object.hasOwn(item, "questions") && !Object.hasOwn(item, "correctChoice"))).toBe(true);
  });
  it("normalizes compatibility width, case and surrounding whitespace", () => {
    const wide = search({ q: "  ｉｓｍｓ－ｐ  " });
    const ascii = search({ q: "ISMS-P" });
    expect(wide.courses).toEqual(ascii.courses);
    expect(wide.concepts).toEqual(ascii.concepts);
    expect(wide.courses.map(item => item.id)).toEqual(["isms-p"]);
    expect(wide.concepts.length).toBeGreaterThan(0);
  });
  it("matches all whitespace-delimited terms across a title and its definition", () => {
    const result = search({ q: "최소   권한" });
    expect(result.concepts.some(item => item.id === "least-privilege")).toBe(true);
    expect(search({ q: "최소 존재하지않는단어" }).concepts).toEqual([]);
    expect(search({ q: "비밀번호" }).concepts.some(item => item.id === "identity-authentication")).toBe(true);
  });
  it("combines course selection with the query and preserves catalogue ordering", () => {
    const scoped = search({ course: "isms-p" });
    expect(scoped.courses.map(item => item.id)).toEqual(["isms-p"]);
    expect(scoped.concepts.every(item => item.courseId === "isms-p")).toBe(true);
    expect(scoped.concepts.map(item => item.id)).toEqual(search().concepts.filter(item => item.courseId === "isms-p").map(item => item.id));
    expect(search({ course: "cppg", q: "최소 권한" }).concepts).toEqual([]);
    expect(search({ course: "security-engineer", q: "비밀번호" }).concepts.map(item => item.id)).toEqual(["identity-authentication"]);
    expect(search({ course: "cppg", q: "비밀번호" }).concepts).toEqual([]);
  });
  it.each([{ q: ["최소", "권한"] }, { course: ["isms-p", "cppg"] }, { course: "unknown" }, { q: "a".repeat(101) }])(
    "refuses ambiguous/invalid selectors without falling back to all results: %j", params => {
      const result = search(params);
      expect(result.error).toBeTruthy();
      expect(result.courses).toEqual([]);
      expect(result.concepts).toEqual([]);
    },
  );
  it("treats regex and markup as literal text and searches canonical IDs", () => {
    expect(search({ q: "[.*]" }).concepts).toEqual([]);
    expect(search({ q: '<img src=x onerror="alert(1)">' }).courses).toEqual([]);
    expect(search({ q: "concept:demo.least_privilege" }).concepts.map(item => item.id)).toEqual(["least-privilege"]);
  });
  it("omits unmapped concepts and programmes missing the matching validated credential identity", () => {
    const data = loadCanonicalUiData(), catalog = loadCanonicalProgrammeCatalog();
    if (data.status !== "ready" || catalog.status !== "ready") throw new Error("Fixture unavailable");
    const altered = { ...data, credentials: data.credentials.filter(item => item.routeId !== "cppg"),
      concepts: [...data.concepts, { ...data.concepts[0], routeId: "unmapped", courseId: "missing" }] };
    const result = buildLearningSearch(altered, catalog, {});
    if (result.status !== "ready") throw new Error("Search unavailable");
    expect(result.options).toHaveLength(6);
    expect(result.concepts.some(item => item.id === "unmapped" || item.courseId === "cppg")).toBe(false);
  });
  it("propagates unavailable/operational validation instead of searching raw fixtures", () => {
    const unavailable = loadCanonicalUiData("OPERATIONS");
    expect(buildLearningSearch(unavailable, loadCanonicalProgrammeCatalog(), {})).toBe(unavailable);
    const catalog = loadCanonicalProgrammeCatalog("OPERATIONS");
    expect(buildLearningSearch(loadCanonicalUiData(), catalog, {})).toBe(catalog);
  });
});
