import { afterEach, describe, expect, it } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import { Dashboard } from "@/components/dashboard";
import { ReviewCountBadge } from "@/components/review-count-badge";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";
import { listConcepts } from "@/lib/data";
import { buildReviewQueue, getReviewQueueCount } from "@/lib/review-queue";

afterEach(() => {
  cleanup();
  localStorage.clear();
});

function canonicalMaps() {
  const data = loadCanonicalUiData();
  if (data.status !== "ready") throw new Error("Canonical DEMO data should validate.");
  return {
    credentials: Object.fromEntries(data.credentials.map(({ routeId, canonicalId }) => [routeId, canonicalId])),
    concepts: Object.fromEntries(data.concepts.map(({ routeId, canonicalId }) => [routeId, canonicalId])),
  };
}

describe("dashboard and review queue consistency", () => {
  it("excludes reviewed concepts from due while retaining wrong records separately", () => {
    const maps = canonicalMaps();
    const queue = buildReviewQueue(listConcepts(), maps.concepts, {
      completed: [],
      wrong: ["least-privilege"],
      reviewed: ["least-privilege"],
    });

    expect(queue.due.some(({ id }) => id === "least-privilege")).toBe(false);
    expect(queue.completed.some(({ id }) => id === "least-privilege")).toBe(true);
    expect(queue.wrong.some(({ id }) => id === "least-privilege")).toBe(true);
    expect(getReviewQueueCount(queue)).toBe(queue.due.length);
  });

  it("uses the same due count in the dashboard and sidebar and omits completed items from the dashboard list", () => {
    const maps = canonicalMaps();
    localStorage.setItem("security-learning-state", JSON.stringify({
      completed: [], wrong: ["least-privilege"], reviewed: ["least-privilege"],
    }));
    render(<>
      <Dashboard canonicalCredentialIdsByRoute={maps.credentials} canonicalConceptIdsByRoute={maps.concepts} />
      <ReviewCountBadge canonicalConceptIdsByRoute={maps.concepts} />
    </>);

    const queueHeading = screen.getByRole("heading", { name: /복습이 필요한 개념/ });
    const dashboardDueCount = Number(queueHeading.textContent?.match(/(\d+)$/)?.[1]);
    expect(dashboardDueCount).toBe(Number(document.querySelector(".nav-count")?.textContent));
    expect(document.querySelector(`.review-row[href="/concepts/least-privilege"]`)).toBeNull();
    expect(document.querySelector(".nav-count")?.getAttribute("aria-label")).toBe(`${dashboardDueCount}개 복습 필요`);
  });
});
