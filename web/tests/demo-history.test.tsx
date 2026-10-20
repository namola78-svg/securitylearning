import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { DemoHistoryList } from "@/components/demo-history";

const first = { attemptId: "10000000-0000-4000-8000-000000000001", assessmentId: "demo-access", submittedAt: "2026-10-19T13:00:00.000Z", correct: 8, total: 8 };
const second = { ...first, attemptId: "10000000-0000-4000-8000-000000000002", assessmentId: "quiz-q-5", correct: 1, total: 1 };
function show(records: unknown[], canonicalQuestionIds = ["question:demo.q-5"]) {
  localStorage.setItem("security-learning-state", JSON.stringify({ completed: [], wrong: [], reviewed: [], demoHistory: records }));
  return render(<DemoHistoryList canonicalQuestionIds={canonicalQuestionIds}/>);
}
beforeEach(() => { localStorage.clear(); window.history.replaceState({}, "", "/exams"); vi.stubGlobal("fetch", vi.fn()); });
afterEach(() => { cleanup(); localStorage.clear(); window.history.replaceState({}, "", "/exams"); vi.unstubAllGlobals(); });

describe("editable local result lookup list", () => {
  it("focuses the history heading after arriving from the capacity notice's fragment link", () => {
    window.history.replaceState({}, "", "/exams#demo-history-title");
    show([first]);
    expect(document.activeElement).toBe(screen.getByRole("heading", { name: "최근 제출 기록" }));
    expect(fetch).not.toHaveBeenCalled();
  });
  it("handles a same-page history fragment and removes the focus listener on unmount", () => {
    const removed = vi.spyOn(window, "removeEventListener");
    const view = show([]);
    window.history.replaceState({}, "", "/exams#demo-history-title");
    fireEvent(window, new HashChangeEvent("hashchange"));
    expect(document.activeElement).toBe(screen.getByRole("heading", { name: "최근 제출 기록" }));
    view.unmount();
    expect(removed).toHaveBeenCalledWith("hashchange", expect.any(Function));
    fireEvent(window, new HashChangeEvent("hashchange"));
    expect(fetch).not.toHaveBeenCalled();
  });
  it("explains the empty state and server expiry boundary", () => {
    show([]);
    expect(screen.getByText("아직 제출한 데모 기록이 없습니다.")).toBeTruthy();
    expect(screen.getByText(/시도 생성 후 30분/)).toBeTruthy();
    expect(screen.queryAllByRole("link")).toHaveLength(0);
  });
  it("offers exam and quiz lookups in stored order without trusting scores or fetching any result", () => {
    show([second, first]);
    const links = screen.getAllByRole("link");
    expect(links.map(link => link.getAttribute("href"))).toEqual([second, first].map(record => `/exams/results/${record.attemptId}`));
    expect(screen.getByRole("heading", { name: "쪽지시험 · 문제 5" })).toBeTruthy();
    expect(screen.queryByText(/8개 정답|1개 정답/)).toBeNull();
    expect(fetch).not.toHaveBeenCalled();
  });
  it("excludes malformed local routes/dates, unknown manifests and duplicate attempts", () => {
    show([first, first, ...["//outside.test", "../../quiz", "javascript:alert(1)", "x?lang=en", "<script>"].map(attemptId => ({ ...first, attemptId })),
      { ...second, submittedAt: "not-a-date" }, { ...second, assessmentId: "unverified-assessment" }]);
    expect(screen.getAllByRole("link")).toHaveLength(1);
    expect(screen.getByRole("link").getAttribute("href")).toBe(`/exams/results/${first.attemptId}`);
  });
  it("excludes quizzes outside the validated canonical question set", () => {
    show([second], []);
    expect(screen.queryAllByRole("link")).toHaveLength(0);
  });
});
