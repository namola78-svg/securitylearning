// Convenience state only; no credentials, answers, exam attempts, or authority.
export type Preferences = {
  version: 1;
  search: { q: string; course: string };
  flashcards: { q: string; course: string; unit: string; card: string };
};
export type Storage = { getItem(key: string): Promise<string | null>; setItem(key: string, value: string): Promise<unknown> };
export type Session = { ready: boolean; mode: "loading" | "persistent" | "memory"; preferences: Preferences; reset: boolean };
export const preferenceKey = "securitylearning-mobile-preferences-v1";
export const defaults = (): Preferences => ({
  version: 1, search: { q: "", course: "" }, flashcards: { q: "", course: "", unit: "", card: "" },
});
function record(value: unknown): value is Record<string, unknown> {
  return !!value && typeof value === "object" && !Array.isArray(value);
}
export function decodePreferences(raw: string | null): { preferences: Preferences; reset: boolean } {
  if (raw === null) return { preferences: defaults(), reset: false };
  try {
    if (raw.length > 8192) throw new Error("oversized");
    const value: unknown = JSON.parse(raw);
    if (!record(value) || value.version !== 1 || !record(value.search) || !record(value.flashcards)) throw new Error("invalid");
    const query = (v: unknown, limit: number): string => {
      if (typeof v !== "string" || v.length > limit || v.normalize("NFKC").length > limit) throw new Error("invalid string");
      return v;
    };
    return { preferences: {
      version: 1,
      search: { q: query(value.search.q, 100), course: query(value.search.course, 100) },
      flashcards: { q: query(value.flashcards.q, 120), course: query(value.flashcards.course, 100),
        unit: query(value.flashcards.unit, 120), card: query(value.flashcards.card, 100) },
    }, reset: false };
  } catch { return { preferences: defaults(), reset: true }; }
}
export function createSessionStore(storage: Storage) {
  let current: Session = { ready: false, mode: "loading", preferences: defaults(), reset: false };
  const listeners = new Set<() => void>();
  let hydration: Promise<void> | undefined;
  let writes = Promise.resolve();
  let generation = 0;
  const publish = (next: Session) => { current = next; for (const listener of listeners) listener(); };
  return {
    snapshot: () => current,
    subscribe(listener: () => void) { listeners.add(listener); return () => { listeners.delete(listener); }; },
    hydrate(): Promise<void> {
      hydration ??= (async () => {
        try {
          const parsed = decodePreferences(await storage.getItem(preferenceKey));
          publish({ ready: true, mode: "persistent", ...parsed });
        } catch { publish({ ready: true, mode: "memory", preferences: defaults(), reset: false }); }
      })();
      return hydration;
    },
    update(change: (previous: Preferences) => Preferences): void {
      if (!current.ready) return;
      const next = decodePreferences(JSON.stringify(change(current.preferences)));
      const id = ++generation;
      const serialized = JSON.stringify(next.preferences);
      publish({ ...current, preferences: next.preferences, reset: next.reset });
      // Serialize writes so an older slow write cannot overwrite a newer selection.
      writes = writes.then(async () => {
        try {
          await storage.setItem(preferenceKey, serialized);
          if (id === generation) publish({ ...current, mode: "persistent" });
        } catch {
          if (id === generation) publish({ ...current, mode: "memory" });
        }
      });
    },
    flush: () => writes,
  };
}
