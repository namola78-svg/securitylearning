import { useSyncExternalStore } from "react";
import type { DemoResult } from "./demo-assessment";

export type DemoHistory = Pick<DemoResult, "attemptId" | "assessmentId" | "submittedAt" | "correct" | "total">;
export type LearningState = { completed: string[]; wrong: string[]; reviewed: string[]; demoHistory?: DemoHistory[] };
export const emptyLearningState: LearningState = { completed: [], wrong: [], reviewed: [] };
export type LearningStorageMode = "loading" | "local" | "memory";

const storageKey = "security-learning-state";
const changeEvent = "security-learning-state-change";
let cachedRaw: string | null | undefined;
let cachedState: LearningState = emptyLearningState;
let sessionState: LearningState = emptyLearningState;
let offlineBaseState: LearningState | null = null;
let pendingPersistence = false;
let initialized = false;
let storageMode: Exclude<LearningStorageMode, "loading"> = "local";

function uniqueStrings(value: unknown): string[] {
  return Array.isArray(value) ? [...new Set(value.filter((item): item is string => typeof item === "string"))].slice(0, 1000) : [];
}

function history(value: unknown): DemoHistory[] {
  if (!Array.isArray(value)) return [];
  const seen = new Set<string>();
  return value.filter((item): item is DemoHistory => !!item && typeof item === "object"
    && typeof item.attemptId === "string" && typeof item.assessmentId === "string" && typeof item.submittedAt === "string"
    && Number.isInteger(item.correct) && Number.isInteger(item.total) && item.correct >= 0 && item.correct <= item.total && item.total > 0 && item.total <= 8)
    .filter((item) => {
      if (seen.has(item.attemptId)) return false;
      seen.add(item.attemptId);
      return true;
    }).slice(0, 20)
    .map(({ attemptId, assessmentId, submittedAt, correct, total }) => ({ attemptId, assessmentId, submittedAt, correct, total }));
}

function normalizeState(value: unknown): LearningState {
  const parsed = value && typeof value === "object" && !Array.isArray(value) ? value as Partial<LearningState> : {};
  return {
    completed: uniqueStrings(parsed.completed),
    wrong: uniqueStrings(parsed.wrong),
    reviewed: uniqueStrings(parsed.reviewed),
    demoHistory: history(parsed.demoHistory),
  };
}

function parseState(raw: string | null): LearningState {
  if (!raw) return emptyLearningState;
  try {
    return normalizeState(JSON.parse(raw));
  } catch {
    return emptyLearningState;
  }
}

function normalizeUpdate(next: LearningState, previous: LearningState): LearningState {
  const updateIds = (key: "completed" | "wrong" | "reviewed"): string[] => {
    const incoming = uniqueStrings(next[key]);
    const existingCounts = new Map<string, number>();
    for (const id of previous[key]) existingCounts.set(id, (existingCounts.get(id) ?? 0) + 1);
    const accepted = new Set<string>();
    return incoming.filter((id) => {
      if (accepted.has(id)) return false;
      accepted.add(id);
      return true;
    }).filter((id) => !existingCounts.has(id) || (existingCounts.get(id) ?? 0) > 0);
  };
  return {
    completed: updateIds("completed"),
    wrong: updateIds("wrong"),
    reviewed: updateIds("reviewed"),
    // Ordinary UI updates cannot alter or forge server-returned result summaries.
    demoHistory: history(previous.demoHistory),
  };
}

function mergeOfflineChanges(persisted: LearningState, base: LearningState, local: LearningState): LearningState {
  const mergeIds = (key: "completed" | "wrong" | "reviewed") => {
    const removed = new Set(base[key].filter((id) => !local[key].includes(id)));
    const retained = persisted[key].filter((id) => !removed.has(id));
    const added = local[key].filter((id) => !base[key].includes(id) && !retained.includes(id));
    return uniqueStrings([...retained, ...added]);
  };
  return {
    completed: mergeIds("completed"),
    wrong: mergeIds("wrong"),
    reviewed: mergeIds("reviewed"),
    demoHistory: history([...(local.demoHistory ?? []), ...(persisted.demoHistory ?? [])]),
  };
}

function sameState(left: LearningState, right: LearningState): boolean {
  const sameStrings = (a: string[], b: string[]) => a.length === b.length && a.every((id, index) => id === b[index]);
  const leftHistory = history(left.demoHistory);
  const rightHistory = history(right.demoHistory);
  return sameStrings(left.completed, right.completed)
    && sameStrings(left.wrong, right.wrong)
    && sameStrings(left.reviewed, right.reviewed)
    && leftHistory.length === rightHistory.length
    && leftHistory.every((item, index) => item.attemptId === rightHistory[index].attemptId
      && item.assessmentId === rightHistory[index].assessmentId && item.submittedAt === rightHistory[index].submittedAt
      && item.correct === rightHistory[index].correct && item.total === rightHistory[index].total);
}

function setMemoryMode(): void {
  if (offlineBaseState === null) offlineBaseState = sessionState;
  storageMode = "memory";
}

function getSnapshot(): LearningState {
  if (typeof window === "undefined") return emptyLearningState;
  let raw: string | null;
  try {
    raw = window.localStorage.getItem(storageKey);
  } catch {
    setMemoryMode();
    return sessionState;
  }
  storageMode = "local";
  if (!initialized) {
    initialized = true;
    cachedRaw = raw;
    cachedState = parseState(raw);
    sessionState = cachedState;
    return cachedState;
  }
  if (pendingPersistence) {
    const merged = mergeOfflineChanges(parseState(raw), offlineBaseState ?? emptyLearningState, sessionState);
    if (!sameState(cachedState, merged)) cachedState = merged;
    sessionState = cachedState;
    const serialized = JSON.stringify(cachedState);
    try {
      if (raw !== serialized) window.localStorage.setItem(storageKey, serialized);
      cachedRaw = serialized;
      pendingPersistence = false;
      offlineBaseState = null;
    } catch {
      setMemoryMode();
    }
    return cachedState;
  }
  if (raw !== cachedRaw) {
    cachedRaw = raw;
    cachedState = parseState(raw);
    sessionState = cachedState;
  }
  return cachedState;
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

function persist(next: LearningState, preserveHistory: boolean): void {
  const previous = sessionState;
  if (!pendingPersistence) offlineBaseState = previous;
  const normalized = normalizeState(next);
  sessionState = { ...normalized, demoHistory: preserveHistory ? history(previous.demoHistory) : history(normalized.demoHistory) };
  cachedState = sessionState;
  initialized = true;
  pendingPersistence = true;
  try {
    const serialized = JSON.stringify(sessionState);
    window.localStorage.setItem(storageKey, serialized);
    cachedRaw = serialized;
    pendingPersistence = false;
    offlineBaseState = null;
    storageMode = "local";
  } catch {
    storageMode = "memory";
  }
  window.dispatchEvent(new Event(changeEvent));
}

export function useLearningState() {
  const state = useSyncExternalStore(subscribe, getSnapshot, () => emptyLearningState);
  return [state, (next: LearningState) => persist(normalizeUpdate(next, sessionState), true)] as const;
}

export function useLearningStorageMode(): LearningStorageMode {
  return useSyncExternalStore(subscribe, () => {
    getSnapshot();
    return storageMode;
  }, () => "loading");
}

export function useLearningStateReady(): boolean {
  return useLearningStorageMode() !== "loading";
}

// Display-only summary from the server response; local storage never authorizes assessment results.
export function applyDemoResult(state: LearningState, result: DemoResult): LearningState {
  const previous = history(state.demoHistory);
  if (previous.some((item) => item.attemptId === result.attemptId)) return state;
  const touched = new Set(result.items.map((item) => item.conceptId));
  const missed = new Set(result.items.filter((item) => item.outcome !== "correct").map((item) => item.conceptId));
  return {
    completed: uniqueStrings([...state.completed, ...result.items.map((item) => item.questionId)]),
    wrong: uniqueStrings([...state.wrong.filter((id) => !touched.has(id)), ...missed]),
    reviewed: state.reviewed.filter((id) => !missed.has(id)),
    demoHistory: [{ attemptId: result.attemptId, assessmentId: result.assessmentId, submittedAt: result.submittedAt, correct: result.correct, total: result.total }, ...previous].slice(0, 20),
  };
}

export function saveDemoResult(result: DemoResult): void {
  const next = applyDemoResult(getSnapshot(), result);
  if (next !== sessionState) persist(next, false);
}