import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { DemoResultReview } from "@/components/demo-result";
import { createDemoAttemptStore } from "@/lib/server/demo-attempt-store";

const owner = "result-navigation-browser";
function submitted(assessmentId: string) {
  const store = createDemoAttemptStore();
  const attempt = store.create(assessmentId, owner);
  return store.submit(attempt.attemptId, owner, {
    assessmentId, answers: attempt.items.map(item => ({ itemId: item.itemId, choice: null })),
  });
}
beforeEach(() => { localStorage.clear(); vi.stubGlobal("fetch", vi.fn()); });
afterEach(() => { cleanup(); localStorage.clear(); vi.unstubAllGlobals(); });

describe("server result navigation", () => {
  it("hides the previous result immediately while a different attempt is loading, including a failed lookup", async () => {
    const first = submitted("demo-access");
    let resolve!: (response: Response) => void;
    vi.mocked(fetch).mockResolvedValueOnce(Response.json(first))
      .mockImplementationOnce(() => new Promise(done => { resolve = done; }));
    const view = render(<DemoResultReview attemptId={first.attemptId}/>);
    await screen.findByRole("heading", { name: "연습을 마쳤어요" });
    view.rerender(<DemoResultReview attemptId="unavailable-attempt"/>);
    expect(screen.queryByRole("heading", { name: "연습을 마쳤어요" })).toBeNull();
    expect(screen.queryByText(first.items[0].explanation)).toBeNull();
    await act(async () => { resolve(Response.json({}, { status: 404 })); });
    expect((await screen.findByRole("alert")).textContent).toContain("찾을 수 없습니다");
    expect(screen.queryByRole("navigation", { name: "제출 문항 검토" })).toBeNull();
  });
  it("resets the question index when moving from an eight-item exam to a one-item quiz", async () => {
    const exam = submitted("demo-access"), quiz = submitted("quiz-q-5");
    vi.mocked(fetch).mockResolvedValueOnce(Response.json(exam)).mockResolvedValueOnce(Response.json(quiz));
    const view = render(<DemoResultReview attemptId={exam.attemptId}/>);
    await screen.findByRole("heading", { name: "연습을 마쳤어요" });
    fireEvent.click(screen.getByRole("button", { name: "8번 문항 검토 · 미응답" }));
    expect(screen.getByText("문제 8 / 8 · 미응답")).toBeTruthy();
    view.rerender(<DemoResultReview attemptId={quiz.attemptId}/>);
    expect(await screen.findByText("문제 1 / 1 · 미응답")).toBeTruthy();
    expect(screen.getByRole("heading", { name: quiz.items[0].prompt })).toBeTruthy();
  });
  it("ignores a late response for the previous attempt after navigation", async () => {
    const first = submitted("demo-access"), second = submitted("quiz-q-5");
    let resolve!: (response: Response) => void;
    vi.mocked(fetch).mockImplementationOnce(() => new Promise(done => { resolve = done; }))
      .mockResolvedValueOnce(Response.json(second));
    const view = render(<DemoResultReview attemptId={first.attemptId}/>);
    view.rerender(<DemoResultReview attemptId={second.attemptId}/>);
    await screen.findByRole("heading", { name: second.items[0].prompt });
    await act(async () => { resolve(Response.json(first)); });
    expect(screen.queryByText(first.title)).toBeNull();
    expect(JSON.parse(localStorage.getItem("security-learning-state")!).demoHistory.map((item: { attemptId: string }) => item.attemptId)).toEqual([second.attemptId]);
  });
  it.each([404, 503])("does not use editable local history when the server returns %i", async status => {
    const result = submitted("demo-access");
    const local = { completed: [], wrong: [], reviewed: [], demoHistory: [{ ...result, correct: 8 }] };
    localStorage.setItem("security-learning-state", JSON.stringify(local));
    vi.mocked(fetch).mockResolvedValueOnce(Response.json({}, { status }));
    render(<DemoResultReview attemptId={result.attemptId}/>);
    await screen.findByRole("alert");
    expect(screen.queryByRole("heading", { name: "연습을 마쳤어요" })).toBeNull();
    expect(screen.queryByText(result.items[0].explanation)).toBeNull();
    expect(localStorage.getItem("security-learning-state")).toBe(JSON.stringify(local));
    expect(fetch).toHaveBeenCalledTimes(1);
  });
});
