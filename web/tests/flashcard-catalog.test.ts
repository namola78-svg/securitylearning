import { describe, expect, it } from "vitest";
import { canonicalCourseRouteIds } from "@/lib/canonical/course-route-aliases";
import { listConcepts, listCourses, listFlashcards } from "@/lib/data";
import { getFlashcardCatalog, resolveFlashcardBrowse, validateFlashcardCatalog } from "@/lib/flashcard-catalog";

describe("flashcard catalogue", () => {
  it("validates the existing five card ids and their seven-programme route references", () => {
    const catalog = getFlashcardCatalog();
    expect(catalog.status).toBe("ready");
    if (catalog.status !== "ready") return;
    expect(catalog.items.map(({ card }) => card.id)).toEqual(["fc-1", "fc-2", "fc-3", "fc-4", "fc-5"]);
    expect(catalog.courses.map(({ id }) => id)).toEqual(canonicalCourseRouteIds());
    expect(catalog.items.map(({ course }) => course.id)).toEqual([
      "isms-p", "security-engineer", "sw-weakness", "security-industrial", "information-industrial",
    ]);
  });

  it("fails closed for duplicate card ids, dangling concept references, and catalogue mismatch", () => {
    const courses = listCourses();
    const concepts = listConcepts();
    const cards = listFlashcards();
    expect(validateFlashcardCatalog(courses, concepts, [...cards, cards[0]]).status).toBe("unavailable");
    expect(validateFlashcardCatalog(courses, concepts, cards.map((card, index) => index === 0 ? { ...card, conceptId: "missing-concept" } : card)).status).toBe("unavailable");
    expect(validateFlashcardCatalog(courses.slice(1), concepts, cards).status).toBe("unavailable");
  });

  it("filters by programme, existing concept unit, front text, and their combination", () => {
    const programme = resolveFlashcardBrowse({ course: "isms-p" });
    expect(programme.status === "ready" ? programme.items.map(({ card }) => card.id) : []).toEqual(["fc-1"]);

    const area = resolveFlashcardBrowse({ unit: "접근 통제" });
    expect(area.status === "ready" ? area.items.map(({ card }) => card.id) : []).toEqual(["fc-1"]);

    const frontSearch = resolveFlashcardBrowse({ q: "식별과 인증" });
    expect(frontSearch.status === "ready" ? frontSearch.items.map(({ card }) => card.id) : []).toEqual(["fc-2"]);

    const backOnlySearch = resolveFlashcardBrowse({ q: "신원이 맞는지 검증" });
    expect(backOnlySearch.status === "ready" ? backOnlySearch.items : []).toHaveLength(0);

    const combined = resolveFlashcardBrowse({ course: "security-engineer", unit: "보안 기초", q: "식별" });
    expect(combined.status === "ready" ? combined.items.map(({ card }) => card.id) : []).toEqual(["fc-2"]);
    const empty = resolveFlashcardBrowse({ course: "cppg" });
    expect(empty.status === "ready" ? empty.items : []).toHaveLength(0);
  });

  it("restores only a known, unique card id that remains inside the active filters", () => {
    const valid = resolveFlashcardBrowse({ card: "fc-3", course: "sw-weakness" });
    expect(valid.status === "ready" ? valid.selectedCardId : null).toBe("fc-3");

    const unknown = resolveFlashcardBrowse({ card: "fc-999" });
    expect(unknown.status === "ready" ? unknown.selectedCardId : null).toBeNull();
    expect(unknown.status === "ready" ? unknown.selectionIssue : null).toBe("unknown-or-duplicate");

    const duplicate = resolveFlashcardBrowse({ card: ["fc-1", "fc-2"] });
    expect(duplicate.status === "ready" ? duplicate.selectedCardId : null).toBeNull();
    expect(duplicate.status === "ready" ? duplicate.selectionIssue : null).toBe("unknown-or-duplicate");

    const excluded = resolveFlashcardBrowse({ card: "fc-3", course: "isms-p" });
    expect(excluded.status === "ready" ? excluded.selectedCardId : null).toBeNull();
    expect(excluded.status === "ready" ? excluded.selectionIssue : null).toBe("outside-filter");

    const invalidFilter = resolveFlashcardBrowse({ course: "untrusted-route" });
    expect(invalidFilter.status === "ready" ? invalidFilter.filterIssue : false).toBe(true);
    expect(invalidFilter.status === "ready" ? invalidFilter.items : []).toHaveLength(0);
  });
});
