import type { Concept } from "@/lib/data";
import type { LearningState } from "@/lib/learning-state";

export type ReviewQueue = {
  all: Concept[];
  due: Concept[];
  completed: Concept[];
  wrong: Concept[];
};

export function buildReviewQueue(
  concepts: readonly Concept[],
  canonicalConceptIdsByRoute: Record<string, string>,
  state: LearningState,
): ReviewQueue {
  const canonical = concepts.filter((concept) => Boolean(canonicalConceptIdsByRoute[concept.id]));
  const reviewedIds = new Set(state.reviewed);
  const wrongIds = new Set(state.wrong);
  const due = canonical
    .filter((concept) => !reviewedIds.has(concept.id))
    .sort((left, right) => Number(wrongIds.has(right.id)) - Number(wrongIds.has(left.id)));

  return {
    all: [...canonical],
    due,
    completed: canonical.filter((concept) => reviewedIds.has(concept.id)),
    wrong: canonical.filter((concept) => wrongIds.has(concept.id)),
  };
}

export function getReviewQueueCount(queue: ReviewQueue): number {
  return queue.due.length;
}
