import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import { DemoHistoryList } from "@/components/demo-history";

const first = { attemptId: "10000000-0000-4000-8000-000000000001", assessmentId: "demo-access", submittedAt: "2026-10-19T13:00:00.000Z", correct: 8, total: 8 };
const second = { ...first, attemptId: "10000000-0000-4000-8000-000000000002", assessmentId: "quiz-q-5", correct: 1, total: 1 };
function show(records: unknown[], canonicalQuestionIds = ["question:demo.q-5"]) {
  localStorage.setItem("security-learning-state", JSON.stringify({ completed: [], wrong: [], reviewed: [], demoHistory: records }));
  return render(<DemoHistoryList canonicalQuestionIds={canonicalQuestionIds}/>);
}
beforeEach(() => { localStorage.clear(); vi.stubGlobal("fetch", vi.fn()); });
afterEach(() => { cleanup(); localStorage.clear(); vi.unstubAllGlobals(); });

describe("editable local result lookup list", () => {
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
