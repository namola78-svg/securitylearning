import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { QuizSession } from "@/components/demo-quiz";
import { ExamSession } from "@/components/demo-exam";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";
import { createDemoAttemptStore } from "@/lib/server/demo-attempt-store";
import { readDemoAttempt, submitDemoAttempt } from "@/lib/demo-assessment-client";
import type { DemoAttempt, DemoResult } from "@/lib/demo-assessment";

const router = { push: vi.fn(), replace: vi.fn() };
vi.mock("next/navigation", () => ({ useRouter: () => router }));
let store: ReturnType<typeof createDemoAttemptStore>;
const owner = "recovery-browser";
const root = "/api/demo/assessments/attempts";
let loseAfterCommit = false;
function questions() {
  const data = loadCanonicalUiData();
  if (data.status !== "ready") throw new Error("Synthetic data unavailable");
  return data.questions;
}
function answers(attempt: DemoAttempt) {
  return attempt.items.map(item => ({ itemId: item.itemId, choice: null }));
}
function submitCalls() {
  return vi.mocked(fetch).mock.calls.filter(([url]) => String(url).endsWith("/submit"));
}
beforeEach(() => {
  localStorage.clear(); sessionStorage.clear(); router.push.mockClear(); router.replace.mockClear();
  store = createDemoAttemptStore(); loseAfterCommit = false;
  vi.stubGlobal("fetch", vi.fn(async (url: string, options: RequestInit) => {
    const path = url.slice(root.length);
    if (!path) return Response.json(store.create(JSON.parse(options.body as string).assessmentId, owner));
    const id = path.split("/")[1];
    if (!path.endsWith("/submit")) return Response.json(store.get(id, owner));
    const result = store.submit(id, owner, JSON.parse(options.body as string));
    if (loseAfterCommit) throw new TypeError("response lost after server commit");
    return Response.json(result);
  }));
});
afterEach(() => { cleanup(); vi.useRealTimers(); vi.restoreAllMocks(); vi.unstubAllGlobals(); });

describe("ambiguous submission recovery", () => {
  it("recovers a committed result with one owned GET and no second POST when the submission response is lost", async () => {
    const attempt = store.create("quiz-q-1", owner); loseAfterCommit = true;
    const result = await submitDemoAttempt(attempt, answers(attempt));
    expect(result.status).toBe("submitted"); expect(result.correct).toBe(0);
    expect(submitCalls()).toHaveLength(1); expect(fetch).toHaveBeenCalledTimes(2);
    expect(result).toEqual(store.get(attempt.attemptId, owner));
  });
  it("does not grade or invent a result when the request never reached the server", async () => {
    const attempt = store.create("quiz-q-1", owner);
    vi.mocked(fetch).mockRejectedValueOnce(new TypeError("offline before commit"));
    await expect(submitDemoAttempt(attempt, answers(attempt))).rejects.toThrow();
    expect(store.get(attempt.attemptId, owner).status).toBe("in-progress");
    expect(submitCalls()).toHaveLength(1);
  });
  it.each([400, 403, 404, 409, 415])("does not mask an explicit HTTP %i rejection with a result lookup", async status => {
    const attempt = store.create("quiz-q-1", owner);
    vi.mocked(fetch).mockResolvedValueOnce(Response.json({ error: "rejected" }, { status }));
    await expect(submitDemoAttempt(attempt, answers(attempt))).rejects.toThrow();
    expect(fetch).toHaveBeenCalledTimes(1);
  });
  it.each([502, 503])("recovers an existing committed result after an ambiguous HTTP %i response", async status => {
    const attempt = store.create("quiz-q-1", owner);
    const result = store.submit(attempt.attemptId, owner, { assessmentId: attempt.assessmentId, answers: answers(attempt) });
    vi.mocked(fetch).mockResolvedValueOnce(Response.json({ error: "upstream unavailable" }, { status }));
    expect(await submitDemoAttempt(attempt, answers(attempt))).toEqual(result);
    expect(submitCalls()).toHaveLength(1);
  });
  it("recovers a committed result when a successful response body is unreadable", async () => {
    const attempt = store.create("quiz-q-1", owner);
    const result = store.submit(attempt.attemptId, owner, { assessmentId: attempt.assessmentId, answers: answers(attempt) });
    vi.mocked(fetch).mockResolvedValueOnce(new Response("{", { status: 200 }));
    expect(await submitDemoAttempt(attempt, answers(attempt))).toEqual(result);
    expect(submitCalls()).toHaveLength(1);
  });
  it.each([404, 503])("does not bypass an HTTP %i eligibility/ownership failure during recovery", async status => {
    const attempt = store.create("quiz-q-1", owner);
    vi.mocked(fetch).mockRejectedValueOnce(new TypeError("lost response"))
      .mockResolvedValueOnce(Response.json({ error: "unavailable" }, { status }));
    await expect(submitDemoAttempt(attempt, answers(attempt))).rejects.toThrow();
    expect(submitCalls()).toHaveLength(1); expect(fetch).toHaveBeenCalledTimes(2);
  });
  it("rejects a recovery response belonging to another attempt", async () => {
    const attempt = store.create("quiz-q-1", owner); const other = store.create("quiz-q-1", owner);
    const result = store.submit(other.attemptId, owner, { assessmentId: other.assessmentId, answers: answers(other) });
    vi.mocked(fetch).mockRejectedValueOnce(new TypeError("lost response")).mockResolvedValueOnce(Response.json(result));
    await expect(submitDemoAttempt(attempt, answers(attempt))).rejects.toThrow();
  });
  it("cancels a hung request after the bounded timeout", async () => {
    vi.useFakeTimers();
    vi.mocked(fetch).mockImplementationOnce((_url, options) => new Promise((_resolve, reject) => {
      options?.signal?.addEventListener("abort", () => reject(new DOMException("aborted", "AbortError")));
    }));
    const pending = readDemoAttempt("test-attempt");
    const outcome = pending.then(() => "unexpected success", error => error);
    expect(vi.mocked(fetch).mock.calls[0][1]?.signal).toBeInstanceOf(AbortSignal);
    await vi.advanceTimersByTimeAsync(15_000);
    expect(await outcome).toBeInstanceOf(Error);
  });
});

describe("screen recovery boundaries", () => {
  it.each(["prompt", "choice-order", "canonical-id"])("refuses quiz submission when server %s differs from the rendered question", async field => {
    const attempt = store.create("quiz-q-1", owner);
    if (field === "prompt") attempt.items[0].prompt += " changed";
    if (field === "choice-order") attempt.items[0].options.reverse();
    if (field === "canonical-id") attempt.items[0].canonicalQuestionId = "question:demo.q-2";
    vi.mocked(fetch).mockResolvedValueOnce(Response.json(attempt));
    render(<QuizSession canonicalQuestions={questions()}/>);
    const option = screen.getByRole("radio", { name: /모든 사용자/ }) as HTMLInputElement;
    fireEvent.click(option); fireEvent.click(screen.getByRole("button", { name: "답안 제출" }));
    await waitFor(() => expect(screen.queryByRole("alert")).not.toBeNull());
    expect(submitCalls()).toHaveLength(0); expect(option.checked).toBe(true);
    expect(localStorage.getItem("security-learning-state")).toBeNull();
    expect(store.get(attempt.attemptId, owner).status).toBe("in-progress");
  });
  it("restores inline quiz feedback from the server after a lost committed response and applies history once", async () => {
    loseAfterCommit = true;
    render(<QuizSession canonicalQuestions={questions()}/>);
    fireEvent.click(screen.getByRole("radio", { name: /모든 사용자/ }));
    fireEvent.click(screen.getByRole("button", { name: "답안 제출" }));
    expect((await screen.findByRole("status")).textContent).toContain("다시 살펴볼까요");
    expect(submitCalls()).toHaveLength(1);
    expect(JSON.parse(localStorage.getItem("security-learning-state")!).demoHistory).toHaveLength(1);
  });
  it("opens the committed exam result after a lost response without resubmitting", async () => {
    loseAfterCommit = true;
    render(<ExamSession canonicalQuestions={questions()}/>);
    fireEvent.click(await screen.findByRole("button", { name: /보안 기초 점검/ }));
    fireEvent.click(screen.getByRole("button", { name: "데모 시작" }));
    fireEvent.click(await screen.findByRole("button", { name: "시험 제출" }));
    fireEvent.click(screen.getByRole("button", { name: "제출하고 결과 보기" }));
    await waitFor(() => expect(router.push).toHaveBeenCalledOnce());
    expect(submitCalls()).toHaveLength(1);
    expect(JSON.parse(localStorage.getItem("security-learning-state")!).demoHistory).toHaveLength(1);
  });
  it("shows the stored selected answer when a recovered immutable result differs from the current draft", async () => {
    const attempt = store.create("quiz-q-1", owner);
    const result = store.submit(attempt.attemptId, owner, { assessmentId: attempt.assessmentId, answers: [{ itemId: "item-1", choice: 0 }] });
    vi.mocked(fetch).mockResolvedValueOnce(Response.json(attempt))
      .mockResolvedValueOnce(Response.json({ error: "upstream unavailable" }, { status: 503 }))
      .mockResolvedValueOnce(Response.json(result));
    render(<QuizSession canonicalQuestions={questions()}/>);
    fireEvent.click(screen.getByRole("radio", { name: /업무 수행에 필요한 최소/ }));
    fireEvent.click(screen.getByRole("button", { name: "답안 제출" }));
    await screen.findByRole("status");
    expect((screen.getByRole("radio", { name: /모든 사용자/ }) as HTMLInputElement).checked).toBe(true);
    expect((screen.getByRole("radio", { name: /업무 수행에 필요한 최소/ }) as HTMLInputElement).checked).toBe(false);
    expect(submitCalls()).toHaveLength(1);
  });
  it("automatically submits the latest choices and unanswered items once at timer zero", async () => {
    vi.useFakeTimers({ toFake: ["Date", "setInterval", "clearInterval"] });
    render(<ExamSession canonicalQuestions={questions()}/>);
    fireEvent.click(await screen.findByRole("button", { name: /보안 기초 점검/ }));
    fireEvent.click(screen.getByRole("button", { name: "데모 시작" }));
    await screen.findByText("문제 1 / 5");
    fireEvent.click(screen.getByRole("radio", { name: /업무 수행에 필요한 최소/ }));
    await act(async () => { vi.advanceTimersByTime(601_000); });
    await waitFor(() => expect(router.push).toHaveBeenCalledOnce());
    await act(async () => { vi.advanceTimersByTime(60_000); });
    expect(submitCalls()).toHaveLength(1);
    const [url, options] = submitCalls()[0];
    const body = JSON.parse(options!.body as string);
    expect(body.answers.map((answer: { choice: number | null }) => answer.choice)).toEqual([1, null, null, null, null]);
    const result = store.get(String(url).split("/").at(-2)!, owner) as DemoResult;
    expect(result.correct).toBe(1); expect(result.items.filter(item => item.outcome === "unanswered")).toHaveLength(4);
  });
  it("keeps in-memory exam choices usable when sessionStorage writes are denied", async () => {
    const setItem = Storage.prototype.setItem;
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(function(this: Storage, key, value) {
      if (this === sessionStorage) throw new DOMException("denied", "SecurityError");
      setItem.call(this, key, value);
    });
    render(<ExamSession canonicalQuestions={questions()}/>);
    fireEvent.click(await screen.findByRole("button", { name: /보안 기초 점검/ }));
    fireEvent.click(screen.getByRole("button", { name: "데모 시작" }));
    await screen.findByText("문제 1 / 5");
    fireEvent.click(screen.getByRole("radio", { name: /업무 수행에 필요한 최소/ }));
    fireEvent.click(screen.getByRole("button", { name: "2번 문제로 이동" }));
    fireEvent.click(screen.getByRole("button", { name: "1번 문제로 이동" }));
    expect((screen.getByRole("radio", { name: /업무 수행에 필요한 최소/ }) as HTMLInputElement).checked).toBe(true);
    fireEvent.click(screen.getByRole("button", { name: "시험 제출" }));
    fireEvent.click(screen.getByRole("button", { name: "제출하고 결과 보기" }));
    await waitFor(() => expect(router.push).toHaveBeenCalledOnce());
    expect(JSON.parse(localStorage.getItem("security-learning-state")!).demoHistory[0].correct).toBe(1);
  });
});
