import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { QuizSession } from "@/components/demo-quiz";
import { ExamSession } from "@/components/demo-exam";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";
import { createDemoAttemptStore } from "@/lib/server/demo-attempt-store";
import { newDemoCreation } from "@/lib/demo-creation";
import { startDemoAttempt } from "@/lib/demo-assessment-client";

const router = { push: vi.fn(), replace: vi.fn() };
vi.mock("next/navigation", () => ({ useRouter: () => router }));
const data = loadCanonicalUiData();
if (data.status !== "ready") throw new Error("synthetic fixture unavailable");
const questions = data.questions;
const searchHref = "/search?q=password&course=security-engineer";
const root = "/api/demo/assessments/attempts";

function backend(capacity = 1) {
  const store = createDemoAttemptStore({ capacity, perOwner: capacity });
  const creates: { key: string; id: string; assessmentId: string }[] = [];
  let lost = true;
  vi.stubGlobal("fetch", vi.fn(async (url, options) => {
    if (url === root) {
      const body = JSON.parse(options!.body as string);
      const key = new Headers(options!.headers).get("X-Demo-Creation-Token")!;
      const created = store.createRecoverable(body.assessmentId, "owner", "access", key);
      creates.push({ key, id: created.attempt.attemptId, assessmentId: body.assessmentId });
      if (lost) { lost = false; throw new TypeError("all creation response bytes lost after commit"); }
      return Response.json(created.attempt, { status: created.replayed ? 200 : 201 });
    }
    const id = String(url).split("/").at(-2)!;
    return Response.json(store.submit(id, "access", JSON.parse(options!.body as string)));
  }));
  return { store, creates };
}
beforeEach(() => { localStorage.clear(); sessionStorage.clear(); router.push.mockClear(); router.replace.mockClear(); });
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

describe("explicit creation recovery in the live learning UI", () => {
  it("reuses one creation after response loss, preserves the selected quiz answer/search and submits once", async () => {
    const { store, creates } = backend();
    render(<QuizSession canonicalQuestions={questions} initialQuestionId="q-2" searchHref={searchHref}/>);
    fireEvent.click(screen.getAllByRole("radio")[0]);fireEvent.click(screen.getByRole("button", { name: "답안 제출" }));
    await screen.findByRole("alert");
    expect(fetch).toHaveBeenCalledTimes(1); // No hidden mutation retry.
    expect(screen.getAllByRole("radio")[0]).toHaveProperty("checked", true);
    expect(screen.queryByRole("link", { name: "제출 결과 다시 확인" })).toBeNull();
    expect(localStorage.length).toBe(0);expect(sessionStorage.length).toBe(0);
    fireEvent.click(screen.getByRole("button", { name: "답안 제출" }));
    await screen.findByRole("status");
    expect(creates).toHaveLength(2);expect(creates[1]).toEqual(creates[0]);
    expect(creates[0].key).toMatch(/^[0-9a-f]{64}$/);
    expect(fetch).toHaveBeenCalledTimes(3);
    expect(store.get(creates[0].id, "access")).toHaveProperty("status", "submitted");
    expect(JSON.parse(localStorage.getItem("security-learning-state")!).demoHistory).toHaveLength(1);
    const resultUrl = new URL(screen.getByRole("link", { name: "제출 결과 보기" }).getAttribute("href")!, "https://demo.invalid");
    expect(resultUrl.searchParams.get("search")).toBe(searchHref);
    expect(document.body.innerHTML + localStorage.getItem("security-learning-state") + JSON.stringify(Object.entries(sessionStorage))).not.toContain(creates[0].key);
    expect(() => store.create("quiz-q-2", "owner")).toThrow("DEMO_CAPACITY_REACHED");
  });
  it("starts the original exam after a lost creation response without replacing an existing saved draft on failure", async () => {
    const { creates } = backend();
    const old = "10000000-0000-4000-8000-000000000001";
    const draftKey = `securitylearning-demo-answers-v1:${old}`;
    sessionStorage.setItem("securitylearning-demo-active-v1", old);sessionStorage.setItem(draftKey, '{"item-1":0}');
    vi.mocked(fetch).mockResolvedValueOnce(Response.json({}, { status: 404 }));
    render(<ExamSession canonicalQuestions={questions} searchHref={searchHref}/>);
    fireEvent.click(await screen.findByRole("button", { name: /보안 기초 점검/ }));
    fireEvent.click(screen.getByRole("button", { name: "데모 시작" }));
    await screen.findByRole("alert");expect(fetch).toHaveBeenCalledTimes(2);
    expect(sessionStorage.getItem("securitylearning-demo-active-v1")).toBe(old);
    expect(sessionStorage.getItem(draftKey)).toBe('{"item-1":0}');expect(localStorage.length).toBe(0);
    fireEvent.click(screen.getByRole("button", { name: "데모 시작" }));
    await screen.findByText("문제 1 / 5");
    expect(creates[1]).toEqual(creates[0]);expect(fetch).toHaveBeenCalledTimes(3);
    expect(sessionStorage.getItem("securitylearning-demo-active-v1")).toBe(creates[0].id);
    expect(sessionStorage.getItem(draftKey)).toBeNull();
    expect(screen.getAllByRole("radio").every(radio => !(radio as HTMLInputElement).checked)).toBe(true);
    expect(JSON.stringify(Object.entries(sessionStorage))).not.toContain(creates[0].key);
  });
  it("an explicit new quiz action rotates the token; ordinary retry does not", async () => {
    const { creates } = backend(2);
    render(<QuizSession canonicalQuestions={questions} initialQuestionId="q-2"/>);
    fireEvent.click(screen.getAllByRole("radio")[0]);fireEvent.click(screen.getByRole("button", { name: "답안 제출" }));
    await screen.findByRole("alert");fireEvent.click(screen.getByRole("button", { name: "새 문항 시도" }));
    fireEvent.click(screen.getAllByRole("radio")[0]);fireEvent.click(screen.getByRole("button", { name: "답안 제출" }));
    await screen.findByRole("status");
    expect(creates).toHaveLength(2);expect(creates[0].key).not.toBe(creates[1].key);expect(creates[0].id).not.toBe(creates[1].id);
  });
  it("a different selected exam gets a separate creation key", async () => {
    const { creates } = backend(2);
    render(<ExamSession canonicalQuestions={questions}/>);
    fireEvent.click(await screen.findByRole("button", { name: /보안 기초 점검/ }));fireEvent.click(screen.getByRole("button", { name: "데모 시작" }));
    await screen.findByRole("alert");fireEvent.click(screen.getByRole("button", { name: "다른 시험 선택" }));
    const alternate = screen.getAllByRole("button").find(button => button.classList.contains("exam-choice") && !button.textContent?.includes("보안 기초 점검"))!;
    fireEvent.click(alternate);fireEvent.click(screen.getByRole("button", { name: "데모 시작" }));
    await waitFor(() => expect(creates).toHaveLength(2));
    expect(creates[0].assessmentId).not.toBe(creates[1].assessmentId);expect(creates[0].key).not.toBe(creates[1].key);
  });
  it("refuses a mismatched creation handle before fetch", () => {
    vi.stubGlobal("fetch", vi.fn());
    expect(() => startDemoAttempt("quiz-q-1", newDemoCreation("quiz-q-2"))).toThrow(/일치/);
    expect(fetch).not.toHaveBeenCalled();
  });
});
