import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { ExamSession } from "@/components/demo-exam";
import { QuizSession } from "@/components/demo-quiz";
import { withSearchReturn } from "@/lib/search-navigation";
import { startDemoAttempt, readDemoAttempt, submitDemoAttempt } from "@/lib/demo-assessment-client";
import { createDemoAttemptStore } from "@/lib/server/demo-attempt-store";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";

const router = { push: vi.fn(), replace: vi.fn() };
vi.mock("next/navigation", () => ({ useRouter: () => router }));
const root = "/api/demo/assessments/attempts";
const capacity = () => Response.json({ error: "DEMO_CAPACITY_REACHED" }, { status: 503, headers: { "X-Demo-Error": "DEMO_CAPACITY_REACHED" } });
function questions() {
  const data = loadCanonicalUiData();
  if (data.status !== "ready") throw new Error("Synthetic data unavailable");
  return data.questions;
}
beforeEach(() => {
  sessionStorage.clear(); localStorage.clear(); router.push.mockClear(); router.replace.mockClear();
  vi.stubGlobal("fetch", vi.fn(async () => capacity()));
});
afterEach(() => { cleanup(); vi.restoreAllMocks(); vi.unstubAllGlobals(); });

describe("creation capacity error classification", () => {
  it("recognizes the bounded header without reading an incomplete error body and still aborts fetch", async () => {
    const response = new Response(new ReadableStream({ start(controller) { controller.enqueue(new TextEncoder().encode("{")); } }), { status: 503, headers: { "X-Demo-Error": "DEMO_CAPACITY_REACHED" } });
    const read = vi.spyOn(response, "json");
    vi.mocked(fetch).mockResolvedValueOnce(response);
    await expect(startDemoAttempt("quiz-q-1")).rejects.toThrow(/한도에 도달/);
    expect(read).not.toHaveBeenCalled();
    expect(vi.mocked(fetch).mock.calls[0][1]?.signal?.aborted).toBe(true);
    await response.body?.cancel();
  });
  it.each([
    [503, "DEMO_DATA_UNAVAILABLE"], [502, "DEMO_CAPACITY_REACHED"],
  ])("does not classify HTTP %i / %s as creation capacity", async (status, code) => {
    vi.mocked(fetch).mockResolvedValueOnce(Response.json({ error: code }, { status, headers: { "X-Demo-Error": code } }));
    await expect(startDemoAttempt("quiz-q-1")).rejects.not.toThrow(/한도에 도달/);
  });
  it("does not apply creation-only feedback to a result read", async () => {
    await expect(readDemoAttempt("known-attempt")).rejects.toThrow(/저장소를 사용할 수 없습니다/);
    expect(fetch).toHaveBeenCalledOnce();
  });
  it("keeps a submit 503 ambiguous and performs its single owned recovery GET", async () => {
    const store = createDemoAttemptStore();
    const attempt = store.create("quiz-q-1", "owner");
    const answers = [{ itemId: attempt.items[0].itemId, choice: null }];
    const stored = store.submit(attempt.attemptId, "owner", { assessmentId: attempt.assessmentId, answers });
    vi.mocked(fetch).mockResolvedValueOnce(capacity()).mockResolvedValueOnce(Response.json(stored));
    expect(await submitDemoAttempt(attempt, answers)).toEqual(stored);
    expect(vi.mocked(fetch).mock.calls.map(([url, init]) => [url, init?.method])).toEqual([
      [`${root}/${attempt.attemptId}/submit`, "POST"], [`${root}/${attempt.attemptId}`, "GET"],
    ]);
  });
});

describe("capacity recovery actions", () => {
  it("keeps the quiz choice and offers fixed existing-attempt/history links without a submit or storage write", async () => {
    sessionStorage.setItem("unrelated-draft", "keep");
    const searchHref = "/search?q=권한&course=security-engineer";
    render(<QuizSession canonicalQuestions={questions()} searchHref={searchHref}/>);
    fireEvent.click(screen.getAllByRole("radio")[0]);
    fireEvent.click(screen.getByRole("button", { name: "답안 제출" }));
    const notice = await screen.findByRole("region", { name: "새 데모를 잠시 시작할 수 없습니다" });
    expect(document.activeElement).toBe(notice);
    expect(screen.getAllByRole("radio")[0]).toHaveProperty("checked", true);
    expect(screen.getByRole("link", { name: "저장된 시도 확인" }).getAttribute("href")).toBe(withSearchReturn("/exams", searchHref));
    expect(screen.getByRole("link", { name: "최근 제출 기록 보기" }).getAttribute("href")).toBe(withSearchReturn("/exams", searchHref) + "#demo-history-title");
    expect(new URL(screen.getByRole("link", { name: "관련 개념 보기" }).getAttribute("href")!, "https://example.test").searchParams.get("search")).toBe(searchHref);
    expect(screen.queryByRole("button", { name: "새 문항 시도" })).toBeNull();
    expect(fetch).toHaveBeenCalledOnce(); expect(vi.mocked(fetch).mock.calls[0][0]).toBe(root);
    expect(localStorage.getItem("security-learning-state")).toBeNull();
    expect(sessionStorage.getItem("unrelated-draft")).toBe("keep");
  });
  it("can retry the retained owned exam lookup after capacity refusal without replacing its draft", async () => {
    const store = createDemoAttemptStore(); const attempt = store.create("demo-foundations", "owner");
    const draftKey = `securitylearning-demo-answers-v1:${attempt.attemptId}`;
    sessionStorage.setItem("securitylearning-demo-active-v1", attempt.attemptId);
    sessionStorage.setItem(draftKey, '{"item-1":0}');
    vi.mocked(fetch).mockResolvedValueOnce(Response.json({}, { status: 503 }))
      .mockResolvedValueOnce(capacity()).mockResolvedValueOnce(Response.json(attempt));
    render(<ExamSession canonicalQuestions={questions()}/>);
    fireEvent.click(await screen.findByRole("button", { name: /보안 기초 점검/ }));
    fireEvent.click(screen.getByRole("button", { name: "데모 시작" }));
    await screen.findByRole("region", { name: "새 데모를 잠시 시작할 수 없습니다" });
    expect(screen.getByRole("link", { name: "최근 제출 기록 보기" }).getAttribute("href")).toBe("#demo-history-title");
    expect(screen.getAllByRole("button", { name: "저장된 시도 다시 확인" })).toHaveLength(1);
    expect(sessionStorage.getItem(draftKey)).toBe('{"item-1":0}');
    fireEvent.click(screen.getByRole("button", { name: "저장된 시도 다시 확인" }));
    await screen.findByText("문제 1 / 5");
    expect(screen.getAllByRole("radio")[0]).toHaveProperty("checked", true);
    expect(screen.queryByRole("region", { name: "새 데모를 잠시 시작할 수 없습니다" })).toBeNull();
    expect(sessionStorage.getItem("securitylearning-demo-active-v1")).toBe(attempt.attemptId);
    expect(localStorage.getItem("security-learning-state")).toBeNull();
    expect(vi.mocked(fetch).mock.calls.map(([, init]) => init?.method)).toEqual(["GET", "POST", "GET"]);
  });
  it("permits an explicit later creation and clears old feedback on success", async () => {
    const store = createDemoAttemptStore(); const attempt = store.create("demo-foundations", "owner");
    vi.mocked(fetch).mockResolvedValueOnce(capacity()).mockResolvedValueOnce(Response.json(attempt));
    render(<ExamSession canonicalQuestions={questions()}/>);
    fireEvent.click(await screen.findByRole("button", { name: /보안 기초 점검/ }));
    fireEvent.click(screen.getByRole("button", { name: "데모 시작" }));
    await screen.findByRole("region", { name: "새 데모를 잠시 시작할 수 없습니다" });
    await waitFor(() => expect(screen.getByRole("button", { name: "데모 시작" })).toHaveProperty("disabled", false));
    expect(fetch).toHaveBeenCalledOnce();
    fireEvent.click(screen.getByRole("button", { name: "데모 시작" }));
    await screen.findByText("문제 1 / 5");
    expect(screen.queryByRole("region", { name: "새 데모를 잠시 시작할 수 없습니다" })).toBeNull();
    expect(screen.queryByRole("alert")).toBeNull();
    expect(fetch).toHaveBeenCalledTimes(2);
    expect(localStorage.getItem("security-learning-state")).toBeNull();
  });
  it("keeps generic 503 feedback distinct from a known capacity refusal", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(Response.json({ error: "DEMO_DATA_UNAVAILABLE" }, { status: 503 }));
    render(<QuizSession canonicalQuestions={questions()}/>);
    fireEvent.click(screen.getAllByRole("radio")[0]);
    fireEvent.click(screen.getByRole("button", { name: "답안 제출" }));
    expect((await screen.findByRole("alert")).textContent).toContain("저장소를 사용할 수 없습니다");
    expect(screen.queryByRole("region", { name: "새 데모를 잠시 시작할 수 없습니다" })).toBeNull();
    expect(screen.getAllByRole("radio")[0]).toHaveProperty("checked", true);
  });
});
