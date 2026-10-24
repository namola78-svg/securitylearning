import { afterEach, describe, expect, it } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import { ReviewPanel } from "@/components/review-panel";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";
import { listConcepts } from "@/lib/data";

afterEach(() => { cleanup(); localStorage.clear(); });
function show(wrong: string[], reviewed: string[] = [], excluded: string[] = []) {
  localStorage.setItem("security-learning-state", JSON.stringify({ completed: [], wrong, reviewed }));
  const data = loadCanonicalUiData();
  if (data.status !== "ready") throw new Error("Synthetic canonical fixture unavailable");
  const ids = Object.fromEntries(data.concepts.filter(concept => !excluded.includes(concept.routeId)).map(concept => [concept.routeId, concept.canonicalId]));
  return render(<ReviewPanel canonicalConceptIdsByRoute={ids}/>);
}
function titles(container: HTMLElement) {
  return [...container.querySelectorAll(".review-concept h3")].map(node => node.textContent);
}
describe("review queue priority", () => {
  it("includes a wrong concept beyond the first five and places it before unreviewed concepts", () => {
    const concepts = listConcepts();
    expect(concepts.findIndex(concept => concept.id === "relational-data-model")).toBeGreaterThanOrEqual(5);
    const { container } = show(["relational-data-model"]);
    expect(titles(container)).toEqual(["관계형 데이터 모델", ...concepts.slice(0, 4).map(concept => concept.title)]);
    expect(container.querySelectorAll(".review-concept")).toHaveLength(5);
    expect(container.querySelector(".review-concept a")?.getAttribute("href")).toBe("/concepts/relational-data-model");
  });
  it("keeps source order within each priority and does not let stale reviewed flags hide wrong concepts", () => {
    const concepts = listConcepts();
    const wrong = [concepts.at(-1)!.id, concepts[5].id];
    const { container } = show(wrong, wrong);
    expect(titles(container)).toEqual([concepts[5].title, concepts.at(-1)!.title, ...concepts.slice(0, 3).map(concept => concept.title)]);
  });
  it("excludes unmapped and already reviewed concepts while retaining the five-item cap", () => {
    const concepts = listConcepts();
    const { container } = show([concepts.at(-1)!.id, "untrusted-id"], [concepts[0].id], [concepts.at(-1)!.id]);
    expect(titles(container)).toEqual(concepts.slice(1, 6).map(concept => concept.title));
    expect(container.querySelectorAll(".review-concept")).toHaveLength(5);
  });
  it("shows the existing empty state once every eligible concept is reviewed", () => {
    show([], listConcepts().map(concept => concept.id));
    expect(screen.getByText("복습할 항목이 없습니다")).toBeTruthy();
  });
});
