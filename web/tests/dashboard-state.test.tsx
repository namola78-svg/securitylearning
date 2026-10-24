import { afterEach, describe, expect, it } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { Dashboard } from "@/components/dashboard";
import { ReviewAction } from "@/components/learning-actions";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";

afterEach(() => { cleanup(); localStorage.clear(); });
function props() {
  const data = loadCanonicalUiData();
  if (data.status !== "ready") throw new Error("Synthetic canonical fixture unavailable");
  return {
    canonicalCredentialIdsByRoute: Object.fromEntries(data.credentials.map(item => [item.routeId, item.canonicalId])),
    canonicalConceptIdsByRoute: Object.fromEntries(data.concepts.map(item => [item.routeId, item.canonicalId])),
  };
}
function metric(container: HTMLElement, label: string) {
  const card = [...container.querySelectorAll(".stat-card")].find(card => card.querySelector(".stat-label")?.textContent === label);
  return card?.querySelector("strong")?.textContent?.replace(/\s+/g, " ").trim();
}
describe("dashboard local learning counts", () => {
  it("starts with zero wrong/reviewed concepts and does not fabricate study time or active enrolments", () => {
    const { container } = render(<Dashboard {...props()}/>);
    expect(metric(container, "제공 과정")).toBe("7 개 과정");
    expect(metric(container, "복습 완료 개념")).toBe("0 개");
    expect(metric(container, "오답 개념")).toBe("0 개");
    expect(screen.queryByText("이번 주 학습")).toBeNull();
    expect(screen.queryByText("진행 중인 과정")).toBeNull();
    expect(screen.getByText("아직 오답 개념이 없어요")).toBeTruthy();
  });
  it("counts only distinct eligible concepts and keeps its wrong-note links consistent with the count", () => {
    localStorage.setItem("security-learning-state", JSON.stringify({ completed: ["q-1"], wrong: ["relational-data-model", "relational-data-model", "missing", "least-privilege"], reviewed: ["control-purpose", "control-purpose", "missing"] }));
    const value = props(); delete value.canonicalConceptIdsByRoute["least-privilege"];
    const { container } = render(<Dashboard {...value}/>);
    expect(metric(container, "오답 개념")).toBe("1 개");
    expect(metric(container, "복습 완료 개념")).toBe("1 개");
    expect(container.querySelectorAll(".review-row")).toHaveLength(1);
    expect(container.querySelector(".review-row")?.getAttribute("href")).toBe("/concepts/relational-data-model");
    expect(container.querySelector(".review-row")?.textContent).toContain("오답노트에 저장된 개념");
  });
  it("reflects a real review action immediately without conflating review with a correct answer", () => {
    localStorage.setItem("security-learning-state", JSON.stringify({ completed: [], wrong: ["least-privilege"], reviewed: [] }));
    const { container } = render(<><Dashboard {...props()}/><ReviewAction conceptId="least-privilege"/></>);
    expect(metric(container, "복습 완료 개념")).toBe("0 개");
    fireEvent.click(screen.getByRole("button", { name: "복습 완료로 표시" }));
    expect(metric(container, "복습 완료 개념")).toBe("1 개");
    expect(metric(container, "오답 개념")).toBe("1 개");
  });
});
