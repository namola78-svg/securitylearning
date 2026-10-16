import { useSyncExternalStore } from "react";

export type LearningState = { completed: string[]; wrong: string[]; reviewed: string[] };
export const emptyLearningState: LearningState = { completed: [], wrong: [], reviewed: [] };
const storageKey = "security-learning-state";
const changeEvent = "security-learning-state-change";
let cachedRaw: string | null | undefined;
let cachedState: LearningState = emptyLearningState;
let sessionState: LearningState = emptyLearningState;

function getSnapshot(): LearningState {
  if (typeof window === "undefined") return emptyLearningState;
  try {
    const raw = window.localStorage.getItem(storageKey);
    if (raw === cachedRaw) return cachedState;
    cachedRaw = raw;
    const parsed = raw ? JSON.parse(raw) as Partial<LearningState> : emptyLearningState;
    cachedState = {
      completed: Array.isArray(parsed.completed) ? parsed.completed : [],
      wrong: Array.isArray(parsed.wrong) ? parsed.wrong : [],
      reviewed: Array.isArray(parsed.reviewed) ? parsed.reviewed : [],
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

export function useLearningState() {
  const state = useSyncExternalStore(subscribe, getSnapshot, () => emptyLearningState);
  function update(next: LearningState) {
    sessionState = next;
    try {
      window.localStorage.setItem(storageKey, JSON.stringify(next));
      cachedRaw = window.localStorage.getItem(storageKey);
      cachedState = next;
    } catch {
      // Keep the current session usable when local storage is unavailable.
    }
    window.dispatchEvent(new Event(changeEvent));
  }
  return [state, update] as const;
}
