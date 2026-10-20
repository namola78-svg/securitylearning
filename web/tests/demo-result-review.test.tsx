import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { DemoResultReview } from "@/components/demo-result";
import { createDemoAttemptStore } from "@/lib/server/demo-attempt-store";
import type { DemoResult } from "@/lib/demo-assessment";
import { readReviewPosition, rememberReviewPosition } from "@/lib/demo-review-position";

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
beforeEach(() => { localStorage.clear(); sessionStorage.clear(); vi.stubGlobal("fetch", vi.fn()); });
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

describe("continuing owned result review", () => {
  it("bounds tab review preferences to twenty results and stores no grading fields", () => {
    const result = grade();
    for (let i = 0; i < 21; i++) rememberReviewPosition({ ...result, attemptId: `result-${i}` }, "incorrect", "item-6");
    const saved = JSON.parse(sessionStorage.getItem("securitylearning-demo-review-v1")!);
    expect(saved).toHaveLength(20);
    expect(saved.every((item: object) => Object.keys(item).sort().join(",") === "attemptId,filter,itemId")).toBe(true);
    expect(readReviewPosition({ ...result, attemptId: "result-0" })).toEqual({ filter: "all", index: 0 });
    expect(readReviewPosition({ ...result, attemptId: "result-20" })).toEqual({ filter: "incorrect", index: 1 });
    expect(fetch).not.toHaveBeenCalled(); expect(localStorage.getItem("security-learning-state")).toBeNull();
  });
  it("restores a repeated occurrence and its incorrect filter after a fresh owned lookup", async () => {
    const result = grade(); const view = await review(result);
    fireEvent.click(screen.getByRole("button", { name: "오답 2문항" }));
    fireEvent.click(screen.getByRole("button", { name: "다음 문항" }));
    const learning = localStorage.getItem("security-learning-state");
    view.unmount(); await review(result);
    expect(screen.getByText("문제 6 / 8 · 오답")).toBeTruthy();
    expect(screen.getByRole("button", { name: "오답 2문항" }).getAttribute("aria-pressed")).toBe("true");
    expect(screen.getByText(/모든 사용자에게 동일한 관리자 권한을 부여한다 · 선택한 답/)).toBeTruthy();
    expect(fetch).toHaveBeenCalledTimes(2); expect(localStorage.getItem("security-learning-state")).toBe(learning);
  });
  it("keeps separate cursors for separate owned results and restores an empty filter safely", async () => {
    const first = grade(), second = grade("quiz-q-1", [1]);
    let view = await review(first);
    fireEvent.click(screen.getByRole("button", { name: "8번 문항 검토 · 미응답" }));
    view.unmount(); view = await review(second);
    fireEvent.click(screen.getByRole("button", { name: "오답 0문항" }));
    view.unmount(); view = await review(first);
    expect(screen.getByText("문제 8 / 8 · 미응답")).toBeTruthy();
    view.unmount(); await review(second);
    expect(screen.getByText("오답 문항이 없습니다.")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "전체 문항 보기" }));
    expect(screen.getByText("문제 1 / 1 · 정답")).toBeTruthy();
  });
  it.each([
    { filter: "correct", itemId: "item-6" },
    { filter: "incorrect", itemId: "item-1" },
    { filter: "all", itemId: "https://attacker.example" },
  ])("ignores invalid or filter-mismatched local review data %j", async position => {
    const result = grade();
    sessionStorage.setItem("securitylearning-demo-review-v1", JSON.stringify([{ attemptId: result.attemptId, ...position, correct: 8, explanation: "forged" }]));
    await review(result);
    expect(screen.getByText("문제 1 / 8 · 정답")).toBeTruthy();
    expect(screen.getByRole("button", { name: "전체 8문항" }).getAttribute("aria-pressed")).toBe("true");
    expect(screen.queryByText("forged")).toBeNull();
    expect(screen.getByText(/8문항 중 1개 정답/)).toBeTruthy();
  });
  it.each([404, 503])("does not apply a saved review cursor or result when the server returns %i", async status => {
    const result = grade();
    sessionStorage.setItem("securitylearning-demo-review-v1", JSON.stringify([{ attemptId: result.attemptId, filter: "incorrect", itemId: "item-6" }]));
    let resolve!: (response: Response) => void;
    vi.mocked(fetch).mockImplementationOnce(() => new Promise(done => { resolve = done; }));
    render(<DemoResultReview attemptId={result.attemptId} canonicalQuestionIds={canonicalQuestionIds}/>);
    expect(screen.queryByRole("navigation", { name: "제출 문항 검토" })).toBeNull();
    await act(async () => { resolve(Response.json({}, { status })); });
    await screen.findByRole("alert");
    expect(screen.queryByRole("group", { name: "검토할 문항 유형" })).toBeNull();
    expect(screen.queryByText(result.items[5].explanation)).toBeNull();
    expect(localStorage.getItem("security-learning-state")).toBeNull();
  });
  it("keeps review controls usable when sessionStorage is unavailable", async () => {
    const get = Storage.prototype.getItem, set = Storage.prototype.setItem;
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(function(this: Storage, key) {
      if (this === sessionStorage) throw new Error("denied"); return get.call(this, key);
    });
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(function(this: Storage, key, value) {
      if (this === sessionStorage) throw new Error("denied"); return set.call(this, key, value);
    });
    await review(grade());
    fireEvent.click(screen.getByRole("button", { name: "오답 2문항" }));
    fireEvent.click(screen.getByRole("button", { name: "다음 문항" }));
    expect(screen.getByText("문제 6 / 8 · 오답")).toBeTruthy(); expect(fetch).toHaveBeenCalledOnce();
  });
});
