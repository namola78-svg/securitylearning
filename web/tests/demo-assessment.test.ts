// @vitest-environment node
import { describe, expect, it } from "vitest";
import { createDemoAttemptStore, DemoError } from "@/lib/server/demo-attempt-store";
import { getDemoDefinition } from "@/lib/server/demo-assessment-fixture";
import { applyDemoResult, emptyLearningState } from "@/lib/learning-state";
import type { DemoAttempt } from "@/lib/demo-assessment";

const owner = "browser-a";
function submission(attempt: DemoAttempt, choices = [1, 1, 0, 0, 0]) {
  return { assessmentId: attempt.assessmentId, answers: attempt.items.map((item, index) => ({ itemId: item.itemId, choice: choices[index % choices.length] })) };
}
function throwsCode(fn: () => unknown, status: number, code: string) {
  try { fn(); throw new Error("Expected rejection"); } catch (error) {
    expect(error).toBeInstanceOf(DemoError); expect(error).toMatchObject({ status, code });
  }
}
describe("synthetic server grading", () => {
  it("returns public items only, including on resumed attempts, without sharing mutable state", () => {
    const store = createDemoAttemptStore(); const attempt = store.create("demo-foundations", owner);
    expect(attempt.items).toHaveLength(5);
    expect(JSON.stringify(attempt)).not.toMatch(/correctChoice|explanation|selectedChoice|competenceClaim/);
    attempt.items[0].options[1] = "tampered";
    expect(store.get(attempt.attemptId, owner)).not.toEqual(attempt);
    expect(JSON.stringify(store.get(attempt.attemptId, owner))).not.toContain("explanation");
  });
  it("grades correct, incorrect and unanswered items on the server with unchanged HOLD metadata", () => {
    const store = createDemoAttemptStore(); const attempt = store.create("demo-foundations", owner);
    const body = submission(attempt); body.answers[0].choice = 0;
    const withNull = { ...body, answers: body.answers.map((answer, index) => index === 1 ? { ...answer, choice: null } : answer) };
    const result = store.submit(attempt.attemptId, owner, withNull);
    expect(result).toMatchObject({ correct: 3, total: 5, competenceClaim: false, dataLane: "SYNTHETIC", rightsStatus: "UNKNOWN", publicationStatus: "HOLD", reviewState: "PROPOSED" });
    expect(result.items.map(item => item.outcome)).toEqual(["incorrect", "unanswered", "correct", "correct", "correct"]);
    expect(result.items[0].correctChoice).toBe(1); expect(result.items[0].explanation).toContain("불필요한 권한");
    expect(store.get(attempt.attemptId, owner)).toEqual(result);
  });
  it("uses separate item IDs for the eight-item repeated demo and treats any miss on a concept as wrong", () => {
    const store = createDemoAttemptStore(); const attempt = store.create("demo-access", owner);
    expect(attempt.items).toHaveLength(8); expect(new Set(attempt.items.map(item => item.itemId)).size).toBe(8);
    expect(attempt.items[0].questionId).toBe(attempt.items[5].questionId);
    const body = submission(attempt); body.answers[5].choice = 0;
    const result = store.submit(attempt.attemptId, owner, body);
    const next = applyDemoResult({ completed: [], wrong: ["input-validation", "untouched"], reviewed: ["least-privilege", "input-validation"] }, result);
    expect(result.correct).toBe(7); expect(next.completed).toHaveLength(5);
    expect(next.wrong).toEqual(["untouched", "least-privilege"]); expect(next.reviewed).toEqual(["input-validation"]);
    expect(applyDemoResult(next, result)).toBe(next);
  });
  it.each([
    ["wrong assessment", (body: ReturnType<typeof submission>) => ({ ...body, assessmentId: "demo-access" })],
    ["forged score", (body: ReturnType<typeof submission>) => ({ ...body, score: 100 })],
    ["missing item", (body: ReturnType<typeof submission>) => ({ ...body, answers: body.answers.slice(1) })],
    ["duplicate item", (body: ReturnType<typeof submission>) => ({ ...body, answers: [body.answers[0], body.answers[0], ...body.answers.slice(2)] })],
    ["unknown item", (body: ReturnType<typeof submission>) => ({ ...body, answers: body.answers.map((item, i) => i === 0 ? { ...item, itemId: "item-999" } : item) })],
    ["negative choice", (body: ReturnType<typeof submission>) => ({ ...body, answers: body.answers.map((item, i) => i === 0 ? { ...item, choice: -1 } : item) })],
    ["fractional choice", (body: ReturnType<typeof submission>) => ({ ...body, answers: body.answers.map((item, i) => i === 0 ? { ...item, choice: 1.5 } : item) })],
    ["out-of-range choice", (body: ReturnType<typeof submission>) => ({ ...body, answers: body.answers.map((item, i) => i === 0 ? { ...item, choice: 4 } : item) })],
    ["string choice", (body: ReturnType<typeof submission>) => ({ ...body, answers: body.answers.map((item, i) => i === 0 ? { ...item, choice: "1" } : item) })],
    ["answer key override", (body: ReturnType<typeof submission>) => ({ ...body, answers: body.answers.map((item, i) => i === 0 ? { ...item, correctChoice: 0 } : item) })],
    ["client evidence", (body: ReturnType<typeof submission>) => ({ ...body, publicationStatus: "PUBLISHED", competenceClaim: true })],
  ])("rejects %s without revealing or consuming an unsubmitted attempt", (_label, tamper) => {
    const store = createDemoAttemptStore(); const attempt = store.create("demo-foundations", owner);
    throwsCode(() => store.submit(attempt.attemptId, owner, tamper(submission(attempt))), 400, "INVALID_SUBMISSION");
    expect(store.get(attempt.attemptId, owner).status).toBe("in-progress");
  });
  it("returns the same immutable result for retries in any order and rejects changed resubmission", () => {
    let time = 0; const store = createDemoAttemptStore({ now: () => time });
    const attempt = store.create("demo-foundations", owner); const body = submission(attempt);
    const result = store.submit(attempt.attemptId, owner, body); time = 1000;
    expect(store.submit(attempt.attemptId, owner, { ...body, answers: [...body.answers].reverse() })).toEqual(result);
    body.answers[0].choice = 0;
    throwsCode(() => store.submit(attempt.attemptId, owner, body), 409, "ALREADY_SUBMITTED");
    result.correct = -100; expect((store.get(attempt.attemptId, owner) as { correct: number }).correct).toBe(5);
  });
  it("does not distinguish missing, expired, unowned or cookieless attempts", () => {
    let time = 0; const store = createDemoAttemptStore({ now: () => time, ttlMs: 1000 });
    const attempt = store.create("demo-foundations", owner);
    for (const session of [undefined, "browser-b"]) {
      throwsCode(() => store.get(attempt.attemptId, session), 404, "ATTEMPT_UNAVAILABLE");
      throwsCode(() => store.submit(attempt.attemptId, session, submission(attempt)), 404, "ATTEMPT_UNAVAILABLE");
    }
    time = 1000;
    throwsCode(() => store.get(attempt.attemptId, owner), 404, "ATTEMPT_UNAVAILABLE");
    throwsCode(() => store.submit(attempt.attemptId, owner, submission(attempt)), 404, "ATTEMPT_UNAVAILABLE");
    throwsCode(() => store.get("missing", owner), 404, "ATTEMPT_UNAVAILABLE");
  });
  it("bounds both per-browser and global storage, recovers capacity after expiry, and fails closed on data mismatch", () => {
    let time = 0; const store = createDemoAttemptStore({ now: () => time, capacity: 2, perOwner: 1, ttlMs: 1000 });
    store.create("demo-foundations", owner);
    throwsCode(() => store.create("demo-foundations", owner), 503, "DEMO_CAPACITY_REACHED");
    store.create("demo-foundations", "other");
    throwsCode(() => store.create("demo-foundations", "third"), 503, "DEMO_CAPACITY_REACHED");
    time = 1000; expect(store.create("quiz-q-1", owner).items).toHaveLength(1);
    throwsCode(() => store.create("official-exam", owner), 404, "ASSESSMENT_UNAVAILABLE");
    throwsCode(() => createDemoAttemptStore({ definition: () => { throw new Error("bad registry"); } }).create("demo-foundations", owner), 503, "DEMO_DATA_UNAVAILABLE");
  });
  it("caps local display history at twenty and a retry starts with a new attempt and no selected answers", () => {
    const store = createDemoAttemptStore({ perOwner: 30 }); let state = emptyLearningState;
    for (let i = 0; i < 22; i++) {
      const attempt = store.create("quiz-q-1", owner);
      state = applyDemoResult(state, store.submit(attempt.attemptId, owner, submission(attempt)));
    }
    expect(state.demoHistory).toHaveLength(20);
    const retry = store.create("quiz-q-1", owner);
    expect(state.demoHistory?.some(item => item.attemptId === retry.attemptId)).toBe(false);
    expect(retry.status).toBe("in-progress"); expect(retry).not.toHaveProperty("correct");
    expect(getDemoDefinition("demo-foundations")?.items).toHaveLength(5);
  });
  it("rechecks current canonical/rights eligibility and manifest identity before reading or submitting an existing attempt", () => {
    let withdrawn = false;
    const store = createDemoAttemptStore({ definition: id => withdrawn ? undefined : getDemoDefinition(id) });
    const attempt = store.create("demo-foundations", owner);
    store.submit(attempt.attemptId, owner, submission(attempt));
    withdrawn = true;
    throwsCode(() => store.get(attempt.attemptId, owner), 503, "DEMO_DATA_UNAVAILABLE");
    throwsCode(() => store.submit(attempt.attemptId, owner, submission(attempt)), 503, "DEMO_DATA_UNAVAILABLE");
    let changed = false;
    const changedStore = createDemoAttemptStore({ definition: id => {
      const value = getDemoDefinition(id);
      if (changed && value) value.items[0].options.reverse();
      return value;
    } });
    const current = changedStore.create("demo-foundations", owner); changed = true;
    throwsCode(() => changedStore.get(current.attemptId, owner), 503, "DEMO_DATA_UNAVAILABLE");
    throwsCode(() => changedStore.submit(current.attemptId, owner, submission(current)), 503, "DEMO_DATA_UNAVAILABLE");
  });
});
