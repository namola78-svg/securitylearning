"use client";

import { useLearningState, useLearningStateReady } from "@/lib/learning-state";
import { buildReviewQueue, getReviewQueueCount } from "@/lib/review-queue";
import { listConcepts } from "@/lib/data";

export function ReviewCountBadge({ canonicalConceptIdsByRoute }: { canonicalConceptIdsByRoute: Record<string, string> | null }) {
  const [state] = useLearningState();
  const ready = useLearningStateReady();

  if (!ready || !canonicalConceptIdsByRoute) return null;
  const dueCount = getReviewQueueCount(buildReviewQueue(listConcepts(), canonicalConceptIdsByRoute, state));
  return <span className="nav-count" aria-label={`${dueCount}개 복습 필요`}>{dueCount}</span>;
}
