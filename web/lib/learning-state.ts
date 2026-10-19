import { useSyncExternalStore } from "react";

export type LearningState = { completed: string[]; wrong: string[]; reviewed: string[] };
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
  return Array.isArray(value) ? value.filter((item): item is string => typeof item === "string") : [];
}

function normalizeState(value: unknown): LearningState {
  const parsed = value && typeof value === "object" ? value as Partial<LearningState> : {};
  return {
    completed: uniqueStrings(parsed.completed),
    wrong: uniqueStrings(parsed.wrong),
    reviewed: uniqueStrings(parsed.reviewed),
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
  const updateIds = (key: keyof LearningState): string[] => {
    const incoming = uniqueStrings(next[key]);
    const existingCounts = new Map<string, number>();
    for (const id of previous[key]) existingCounts.set(id, (existingCounts.get(id) ?? 0) + 1);
    const incomingCounts = new Map<string, number>();
    for (const id of incoming) incomingCounts.set(id, (incomingCounts.get(id) ?? 0) + 1);
    const acceptedCounts = new Map<string, number>();
    return incoming.filter((id) => {
      const accepted = acceptedCounts.get(id) ?? 0;
      const limit = existingCounts.has(id) ? Math.min(existingCounts.get(id) ?? 0, incomingCounts.get(id) ?? 0) : 1;
      if (accepted >= limit) return false;
      acceptedCounts.set(id, accepted + 1);
      return true;
    });
  };
  return { completed: updateIds("completed"), wrong: updateIds("wrong"), reviewed: updateIds("reviewed") };
}

function mergeOfflineChanges(persisted: LearningState, base: LearningState, local: LearningState): LearningState {
  const mergeIds = (key: keyof LearningState) => {
    const removed = new Set(base[key].filter((id) => !local[key].includes(id)));
    const retained = persisted[key].filter((id) => !removed.has(id));
    const added = local[key].filter((id) => !base[key].includes(id) && !retained.includes(id));
    return [...retained, ...added];
  };
  return { completed: mergeIds("completed"), wrong: mergeIds("wrong"), reviewed: mergeIds("reviewed") };
}

function sameState(left: LearningState, right: LearningState): boolean {
  return left.completed.length === right.completed.length
    && left.completed.every((id, index) => id === right.completed[index])
    && left.wrong.length === right.wrong.length
    && left.wrong.every((id, index) => id === right.wrong[index])
    && left.reviewed.length === right.reviewed.length
    && left.reviewed.every((id, index) => id === right.reviewed[index]);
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

function getStorageSnapshot(): Exclude<LearningStorageMode, "loading"> {
  getSnapshot();
  return storageMode;
}

export function useLearningState() {
  const state = useSyncExternalStore(subscribe, getSnapshot, () => emptyLearningState);
  function update(next: LearningState) {
    const previous = sessionState;
    if (!pendingPersistence) offlineBaseState = previous;
    sessionState = normalizeUpdate(next, previous);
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
  return [state, update] as const;
}

export function useLearningStorageMode(): LearningStorageMode {
  return useSyncExternalStore(subscribe, getStorageSnapshot, () => "loading");
}

export function useLearningStateReady(): boolean {
  return useLearningStorageMode() !== "loading";
}
