import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { ExamSession } from "@/components/demo-exam";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";
import { createDemoAttemptStore } from "@/lib/server/demo-attempt-store";
import type { DemoAttempt } from "@/lib/demo-assessment";

const router = { push: vi.fn(), replace: vi.fn() };
vi.mock("next/navigation", () => ({ useRouter: () => router }));
const owner = "resume-browser";
let store: ReturnType<typeof createDemoAttemptStore>;
let attempt: DemoAttempt;
function questions() {
  const value = loadCanonicalUiData();
  if (value.status !== "ready") throw new Error("Synthetic canonical fixture unavailable");
  return value.questions;
}
function draft() { return sessionStorage.getItem(`securitylearning-demo-answers-v1:${attempt.attemptId}`); }
beforeEach(() => {
  localStorage.clear(); sessionStorage.clear(); router.push.mockClear(); router.replace.mockClear();
  store = createDemoAttemptStore(); attempt = store.create("demo-foundations", owner);
  sessionStorage.setItem("securitylearning-demo-active-v1", attempt.attemptId);
  sessionStorage.setItem(`securitylearning-demo-answers-v1:${attempt.attemptId}`, JSON.stringify({ "item-1": 1 }));
  vi.stubGlobal("fetch", vi.fn(async () => Response.json(store.get(attempt.attemptId, owner))));
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
function submitted() {
  return store.submit(attempt.attemptId, owner, { assessmentId: attempt.assessmentId, answers: attempt.items.map((item, i) => ({ itemId: item.itemId, choice: i === 0 ? 1 : null })) });
}

describe("retrying owned exam restoration", () => {
  it("recovers the same owned attempt and draft after an initial transport failure using GET only", async () => {
    vi.mocked(fetch).mockRejectedValueOnce(new TypeError("offline"));
    render(<ExamSession canonicalQuestions={questions()}/>);
    fireEvent.click(await screen.findByRole("button", { name: "저장된 시도 다시 확인" }));
    await screen.findByText("문제 1 / 5");
    expect(screen.getAllByRole("radio")[1]).toHaveProperty("checked", true);
    expect(sessionStorage.getItem("securitylearning-demo-active-v1")).toBe(attempt.attemptId);
    expect(draft()).toBe(JSON.stringify({ "item-1": 1 }));
    expect(localStorage.getItem("security-learning-state")).toBeNull();
    expect(fetch).toHaveBeenCalledTimes(2);
    for (const [url, options] of vi.mocked(fetch).mock.calls) {
      expect(String(url)).toMatch(new RegExp(`/${attempt.attemptId}$`)); expect(options?.method).toBe("GET");
    }
  });
  it("opens a server-confirmed submitted result after retry without another POST or duplicate history", async () => {
    const result = submitted();
    vi.mocked(fetch).mockRejectedValueOnce(new TypeError("lost lookup"));
    render(<ExamSession canonicalQuestions={questions()}/>);
    fireEvent.click(await screen.findByRole("button", { name: "저장된 시도 다시 확인" }));
    await waitFor(() => expect(router.replace).toHaveBeenCalledWith(`/exams/results/${attempt.attemptId}`));
    expect(JSON.parse(localStorage.getItem("security-learning-state")!).demoHistory).toHaveLength(1);
    expect(store.get(attempt.attemptId, owner)).toEqual(result);
    expect(fetch).toHaveBeenCalledTimes(2);
    expect(sessionStorage.getItem("securitylearning-demo-active-v1")).toBeNull();
  });
  it("keeps a failed retry available and preserves the exact draft until a later server read succeeds", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(Response.json({}, { status: 503 })).mockResolvedValueOnce(Response.json({}, { status: 503 }));
    render(<ExamSession canonicalQuestions={questions()}/>);
    fireEvent.click(await screen.findByRole("button", { name: "저장된 시도 다시 확인" }));
    const retry = await screen.findByRole("button", { name: "저장된 시도 다시 확인" });
    expect(screen.queryAllByRole("radio")).toHaveLength(0); expect(draft()).toBe(JSON.stringify({ "item-1": 1 }));
    expect(localStorage.getItem("security-learning-state")).toBeNull();
    fireEvent.click(retry); await screen.findByText("문제 1 / 5");
    expect(fetch).toHaveBeenCalledTimes(3);
  });
  it("does not navigate or apply a late retry result after unmount", async () => {
    const result = submitted(); let resolve!: (response: Response) => void;
    vi.mocked(fetch).mockRejectedValueOnce(new TypeError("offline"))
      .mockImplementationOnce(() => new Promise(done => { resolve = done; }));
    const view = render(<ExamSession canonicalQuestions={questions()}/>);
    fireEvent.click(await screen.findByRole("button", { name: "저장된 시도 다시 확인" }));
    expect(screen.getByText("이 탭의 데모 기록을 확인하고 있습니다…")).toBeTruthy();
    view.unmount(); await act(async () => { resolve(Response.json(result)); });
    expect(router.replace).not.toHaveBeenCalled(); expect(localStorage.getItem("security-learning-state")).toBeNull();
    expect(draft()).toBe(JSON.stringify({ "item-1": 1 }));
  });
  it.each([404, 503])("keeps a server %i rejection closed rather than reconstructing a question/result from local data", async status => {
    vi.mocked(fetch).mockResolvedValueOnce(Response.json({}, { status }));
    render(<ExamSession canonicalQuestions={questions()}/>);
    await screen.findByRole("alert");
    expect(screen.queryAllByRole("radio")).toHaveLength(0);
    expect(screen.queryByRole("button", { name: "시험 제출" })).toBeNull();
    expect(localStorage.getItem("security-learning-state")).toBeNull();
    expect(draft()).toBe(JSON.stringify({ "item-1": 1 })); expect(fetch).toHaveBeenCalledOnce();
  });
});
