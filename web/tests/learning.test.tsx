import { afterEach, describe, expect, it } from "vitest";
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { ExamSession, FlashcardSession, QuizSession, resolveDemoExamQuestions, ReviewAction } from "@/components/learning-actions";
import { OntologyExplorer } from "@/components/ontology-explorer";
import { ReviewPanel } from "@/components/review-panel";
import { WrongAnswersPanel } from "@/components/wrong-answers-panel";
import { ReviewCountBadge } from "@/components/review-count-badge";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";
import { conceptsForCourse, listConcepts, listCourses } from "@/lib/data";

afterEach(() => {
  cleanup();
  localStorage.clear();
  window.history.replaceState(null, "", "/");
});

function canonicalQuestions() {
  const data = loadCanonicalUiData();
  if (data.status !== "ready") throw new Error("Canonical DEMO data should validate.");
  return data.questions;
}

function canonicalConceptIdsByRoute() {
  const data = loadCanonicalUiData();
  if (data.status !== "ready") throw new Error("Canonical DEMO data should validate.");
  return Object.fromEntries(data.concepts.map(({ routeId, canonicalId }) => [routeId, canonicalId]));
}

describe("learning interactions", () => {
  it("provides synthetic lesson data for each of the seven programmes", () => {
    const courses = listCourses();
    expect(courses).toHaveLength(7);
    for (const course of courses) expect(conceptsForCourse(course.id).length).toBeGreaterThan(0);
  });

  it("grades a synthetic quiz answer and stores a wrong concept for review", () => {
    render(<QuizSession canonicalQuestions={canonicalQuestions()} />);
    fireEvent.click(screen.getByLabelText(/모든 사용자에게 동일한 관리자 권한/));
    fireEvent.click(screen.getByRole("button", { name: "답안 제출" }));
    expect(screen.getByRole("status").textContent).toContain("다시 살펴볼까요");
    expect(JSON.parse(localStorage.getItem("security-learning-state") ?? "{}").wrong).toContain("least-privilege");
    expect(screen.getByRole("link", { name: "관련 개념 보기" }).getAttribute("href")).toBe("/concepts/least-privilege");
  });

  it("confirms a correct quiz response with its explanation", () => {
    render(<QuizSession canonicalQuestions={canonicalQuestions()} />);
    fireEvent.click(screen.getByLabelText(/업무 수행에 필요한 최소 수준의 권한만 부여/));
    fireEvent.click(screen.getByRole("button", { name: "답안 제출" }));
    expect(screen.getByRole("status").textContent).toContain("정답이에요");
  });

  it("flips a card and records the learner's review decision", () => {
    render(<FlashcardSession />);
    fireEvent.click(screen.getByRole("button", { name: "플래시카드 뒤집기" }));
    expect(screen.getByRole("button", { name: "플래시카드 뒤집기" }).getAttribute("aria-pressed")).toBe("true");
    expect(screen.getByText(/업무 수행에 필요한 최소한의 권한/)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "다시 복습" }));
    expect(JSON.parse(localStorage.getItem("security-learning-state") ?? "{}").wrong).toContain("least-privilege");
    expect(screen.getByText("카드 2 / 5")).toBeTruthy();
  });

  it("navigates flashcards in both directions, resets the flip, and stops at both ends", () => {
    render(<FlashcardSession />);
    const previous = screen.getByRole("button", { name: "이전 카드" });
    const next = screen.getByRole("button", { name: "다음 카드" });
    expect(previous.hasAttribute("disabled")).toBe(true);
    expect(next.hasAttribute("disabled")).toBe(false);
    fireEvent.click(screen.getByRole("button", { name: "플래시카드 뒤집기" }));
    expect(screen.getByRole("button", { name: "플래시카드 뒤집기" }).getAttribute("aria-pressed")).toBe("true");
    fireEvent.click(next);
    expect(screen.getByText("카드 2 / 5")).toBeTruthy();
    expect(screen.getByRole("button", { name: "플래시카드 뒤집기" }).getAttribute("aria-pressed")).toBe("false");
    expect(screen.getByText("식별과 인증의 차이는 무엇인가요?")).toBeTruthy();
    fireEvent.click(previous);
    expect(screen.getByText("카드 1 / 5")).toBeTruthy();
    expect(screen.getByText("최소 권한 원칙이란 무엇인가요?")).toBeTruthy();
    for (let index = 0; index < 4; index += 1) fireEvent.click(next);
    expect(screen.getByText("카드 5 / 5")).toBeTruthy();
    expect(next.hasAttribute("disabled")).toBe(true);
  });

  it("syncs the selected card with the URL, restores browser history, and does not write learning state", () => {
    const existingState = JSON.stringify({ completed: ["q-1"], wrong: ["least-privilege"], reviewed: ["identity-authentication"] });
    localStorage.setItem("security-learning-state", existingState);
    render(<FlashcardSession />);
    fireEvent.click(screen.getByRole("button", { name: "다음 카드" }));
    expect(new URL(window.location.href).searchParams.get("card")).toBe("fc-2");
    expect(screen.getByText("식별과 인증의 차이는 무엇인가요?")).toBeTruthy();
    expect(localStorage.getItem("security-learning-state")).toBe(existingState);

    act(() => {
      window.history.pushState(null, "", "/flashcards?card=fc-1");
      window.dispatchEvent(new PopStateEvent("popstate"));
    });
    expect(screen.getByText("최소 권한 원칙이란 무엇인가요?")).toBeTruthy();
    expect(localStorage.getItem("security-learning-state")).toBe(existingState);
  });

  it("records a flashcard decision once at the last card without wrapping", () => {
    render(<FlashcardSession />);
    const next = screen.getByRole("button", { name: "다음 카드" });
    for (let index = 0; index < 4; index += 1) fireEvent.click(next);
    fireEvent.click(screen.getByRole("button", { name: "플래시카드 뒤집기" }));
    fireEvent.click(screen.getByRole("button", { name: "알고 있어요" }));
    expect(screen.getByText("카드 5 / 5")).toBeTruthy();
    expect(next.hasAttribute("disabled")).toBe(true);
    fireEvent.click(screen.getByRole("button", { name: "플래시카드 뒤집기" }));
    fireEvent.click(screen.getByRole("button", { name: "알고 있어요" }));
    const state = JSON.parse(localStorage.getItem("security-learning-state") ?? "{}");
    expect(state.reviewed.filter((id: string) => id === "relational-data-model")).toHaveLength(1);
  });

  it("preserves quiz selections and submitted feedback while navigating, without duplicate records", () => {
    render(<QuizSession canonicalQuestions={canonicalQuestions()} />);
    const firstQuestion = screen.getByRole("button", { name: "1번 문제, 이번 세션 미제출" });
    expect(firstQuestion.getAttribute("aria-current")).toBe("step");
    fireEvent.click(screen.getByLabelText(/모든 사용자에게 동일한 관리자 권한/));
    fireEvent.click(screen.getByRole("button", { name: "2번 문제, 이번 세션 미제출" }));
    expect(screen.getByText("문제 2 / 5")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "1번 문제, 이번 세션 미제출" }));
    expect((screen.getByLabelText(/모든 사용자에게 동일한 관리자 권한/) as HTMLInputElement).checked).toBe(true);
    fireEvent.click(screen.getByRole("button", { name: "답안 제출" }));
    expect(screen.getByRole("status").textContent).toContain("다시 살펴볼까요");
    expect(screen.getByRole("button", { name: "1번 문제, 이번 세션 제출 완료" }).getAttribute("aria-current")).toBe("step");
    fireEvent.click(screen.getByRole("button", { name: "2번 문제, 이번 세션 미제출" }));
    fireEvent.click(screen.getByRole("button", { name: "1번 문제, 이번 세션 제출 완료" }));
    expect(screen.getByRole("status").textContent).toContain("다시 살펴볼까요");
    const state = JSON.parse(localStorage.getItem("security-learning-state") ?? "{}");
    expect(state.completed.filter((id: string) => id === "q-1")).toHaveLength(1);
    expect(state.wrong.filter((id: string) => id === "least-privilege")).toHaveLength(1);
  });

  it("updates the selected ontology concept and exposes its lesson route", () => {
    const data = loadCanonicalUiData();
    if (data.status !== "ready") throw new Error("Canonical DEMO data should validate.");
    render(<OntologyExplorer data={data} />);
    fireEvent.click(screen.getAllByRole("button", { name: /직무 분리/ })[0]);
    expect(screen.getByRole("heading", { name: "직무 분리" })).toBeTruthy();
    expect(screen.getByRole("link", { name: /상세 학습으로 이동/ }).getAttribute("href")).toBe("/concepts/separation-duties");
  });

  it("stores a changed review status on the learner state", () => {
    render(<ReviewAction conceptId="least-privilege" />);
    fireEvent.click(screen.getByRole("button", { name: "복습 완료로 표시" }));
    expect(JSON.parse(localStorage.getItem("security-learning-state") ?? "{}").reviewed).toContain("least-privilege");
    expect(screen.getByRole("button", { name: "오늘 복습 완료" })).toBeTruthy();
  });

  it("shows the full canonical review queue and filters all, due, and completed items", () => {
    localStorage.setItem("security-learning-state", JSON.stringify({ completed: [], wrong: ["least-privilege"], reviewed: ["identity-authentication"] }));
    render(<ReviewPanel canonicalConceptIdsByRoute={canonicalConceptIdsByRoute()} />);
    expect(screen.getByText(/전체 9개 · 복습 필요 8개 · 복습 완료 1개/)).toBeTruthy();
    expect(document.querySelectorAll(".review-concept[data-review-state='due']")).toHaveLength(8);
    expect(screen.getByRole("button", { name: "복습 필요 개념 필터" }).getAttribute("aria-pressed")).toBe("true");
    expect(document.querySelector(".review-concept")?.getAttribute("data-canonical-concept")).toBe("concept:demo.least_privilege");
    fireEvent.click(screen.getByRole("button", { name: "전체 개념 필터" }));
    expect(document.querySelectorAll(".review-concept")).toHaveLength(listConcepts().length);
    fireEvent.click(screen.getByRole("button", { name: "복습 완료 개념 필터" }));
    expect(document.querySelectorAll(".review-concept[data-review-state='completed']")).toHaveLength(1);
    fireEvent.click(screen.getByRole("button", { name: "복습 필요 개념 필터" }));
    expect(document.querySelectorAll(".review-concept[data-review-state='due']")).toHaveLength(8);
  });

  it("marks review complete using the existing reviewed state and retains wrong records", () => {
    const wrongBefore = ["least-privilege", "least-privilege"];
    localStorage.setItem("security-learning-state", JSON.stringify({ completed: ["q-1"], wrong: wrongBefore, reviewed: [] }));
    render(<ReviewPanel canonicalConceptIdsByRoute={canonicalConceptIdsByRoute()} />);
    fireEvent.click(screen.getByRole("button", { name: "최소 권한 원칙 복습 완료로 표시" }));
    const saved = JSON.parse(localStorage.getItem("security-learning-state") ?? "{}");
    expect(saved.reviewed).toEqual(["least-privilege"]);
    expect(saved.wrong).toEqual(wrongBefore);
    expect(screen.getByRole("status").textContent).toContain("저장된 오답 목록은 유지됩니다");
    expect(document.querySelectorAll(".review-concept[data-review-state='due']")).toHaveLength(listConcepts().length - 1);
    fireEvent.click(screen.getByRole("button", { name: "복습 완료 개념 필터" }));
    expect(screen.getByText("복습 완료", { selector: ".review-complete-label" }).getAttribute("aria-label")).toBe("최소 권한 원칙 복습 완료");
  });

  it("deduplicates saved wrong concepts for display without mutating stored records", () => {
    const duplicateWrongIds = ["least-privilege", "least-privilege", "role-access", "unknown-concept"];
    localStorage.setItem("security-learning-state", JSON.stringify({ completed: [], wrong: duplicateWrongIds, reviewed: ["least-privilege"] }));
    render(<WrongAnswersPanel canonicalConceptIdsByRoute={canonicalConceptIdsByRoute()} />);
    expect(document.querySelectorAll(".wrong-card")).toHaveLength(2);
    expect(screen.getByText("중복 제외 2개")).toBeTruthy();
    expect(screen.getByText(/현재 복습 상태: 완료/)).toBeTruthy();
    expect(JSON.parse(localStorage.getItem("security-learning-state") ?? "{}").wrong).toEqual(duplicateWrongIds);
  });

  it("shows no sidebar review count before canonical data is ready and the real count afterward", () => {
    localStorage.setItem("security-learning-state", JSON.stringify({ completed: [], wrong: [], reviewed: listConcepts().slice(0, 7).map(({ id }) => id) }));
    const { rerender } = render(<ReviewCountBadge canonicalConceptIdsByRoute={null} />);
    expect(document.querySelector(".nav-count")).toBeNull();
    rerender(<ReviewCountBadge canonicalConceptIdsByRoute={canonicalConceptIdsByRoute()} />);
    expect(document.querySelector(".nav-count")?.textContent).toBe("2");
    expect(document.querySelector(".nav-count")?.getAttribute("aria-label")).toBe("2개 복습 필요");
  });

  it("shows a clear empty state when no saved wrong concepts exist", () => {
    render(<WrongAnswersPanel canonicalConceptIdsByRoute={canonicalConceptIdsByRoute()} />);
    expect(screen.getByText("저장된 오답이 없습니다")).toBeTruthy();
    expect(document.querySelectorAll(".wrong-card")).toHaveLength(0);
  });

  it("shows the demo exam result after submission", () => {
    render(<ExamSession canonicalQuestions={canonicalQuestions()} />);
    expect(document.querySelectorAll(".exam-choice small")).toHaveLength(2);
    expect(Array.from(document.querySelectorAll(".exam-choice small")).every((node) => node.textContent?.includes("검증된 합성 문항 5개"))).toBe(true);
    expect(screen.getByText(/두 선택지는 동일한 검증된 합성 문항 5개를 사용합니다\. 제한 시간만 다르며/)).toBeTruthy();
    expect(screen.getByRole("button", { name: /종합 데모 모의고사/ })).toBeTruthy();
    expect(screen.getByRole("button", { name: /5문항 반복 연습/ })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: /종합 데모 모의고사/ }));
    expect(screen.getByRole("heading", { name: "종합 데모 모의고사" })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "데모 모의고사 시작" }));
    fireEvent.click(screen.getByRole("button", { name: "데모 모의고사 제출" }));
    expect(screen.getByRole("heading", { name: "데모 모의고사를 마쳤어요" })).toBeTruthy();
    expect(screen.getByText(/DEMO RESULT · SYNTHETIC ANSWER KEY/)).toBeTruthy();
  });

  it("limits mock exam choices to the provided canonical question count and does not wrap", () => {
    const questions = canonicalQuestions();
    const result = resolveDemoExamQuestions(questions.slice(0, 2));
    expect(result.status).toBe("ready");
    if (result.status !== "ready") return;
    expect(result.questions).toHaveLength(2);
    expect(new Set(result.questions.map(({ canonical }) => canonical.id)).size).toBe(2);
    render(<ExamSession canonicalQuestions={questions.slice(0, 2)} />);
    expect(document.querySelectorAll(".exam-choice small")).toHaveLength(2);
    expect(Array.from(document.querySelectorAll(".exam-choice small")).every((node) => node.textContent?.includes("검증된 합성 문항 2개"))).toBe(true);
    expect(screen.getByText(/두 선택지는 동일한 검증된 합성 문항 2개를 사용합니다\. 제한 시간만 다르며/)).toBeTruthy();
    expect(screen.getByRole("button", { name: /2문항 반복 연습/ })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: /종합 데모 모의고사/ }));
    fireEvent.click(screen.getByRole("button", { name: "데모 모의고사 시작" }));
    expect(screen.getByText("문제 1 / 2")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "다음 문제" }));
    expect(screen.getByText("문제 2 / 2")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "다음 문제" })).toBeNull();
    expect(screen.getAllByRole("button", { name: /번 문제, (답변 완료|미응답)/ })).toHaveLength(2);
  });

  it("fails closed for duplicate or empty canonical exam question sets", () => {
    const questions = canonicalQuestions();
    const duplicate = resolveDemoExamQuestions([questions[0], questions[0]]);
    expect(duplicate.status).toBe("unavailable");
    const empty = resolveDemoExamQuestions([]);
    expect(empty.status).toBe("unavailable");
    render(<ExamSession canonicalQuestions={[]} />);
    expect(screen.getByRole("alert").textContent).toContain("모의고사를 시작할 수 없습니다");
  });

  it("joins reordered canonical quiz questions to fixtures by canonical ID", () => {
    const reordered = [...canonicalQuestions()].reverse();
    const result = resolveDemoExamQuestions(reordered);
    expect(result.status).toBe("ready");
    if (result.status !== "ready") return;
    expect(result.questions.map(({ canonical, answerFixture }) => [canonical.id, answerFixture.id])).toEqual(
      reordered.map(({ id }) => [id, id.replace("question:demo.", "")]),
    );

    render(<QuizSession canonicalQuestions={reordered} />);
    expect(screen.getByText("관계형 데이터 모델에서 각 행을 고유하게 식별하는 데 주로 사용하는 것은 무엇인가요?")).toBeTruthy();
    fireEvent.click(screen.getByLabelText(/기본 키/));
    fireEvent.click(screen.getByRole("button", { name: "답안 제출" }));
    expect(screen.getByRole("status").textContent).toContain("정답이에요");
    expect(JSON.parse(localStorage.getItem("security-learning-state") ?? "{}").completed).toContain("q-5");
  });

  it("rejects canonical fixtures whose prompt or concept binding differs despite a matching ID", () => {
    const [question] = canonicalQuestions();
    expect(resolveDemoExamQuestions([{ ...question, prompt: `${question.prompt} 변경됨` }]).status).toBe("unavailable");
    expect(resolveDemoExamQuestions([{ ...question, conceptIds: ["concept:demo.relational_data_model"] }]).status).toBe("unavailable");
    expect(resolveDemoExamQuestions([{ ...question, choices: [...question.choices].reverse() }]).status).toBe("unavailable");
  });

  it("scores unique answered canonical IDs against synthetic answer fixtures only", () => {
    const questions = canonicalQuestions().slice(0, 2);
    render(<ExamSession canonicalQuestions={questions} />);
    fireEvent.click(screen.getByRole("button", { name: /종합 데모 모의고사/ }));
    fireEvent.click(screen.getByRole("button", { name: "데모 모의고사 시작" }));
    fireEvent.click(screen.getByRole("radio", { name: /모든 사용자에게 동일한 관리자 권한/ }));
    fireEvent.click(screen.getByRole("button", { name: "다음 문제" }));
    fireEvent.click(screen.getByRole("button", { name: "이전 문제" }));
    fireEvent.click(screen.getByRole("radio", { name: /업무 수행에 필요한 최소 수준의 권한만 부여/ }));
    fireEvent.click(screen.getByRole("button", { name: "다음 문제" }));
    const secondWrong = screen.getByRole("radio", { name: /인가/ });
    fireEvent.click(secondWrong);
    fireEvent.click(screen.getByRole("button", { name: "데모 모의고사 제출" }));
    expect(screen.getByText(/응답 2 \/ 2개 · 정답 1개/)).toBeTruthy();
  });

  it("keeps mock exam answers session-only and leaves accumulated learning history unchanged", () => {
    const preexisting = { reviewed: ["least-privilege"], wrong: ["role-access"], completed: ["q-2"] };
    localStorage.setItem("security-learning-state", JSON.stringify(preexisting));
    const originalSerializedState = localStorage.getItem("security-learning-state");
    const { unmount } = render(<ExamSession canonicalQuestions={canonicalQuestions()} />);
    fireEvent.click(screen.getByRole("button", { name: /종합 데모 모의고사/ }));
    fireEvent.click(screen.getByRole("button", { name: "데모 모의고사 시작" }));
    fireEvent.click(screen.getByRole("radio", { name: /업무 수행에 필요한 최소 수준의 권한만 부여/ }));
    unmount();
    expect(localStorage.getItem("security-learning-state")).toBe(originalSerializedState);
    render(<ExamSession canonicalQuestions={canonicalQuestions()} />);
    expect(screen.getByRole("button", { name: /종합 데모 모의고사/ })).toBeTruthy();
    expect(localStorage.getItem("security-learning-state")).toBe(originalSerializedState);
  });

  it("explains session-only quiz answers and the fixed flip control state", () => {
    render(<QuizSession canonicalQuestions={canonicalQuestions()} />);
    expect(screen.getByText(/현재 답변과 제출 상태는 이 세션에서만 유지됩니다/)).toBeTruthy();
    cleanup();
    render(<FlashcardSession />);
    const flip = screen.getByRole("button", { name: "카드 앞면·뒷면 전환" });
    expect(flip.getAttribute("aria-pressed")).toBe("false");
    fireEvent.click(flip);
    expect(screen.getByRole("button", { name: "카드 앞면·뒷면 전환" }).getAttribute("aria-pressed")).toBe("true");
    expect(screen.getByText("복습 결과만 이 기기에 저장")).toBeTruthy();
  });

  it("clears current quiz answers on remount while retaining completed learning history", () => {
    const questions = canonicalQuestions();
    const { unmount } = render(<QuizSession canonicalQuestions={questions} />);
    fireEvent.click(screen.getByLabelText(/모든 사용자에게 동일한 관리자 권한/));
    fireEvent.click(screen.getByRole("button", { name: "답안 제출" }));
    const savedHistory = JSON.parse(localStorage.getItem("security-learning-state") ?? "{}");
    unmount();
    render(<QuizSession canonicalQuestions={questions} />);
    expect((screen.getByLabelText(/모든 사용자에게 동일한 관리자 권한/) as HTMLInputElement).checked).toBe(false);
    expect(JSON.parse(localStorage.getItem("security-learning-state") ?? "{}")).toEqual(savedHistory);
    expect(screen.getByRole("button", { name: "1번 문제, 이번 세션 미제출" })).toBeTruthy();
  });
});
