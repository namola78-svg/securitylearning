import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { QuizSession } from "@/components/demo-quiz";
import { WrongAnswersPanel } from "@/components/wrong-answers-panel";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";
import { createDemoAttemptStore } from "@/lib/server/demo-attempt-store";

function data() {
  const value = loadCanonicalUiData();
  if (value.status !== "ready") throw new Error("Synthetic canonical fixture unavailable");
  return value;
}
function notes(wrong: string[], questionIds = data().questions.map(question => question.id)) {
  localStorage.setItem("security-learning-state", JSON.stringify({ completed: [], wrong, reviewed: [] }));
  return render(<WrongAnswersPanel canonicalConceptIdsByRoute={Object.fromEntries(data().concepts.map(concept => [concept.routeId, concept.canonicalId]))} canonicalQuestionIds={questionIds}/>);
}
afterEach(() => { cleanup(); localStorage.clear(); vi.unstubAllGlobals(); });

describe("targeted synthetic quiz retries", () => {
  it("links a wrong concept to its validated quiz question", () => {
    notes(["relational-data-model"]);
    const retry = screen.getByRole("link", { name: "다시 풀기" });
    expect(retry.getAttribute("href")).toBe("/quiz?question=q-5");
    expect(retry.getAttribute("data-canonical-question")).toBe("question:demo.q-5");
  });
  it("offers concept review when the concept has no synthetic quiz question", () => {
    notes(["role-access"]);
    expect(screen.queryByRole("link", { name: "다시 풀기" })).toBeNull();
    expect(screen.getByRole("link", { name: "개념 복습" }).getAttribute("href")).toBe("/concepts/role-access");
  });
  it("does not offer a retry for a question outside the validated canonical question set", () => {
    notes(["relational-data-model"], []);
    expect(screen.queryByRole("link", { name: "다시 풀기" })).toBeNull();
    expect(screen.getByRole("link", { name: "개념 복습" }).getAttribute("href")).toBe("/concepts/relational-data-model");
  });
  it("opens the requested question and clears only its wrong concept after actual server grading", async () => {
    localStorage.setItem("security-learning-state", JSON.stringify({ completed: [], wrong: ["relational-data-model", "least-privilege"], reviewed: [] }));
    const store = createDemoAttemptStore();
    const fetchMock = vi.fn(async (_url: string, options: RequestInit) => {
      const body = JSON.parse(options.body as string);
      if (body.assessmentId && !body.answers) return Response.json(store.create(body.assessmentId, "retry-browser"));
      const attemptId = _url.split("/").at(-2)!;
      return Response.json(store.submit(attemptId, "retry-browser", body));
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<QuizSession canonicalQuestions={data().questions} initialQuestionId="q-5"/>);
    expect(screen.getByText("문제 5 / 5")).toBeTruthy();
    fireEvent.click(screen.getByRole("radio", { name: /기본 키/ }));
    fireEvent.click(screen.getByRole("button", { name: "답안 제출" }));
    await screen.findByRole("status");
    await waitFor(() => expect(JSON.parse(localStorage.getItem("security-learning-state")!).wrong).toEqual(["least-privilege"]));
    expect(JSON.parse(fetchMock.mock.calls[0][1].body as string)).toEqual({ assessmentId: "quiz-q-5" });
    expect(JSON.parse(fetchMock.mock.calls[1][1].body as string).answers).toEqual([{ itemId: "item-1", choice: 0 }]);
    expect(screen.getByRole("status").textContent).toContain("정답이에요");
  });
});
