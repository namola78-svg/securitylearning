import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { QuizSession } from "@/components/demo-quiz";
import { ExamSession } from "@/components/demo-exam";
import { DemoHistoryList } from "@/components/demo-history";
import ExamsPage from "@/app/exams/page";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";
import { createDemoAttemptStore } from "@/lib/server/demo-attempt-store";
import { withSearchReturn } from "@/lib/search-navigation";
const router = { push: vi.fn(), replace: vi.fn() };
vi.mock("next/navigation", () => ({ useRouter: () => router }));
const searchHref = "/search?q=password&course=security-engineer", examsHref = withSearchReturn("/exams", searchHref);
const data = loadCanonicalUiData();
if (data.status !== "ready") throw new Error("fixture unavailable");
const questions = data.questions;
beforeEach(() => { localStorage.clear(); sessionStorage.clear(); router.push.mockClear(); router.replace.mockClear(); vi.stubGlobal("fetch", vi.fn()); });
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
describe("capacity recovery keeps the validated search context", () => {
  it("keeps capacity recovery links and their fixed fragment in the same search context", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(Response.json({}, { status: 503, headers: { "X-Demo-Error": "DEMO_CAPACITY_REACHED" } }));
    render(<QuizSession canonicalQuestions={questions} initialQuestionId="q-2" searchHref={searchHref}/>);
    fireEvent.click(screen.getAllByRole("radio")[0]);fireEvent.click(screen.getByRole("button", { name: "답안 제출" }));
    await screen.findByRole("alert");
    expect(screen.getByRole("link", { name: "저장된 시도 확인" }).getAttribute("href")).toBe(examsHref);
    expect(screen.getByRole("link", { name: "최근 제출 기록 보기" }).getAttribute("href")).toBe(examsHref + "#demo-history-title");
    expect(fetch).toHaveBeenCalledTimes(1);expect(localStorage.getItem("security-learning-state")).toBeNull();
  });
  it("offers a search return from exams and carries it into local history links", async () => {
    render(await ExamsPage({ searchParams: Promise.resolve({ search: searchHref }) }));
    expect(screen.getByRole("link", { name: "검색 결과로 돌아가기" }).getAttribute("href")).toBe(searchHref);cleanup();
    const id = "10000000-0000-4000-8000-000000000001";
    localStorage.setItem("security-learning-state", JSON.stringify({ completed: [], wrong: [], reviewed: [], demoHistory: [{ attemptId: id, assessmentId: "quiz-q-2", submittedAt: "2026-10-20T10:00:00.000Z", correct: 1, total: 1 }] }));
    render(<DemoHistoryList canonicalQuestionIds={questions.map(item => item.id)} searchHref={searchHref}/>);
    expect(screen.getByRole("link", { name: /서버 결과 다시 확인/ }).getAttribute("href")).toBe(withSearchReturn(`/exams/results/${id}`, searchHref));expect(fetch).not.toHaveBeenCalled();
  });
  it("keeps search context when resuming a submitted owned attempt without mutation", async () => {
    const store = createDemoAttemptStore(), attempt = store.create("quiz-q-2", "owner");
    const result = store.submit(attempt.attemptId, "owner", { assessmentId: attempt.assessmentId, answers: [{ itemId: "item-1", choice: 0 }] });
    sessionStorage.setItem("securitylearning-demo-active-v1", attempt.attemptId);vi.mocked(fetch).mockResolvedValueOnce(Response.json(result));
    render(<ExamSession canonicalQuestions={questions} searchHref={searchHref}/>);
    await waitFor(() => expect(router.replace).toHaveBeenCalledWith(withSearchReturn(`/exams/results/${attempt.attemptId}`, searchHref)));
    expect(fetch).toHaveBeenCalledTimes(1);expect(vi.mocked(fetch).mock.calls[0][1]?.method).toBe("GET");
  });
  it.each([undefined, "https://attacker.invalid/search", ["/search", "/search"], "/search?course=unknown"])("does not invent search provenance for exam entry %j", async search => {
    render(await ExamsPage({ searchParams: Promise.resolve({ search }) }));expect(screen.queryByRole("link", { name: "검색 결과로 돌아가기" })).toBeNull();expect(fetch).not.toHaveBeenCalled();
  });
});
