import { useSyncExternalStore } from "react";
import type { DemoResult } from "./demo-assessment";

export type DemoHistory = Pick<DemoResult, "attemptId" | "assessmentId" | "submittedAt" | "correct" | "total">;
export type LearningState = { completed: string[]; wrong: string[]; reviewed: string[]; demoHistory?: DemoHistory[] };
export const emptyLearningState: LearningState = { completed: [], wrong: [], reviewed: [] };
const storageKey = "security-learning-state";
const changeEvent = "security-learning-state-change";
let cachedRaw: string | null | undefined;
let cachedState: LearningState = emptyLearningState;
let sessionState: LearningState = emptyLearningState;

function strings(value: unknown): string[] {
  return Array.isArray(value) ? [...new Set(value.filter((item): item is string => typeof item === "string"))].slice(0, 1000) : [];
}
function history(value: unknown): DemoHistory[] {
  if (!Array.isArray(value)) return [];
  return value.filter((item): item is DemoHistory => !!item && typeof item === "object"
    && typeof item.attemptId === "string" && typeof item.assessmentId === "string" && typeof item.submittedAt === "string"
    && Number.isInteger(item.correct) && Number.isInteger(item.total) && item.correct >= 0 && item.correct <= item.total && item.total > 0 && item.total <= 8).slice(0, 20)
    .map(({ attemptId, assessmentId, submittedAt, correct, total }) => ({ attemptId, assessmentId, submittedAt, correct, total }));
}
function getSnapshot(): LearningState {
  if (typeof window === "undefined") return emptyLearningState;
  try {
    const raw = window.localStorage.getItem(storageKey);
    if (raw === cachedRaw) return cachedState;
    cachedRaw = raw;
    const value: unknown = raw ? JSON.parse(raw) : emptyLearningState;
    const parsed = value && typeof value === "object" && !Array.isArray(value) ? value as Partial<LearningState> : emptyLearningState;
    cachedState = {
      completed: strings(parsed.completed),
      wrong: strings(parsed.wrong),
      reviewed: strings(parsed.reviewed),
      demoHistory: history(parsed.demoHistory),
    };
    sessionState = cachedState;
    return cachedState;
  } catch {
    return sessionState;
  }
}

function subscribe(onStoreChange: () => void) {
  if (typeof window === "undefined") return () => undefined;
  window.addEventListener("storage", onStoreChange);
  window.addEventListener(changeEvent, onStoreChange);
  return () => {
    window.removeEventListener("storage", onStoreChange);
    window.removeEventListener(changeEvent, onStoreChange);
  };
}

function updateLearningState(next: LearningState) {
  sessionState = next;
  cachedState = next;
  try {
    window.localStorage.setItem(storageKey, JSON.stringify(next));
    cachedRaw = window.localStorage.getItem(storageKey);
  } catch {
    // Preserve the in-memory snapshot even if reads work but writes are blocked.
  }
  window.dispatchEvent(new Event(changeEvent));
}

// Display convenience only. localStorage/history can be edited and is never server evidence.
export function applyDemoResult(state: LearningState, result: DemoResult): LearningState {
  const previous = history(state.demoHistory);
  if (previous.some(item => item.attemptId === result.attemptId)) return state;
  const touched = new Set(result.items.map(item => item.conceptId));
  const missed = new Set(result.items.filter(item => item.outcome !== "correct").map(item => item.conceptId));
  return {
    completed: [...new Set([...state.completed, ...result.items.map(item => item.questionId)])],
    wrong: [...new Set([...state.wrong.filter(id => !touched.has(id)), ...missed])],
    reviewed: state.reviewed.filter(id => !missed.has(id)),
    demoHistory: [{ attemptId: result.attemptId, assessmentId: result.assessmentId, submittedAt: result.submittedAt, correct: result.correct, total: result.total }, ...previous].slice(0, 20),
  };
}
export function saveDemoResult(result: DemoResult) {
  const state = getSnapshot();
  const next = applyDemoResult(state, result);
  if (next !== state) updateLearningState(next);
}
export function useLearningState() {
  const state = useSyncExternalStore(subscribe, getSnapshot, () => emptyLearningState);
  return [state, updateLearningState] as const;
}
