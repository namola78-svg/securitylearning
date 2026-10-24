import type { DemoResult } from "./demo-assessment";

export type ReviewFilter = "all" | "incorrect" | "unanswered";
type Position = { attemptId: string; filter: ReviewFilter; itemId: string | null };
const key = "securitylearning-demo-review-v1";
const filters: readonly unknown[] = ["all", "incorrect", "unanswered"];

function positions(): Position[] {
  try {
    const raw: unknown = JSON.parse(sessionStorage.getItem(key) ?? "[]");
    if (!Array.isArray(raw)) return [];
    return raw.filter((value): value is Position => value !== null && typeof value === "object"
      && typeof value.attemptId === "string" && filters.includes(value.filter)
      && (typeof value.itemId === "string" || value.itemId === null)).slice(-20);
  } catch { return []; }
}

export function readReviewPosition(result: DemoResult): { filter: ReviewFilter; index: number } {
  const fallback = { filter: "all" as const, index: 0 };
  const saved = positions().find(position => position.attemptId === result.attemptId);
  if (!saved) return fallback;
  // The fresh owned server result supplies every item, outcome, answer and explanation.
  const visible = result.items.filter(item => saved.filter === "all" || item.outcome === saved.filter);
  if (!visible.length && saved.itemId === null) return { filter: saved.filter, index: 0 };
  const index = visible.findIndex(item => item.itemId === saved.itemId);
  return index < 0 ? fallback : { filter: saved.filter, index };
}

export function rememberReviewPosition(result: DemoResult, filter: ReviewFilter, itemId: string | null) {
  try {
    // Bounded display preferences only: never store the result or grading fields here.
    const saved = positions().filter(position => position.attemptId !== result.attemptId).slice(-19)
      .map(({ attemptId, filter, itemId }) => ({ attemptId, filter, itemId }));
    sessionStorage.setItem(key, JSON.stringify([...saved, { attemptId: result.attemptId, filter, itemId }]));
  } catch { /* Best effort; in-memory review remains usable. */ }
}
