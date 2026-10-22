import assert from "node:assert/strict";
import { test } from "node:test";
import { createSessionStore, decodePreferences, defaults, preferenceKey } from "../src/session-store.ts";
const deferred = () => { let resolve; const promise = new Promise(r => { resolve = r; }); return { promise, resolve }; };
test("hydration cannot overwrite user actions; writes are blocked until the saved state is read", async () => {
  const read = deferred(), writes = [];
  const saved = defaults(); saved.search.q = "권한";
  const store = createSessionStore({ getItem: () => read.promise, setItem: async (...args) => { writes.push(args); } });
  const first = store.hydrate(), second = store.hydrate();
  assert.equal(first, second); assert.equal(store.snapshot().ready, false);
  store.update(s => ({ ...s, search: { q: "premature", course: "" } }));
  assert.equal(writes.length, 0);
  read.resolve(JSON.stringify(saved)); await first;
  assert.equal(store.snapshot().preferences.search.q, "권한"); assert.equal(store.snapshot().ready, true);
});
test("out-of-order storage completion cannot replace the latest search", async () => {
  const blocked = deferred(), writes = []; let calls = 0;
  const store = createSessionStore({ getItem: async () => null, setItem: async (key, value) => {
    writes.push([key, JSON.parse(value)]); if (++calls === 1) await blocked.promise;
  } });
  await store.hydrate();
  store.update(s => ({ ...s, search: { q: "first", course: "" } }));
  store.update(s => ({ ...s, search: { q: "latest", course: "isms-p" } }));
  await Promise.resolve(); assert.equal(writes.length, 1);
  blocked.resolve(); await store.flush();
  assert.equal(writes.length, 2); assert.equal(writes[1][0], preferenceKey);
  assert.equal(writes[1][1].search.q, "latest");
});
test("write failure retains in-memory preferences and a subsequent save can recover", async () => {
  let fail = true;
  const store = createSessionStore({ getItem: async () => null, setItem: async () => { if (fail) throw new Error("quota"); } });
  await store.hydrate();
  store.update(s => ({ ...s, search: { q: "최소", course: "" } })); await store.flush();
  assert.equal(store.snapshot().mode, "memory"); assert.equal(store.snapshot().preferences.search.q, "최소");
  fail = false;
  store.update(s => ({ ...s, search: { q: "최소 권한", course: "" } })); await store.flush();
  assert.equal(store.snapshot().mode, "persistent");
});
test("unavailable storage still allows a full in-memory session", async () => {
  const store = createSessionStore({ getItem: async () => { throw new Error("denied"); }, setItem: async () => { throw new Error("denied"); } });
  await store.hydrate(); assert.equal(store.snapshot().mode, "memory"); assert.equal(store.snapshot().ready, true);
  store.update(s => ({ ...s, flashcards: { q: "", course: "", unit: "", card: "fc-3" } })); await store.flush();
  assert.equal(store.snapshot().preferences.flashcards.card, "fc-3");
});
test("malformed, oversized and unsupported records reset; arbitrary fields are not retained", () => {
  for (const raw of ["{", "null", "[]", JSON.stringify({ ...defaults(), version: 2 }), "x".repeat(8193)]) {
    assert.equal(decodePreferences(raw).reset, true);
  }
  const normalized = decodePreferences(JSON.stringify({ ...defaults(), accessToken: "never retain", result: { correct: 8 } }));
  assert.equal(normalized.reset, false); assert.equal("accessToken" in normalized.preferences, false);
  assert.equal("result" in normalized.preferences, false);
});
test("persisted search and card position restore after recreating the store", async () => {
  let bytes = null;
  const storage = { getItem: async () => bytes, setItem: async (_key, value) => { bytes = value; } };
  const first = createSessionStore(storage); await first.hydrate();
  first.update(s => ({ ...s, search: { q: "비밀번호", course: "security-engineer" },
    flashcards: { q: "", course: "", unit: "", card: "fc-2" } })); await first.flush();
  const reopened = createSessionStore(storage); await reopened.hydrate();
  assert.deepEqual(reopened.snapshot().preferences, first.snapshot().preferences);
});
