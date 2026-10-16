import { afterEach, describe, expect, it } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { ExamSession, FlashcardSession, QuizSession, ReviewAction } from "@/components/learning-actions";
import { OntologyExplorer } from "@/components/ontology-explorer";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";
import { conceptsForCourse, listCourses } from "@/lib/data";

afterEach(() => {
  cleanup();
  localStorage.clear();
});

function canonicalQuestions() {
  const data = loadCanonicalUiData();
  if (data.status !== "ready") throw new Error("Canonical DEMO data should validate.");
  return data.questions;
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
    fireEvent.click(screen.getByRole("button", { name: "정답 보기" }));
    expect(screen.getByText(/업무 수행에 필요한 최소한의 권한/)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "다시 복습" }));
    expect(JSON.parse(localStorage.getItem("security-learning-state") ?? "{}").wrong).toContain("least-privilege");
    expect(screen.getByText("카드 2 / 5")).toBeTruthy();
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

  it("shows the demo exam result after submission", () => {
    render(<ExamSession canonicalQuestions={canonicalQuestions()} />);
    fireEvent.click(screen.getByRole("button", { name: /보안 기초 점검/ }));
    fireEvent.click(screen.getByRole("button", { name: "데모 시작" }));
    fireEvent.click(screen.getByRole("button", { name: "시험 제출" }));
    expect(screen.getByRole("heading", { name: "연습을 마쳤어요" })).toBeTruthy();
  });
});
