import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import { searchLearning } from "../src/search.ts";
import { canonicalCourseAliases, resolveFlashcardBrowse, validateFlashcardCatalog } from "../src/catalog.ts";
import { selectConceptLabel } from "../src/locale.ts";
const fixture = JSON.parse(await readFile(new URL("../../../mobile/src/fixtures/learning-demo.json", import.meta.url), "utf8"));
const programmes = fixture.courses.map(course => {
  const alias = canonicalCourseAliases.find(([id]) => id === course.id);
  return { routeId: course.id, canonicalId: alias[1], kind: alias[2], name: course.name, description: course.description };
});
const data = { status: "ready", credentials: programmes, concepts: fixture.concepts.map(c => ({
  routeId: c.id, canonicalId: "concept:demo." + c.id.replaceAll("-", "_"), title: c.title,
  definition: c.definition, courseId: c.courseId, label: { kind: "translated", text: c.title, language: "ko" },
})) };
const search = params => searchLearning(data, { status: "ready", programmes }, params);
const catalog = validateFlashcardCatalog(fixture.courses, fixture.concepts, fixture.flashcards);
test("portable search preserves seven programme identities including the distinct education programme", () => {
  const result = search({});
  assert.equal(result.courses.length, 7); assert.equal(result.concepts.length, 9);
  assert.equal(programmes.filter(p => p.kind === "program").length, 1);
  assert.equal(programmes.find(p => p.kind === "program").canonicalId, "prog:sw_weakness_diagnostician");
  assert.ok(result.courses.every(c => !("href" in c)));
});
test("portable search normalizes compatibility width and combines terms", () => {
  assert.deepEqual(search({ q: " ｉｓｍｓ－ｐ " }).courses, search({ q: "ISMS-P" }).courses);
  assert.ok(search({ q: "최소  권한" }).concepts.some(c => c.id === "least-privilege"));
  assert.equal(search({ q: "최소 권한", course: "cppg" }).concepts.length, 0);
});
for (const params of [{ q: ["권한", "보안"] }, { course: ["cppg", "isms-p"] }, { course: "unknown" }, { q: "a".repeat(101) }]) {
  test("invalid search selector does not broaden results: " + JSON.stringify(params), () => {
    const result = search(params); assert.ok(result.error); assert.deepEqual(result.courses, []); assert.deepEqual(result.concepts, []);
  });
}
test("card selections reject missing, duplicate and outside-filter IDs", () => {
  assert.equal(catalog.status, "ready");
  assert.equal(resolveFlashcardBrowse({ card: ["fc-1", "fc-2"] }, catalog).selectionIssue, "unknown-or-duplicate");
  assert.equal(resolveFlashcardBrowse({ card: "missing" }, catalog).selectionIssue, "unknown-or-duplicate");
  assert.equal(resolveFlashcardBrowse({ card: "fc-1", course: "cppg" }, catalog).selectionIssue, "outside-filter");
  assert.deepEqual(resolveFlashcardBrowse({ course: "unknown" }, catalog).items, []);
});
test("invalid card identity graph fails closed", () => {
  assert.equal(validateFlashcardCatalog(fixture.courses, fixture.concepts, [...fixture.flashcards, fixture.flashcards[0]]).status, "unavailable");
  assert.equal(validateFlashcardCatalog(fixture.courses.slice(1), fixture.concepts, fixture.flashcards).status, "unavailable");
});
test("portable modules load with no DOM or server environment", () => {
  assert.equal(typeof globalThis.window, "undefined");
  assert.equal(typeof globalThis.document, "undefined");
  assert.equal(typeof selectConceptLabel, "function");
});
