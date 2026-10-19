import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { DemoResultReview } from "@/components/demo-result";
import { createDemoAttemptStore } from "@/lib/server/demo-attempt-store";
import type { DemoResult } from "@/lib/demo-assessment";

const canonicalQuestionIds = Array.from({ length: 5 }, (_, i) => `question:demo.q-${i + 1}`);
function grade(assessmentId = "demo-access", choices: (number | null)[] = [1, 0, null, null, null, 0, null, null]) {
  const store = createDemoAttemptStore();
  const attempt = store.create(assessmentId, "review-browser");
  return store.submit(attempt.attemptId, "review-browser", {
    assessmentId, answers: attempt.items.map((item, i) => ({ itemId: item.itemId, choice: choices[i] ?? null })),
  });
}
async function review(result: DemoResult, eligible = canonicalQuestionIds) {
  vi.mocked(fetch).mockResolvedValueOnce(Response.json(result));
  const view = render(<DemoResultReview attemptId={result.attemptId} canonicalQuestionIds={eligible}/>);
  await screen.findByRole("heading", { name: "연습을 마쳤어요" });
  return view;
}
beforeEach(() => { localStorage.clear(); vi.stubGlobal("fetch", vi.fn()); });
afterEach(() => { cleanup(); localStorage.clear(); vi.unstubAllGlobals(); });

describe("submitted result review filters", () => {
  it("keeps original item numbers and separate repeated-question occurrences in an incorrect-only list", async () => {
    await review(grade());
    const saved = localStorage.getItem("security-learning-state");
    fireEvent.click(screen.getByRole("button", { name: "오답 2문항" }));
    expect(screen.getByRole("button", { name: "오답 2문항" }).getAttribute("aria-pressed")).toBe("true");
    expect(screen.getByText("문제 2 / 8 · 오답")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "1번 문항 검토 · 정답" })).toBeNull();
    expect(screen.getByRole("button", { name: "이전 문항" })).toHaveProperty("disabled", true);
    fireEvent.click(screen.getByRole("button", { name: "다음 문항" }));
    expect(screen.getByText("문제 6 / 8 · 오답")).toBeTruthy();
    expect(screen.getByRole("button", { name: "다음 문항" })).toHaveProperty("disabled", true);
    fireEvent.click(screen.getByRole("button", { name: "이전 문항" }));
    expect(screen.getByText("문제 2 / 8 · 오답")).toBeTruthy();
    expect(localStorage.getItem("security-learning-state")).toBe(saved);
    expect(fetch).toHaveBeenCalledTimes(1);
  });
  it("resets the filtered index and preserves server-selected/null answers when switching filters", async () => {
    await review(grade());
    fireEvent.click(screen.getByRole("button", { name: "8번 문항 검토 · 미응답" }));
    fireEvent.click(screen.getByRole("button", { name: "미응답 5문항" }));
    expect(screen.getByText("문제 3 / 8 · 미응답")).toBeTruthy();
    expect(screen.getByText("선택한 답: 미응답")).toBeTruthy();
    expect(screen.getByRole("navigation", { name: "제출 문항 검토" }).querySelectorAll("button")).toHaveLength(5);
    fireEvent.click(screen.getByRole("button", { name: "전체 8문항" }));
    expect(screen.getByText("문제 1 / 8 · 정답")).toBeTruthy();
    expect(screen.getByText(/업무 수행에 필요한 최소 수준의 권한만 부여한다 · 선택한 답 · 정답/)).toBeTruthy();
  });
  it("shows a recoverable empty filter without an undefined item or misleading review controls", async () => {
    await review(grade("quiz-q-1", [1]));
    fireEvent.click(screen.getByRole("button", { name: "오답 0문항" }));
    expect(screen.getByText("오답 문항이 없습니다.")).toBeTruthy();
    expect(screen.queryByRole("navigation", { name: "제출 문항 검토" })).toBeNull();
    expect(screen.queryByRole("link", { name: "새 시도로 다시 풀기" })).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "전체 문항 보기" }));
    expect(screen.getByText("문제 1 / 1 · 정답")).toBeTruthy();
  });
  it("starts a different attempt with the full list and first item after a filtered result", async () => {
    const first = grade(), second = grade("quiz-q-5", [0]);
    const view = await review(first);
    fireEvent.click(screen.getByRole("button", { name: "미응답 5문항" }));
    vi.mocked(fetch).mockResolvedValueOnce(Response.json(second));
    view.rerender(<DemoResultReview attemptId={second.attemptId} canonicalQuestionIds={canonicalQuestionIds}/>);
    expect(await screen.findByText("문제 1 / 1 · 정답")).toBeTruthy();
    expect(screen.getByRole("button", { name: "전체 1문항" }).getAttribute("aria-pressed")).toBe("true");
  });
  it("links the current server item to an allowlisted fresh quiz without creating/submitting anything on review", async () => {
    await review(grade());
    fireEvent.click(screen.getByRole("button", { name: "오답 2문항" }));
    expect(screen.getByRole("link", { name: "새 시도로 다시 풀기" }).getAttribute("href")).toBe("/quiz?question=q-2");
    fireEvent.click(screen.getByRole("button", { name: "다음 문항" }));
    expect(screen.getByRole("link", { name: "새 시도로 다시 풀기" }).getAttribute("href")).toBe("/quiz?question=q-1");
    expect(fetch).toHaveBeenCalledTimes(1);
  });
  it.each(["unmapped", "identity-mismatch"])("omits a direct retry for an %s item", async condition => {
    const result = grade("quiz-q-1", [0]);
    if (condition === "identity-mismatch") result.items[0].conceptId = "identity-authentication";
    await review(result, condition === "unmapped" ? [] : canonicalQuestionIds);
    expect(screen.queryByRole("link", { name: "새 시도로 다시 풀기" })).toBeNull();
  });
  it("does not expose filters or retry links when the owned server lookup is rejected", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(Response.json({}, { status: 404 }));
    render(<DemoResultReview attemptId="missing" canonicalQuestionIds={canonicalQuestionIds}/>);
    await screen.findByRole("alert");
    expect(screen.queryByRole("group", { name: "검토할 문항 유형" })).toBeNull();
    expect(screen.queryByRole("link", { name: "새 시도로 다시 풀기" })).toBeNull();
  });
});
