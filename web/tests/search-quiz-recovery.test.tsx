import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { QuizSession } from "@/components/demo-quiz";
import ResultPage from "@/app/exams/results/[attemptId]/page";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";
import { createDemoAttemptStore } from "@/lib/server/demo-attempt-store";
import { withSearchReturn } from "@/lib/search-navigation";

const searchHref = "/search?q=password&course=security-engineer";
const data = loadCanonicalUiData();
if (data.status !== "ready") throw new Error("fixture unavailable");
const questions = data.questions;
const root = "/api/demo/assessments/attempts";
function quiz() {
  render(<QuizSession canonicalQuestions={questions} initialQuestionId="q-2" searchHref={searchHref}/>);
  fireEvent.click(screen.getAllByRole("radio")[0]);
  fireEvent.click(screen.getByRole("button", { name: "답안 제출" }));
}
function sample() { return createDemoAttemptStore().create("quiz-q-2", "owner"); }
beforeEach(() => { localStorage.clear(); sessionStorage.clear(); vi.stubGlobal("fetch", vi.fn()); });
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

describe("search-origin quiz failure and recovery", () => {
  it.each([503, 404])("creation HTTP %i retains choice and concept return without submission or local grading", async status => {
    vi.mocked(fetch).mockResolvedValueOnce(Response.json({ error: "DEMO_CAPACITY_REACHED" }, { status }));
    quiz(); await screen.findByRole("alert");
    expect((screen.getAllByRole("radio")[0] as HTMLInputElement).checked).toBe(true);
    expect(screen.getByRole("link", { name: "관련 개념 보기" }).getAttribute("href")).toBe(withSearchReturn("/concepts/identity-authentication", searchHref));
    expect(screen.queryByRole("link", { name: "제출 결과 다시 확인" })).toBeNull();
    expect(fetch).toHaveBeenCalledTimes(1);
    expect(vi.mocked(fetch).mock.calls[0][0]).toBe(root);
    expect(localStorage.getItem("security-learning-state")).toBeNull();
  });
  it("blocks duplicate clicks while creation is pending", async () => {
    let resolve!: (response: Response) => void;
    vi.mocked(fetch).mockImplementationOnce(() => new Promise(done => { resolve = done; }));
    quiz(); fireEvent.click(screen.getByRole("button", { name: "서버 채점 중…" }));
    expect(fetch).toHaveBeenCalledTimes(1);
    await act(async () => { resolve(Response.json({}, { status: 503 })); });
    await screen.findByRole("alert");
  });
  it("creation transport failure leaves the selected concept recoverable without a fabricated attempt", async () => {
    vi.mocked(fetch).mockRejectedValueOnce(new TypeError("offline before creation"));
    quiz(); await screen.findByRole("alert");
    expect((screen.getAllByRole("radio")[0] as HTMLInputElement).checked).toBe(true);
    expect(screen.getByRole("link", { name: "관련 개념 보기" }).getAttribute("href")).toBe(withSearchReturn("/concepts/identity-authentication", searchHref));
    expect(screen.queryByRole("link", { name: "제출 결과 다시 확인" })).toBeNull();
    expect(fetch).toHaveBeenCalledTimes(1);
    expect(localStorage.getItem("security-learning-state")).toBeNull();
  });
  it("blocks duplicate clicks while submission is pending and records the owned result once", async () => {
    const store = createDemoAttemptStore(), attempt = store.create("quiz-q-2", "owner");
    const result = store.submit(attempt.attemptId, "owner", { assessmentId: attempt.assessmentId, answers: [{ itemId: "item-1", choice: 0 }] });
    let resolve!: (response: Response) => void;
    vi.mocked(fetch).mockResolvedValueOnce(Response.json(attempt)).mockImplementationOnce(() => new Promise(done => { resolve = done; }));
    quiz();
    await vi.waitFor(() => expect(fetch).toHaveBeenCalledTimes(2));
    fireEvent.click(screen.getByRole("button", { name: "서버 채점 중…" }));
    expect(fetch).toHaveBeenCalledTimes(2);
    expect(localStorage.getItem("security-learning-state")).toBeNull();
    await act(async () => { resolve(Response.json(result)); });
    await screen.findByRole("status");
    expect(JSON.parse(localStorage.getItem("security-learning-state")!).demoHistory).toHaveLength(1);
  });
  it("does not invent an ID or automatically retry, and explicit retry recovers the original creation", async () => {
    const store = createDemoAttemptStore();
    let original!: ReturnType<typeof store.create>;
    let key = "";
    vi.mocked(fetch).mockImplementationOnce(async (_url, options) => {
      key = new Headers(options!.headers).get("X-Demo-Creation-Token")!;
      original = store.createRecoverable("quiz-q-2", "owner", "owner", key).attempt;
      throw new TypeError("creation response lost after commit");
    }).mockImplementationOnce(async (_url, options) => {
      expect(new Headers(options!.headers).get("X-Demo-Creation-Token")).toBe(key);
      return Response.json(store.createRecoverable("quiz-q-2", "owner", "unused", key).attempt);
    })
      .mockImplementationOnce(async (url, options) => Response.json(store.submit(String(url).split("/").at(-2)!, "owner", JSON.parse(options!.body as string))));
    quiz(); await screen.findByRole("alert");
    expect(fetch).toHaveBeenCalledTimes(1);
    expect(screen.queryByRole("link", { name: "제출 결과 다시 확인" })).toBeNull();
    expect(localStorage.getItem("security-learning-state")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "답안 제출" }));
    await screen.findByRole("status");
    expect(vi.mocked(fetch).mock.calls.map(([, options]) => options?.method)).toEqual(["POST", "POST", "POST"]);
    const saved = store.get(original.attemptId, "owner");
    expect(saved.status).toBe("submitted");
    expect(saved.expiresAt).toBe(original.expiresAt);
    expect(JSON.parse(localStorage.getItem("security-learning-state")!).demoHistory).toHaveLength(1);
  });
  it("preserves search context on explicit conflict recovery without an automatic resubmit", async () => {
    const attempt = sample();
    vi.mocked(fetch).mockResolvedValueOnce(Response.json(attempt)).mockResolvedValueOnce(Response.json({}, { status: 409 }));
    quiz(); await screen.findByRole("alert");
    expect(screen.getByRole("link", { name: "제출 결과 다시 확인" }).getAttribute("href")).toBe(withSearchReturn(`/exams/results/${attempt.attemptId}`, searchHref));
    expect(fetch).toHaveBeenCalledTimes(2);
    expect(localStorage.getItem("security-learning-state")).toBeNull();
  });
  it("recovers a lost committed response using GET once and preserves the result-page context", async () => {
    const store = createDemoAttemptStore(), attempt = store.create("quiz-q-2", "owner");
    const result = store.submit(attempt.attemptId, "owner", { assessmentId: attempt.assessmentId, answers: [{ itemId: "item-1", choice: 0 }] });
    vi.mocked(fetch).mockResolvedValueOnce(Response.json(attempt)).mockRejectedValueOnce(new TypeError("lost response")).mockResolvedValueOnce(Response.json(result));
    quiz(); await screen.findByRole("status");
    expect(vi.mocked(fetch).mock.calls.map(([, options]) => options?.method)).toEqual(["POST", "POST", "GET"]);
    expect(screen.getByRole("link", { name: "제출 결과 보기" }).getAttribute("href")).toBe(withSearchReturn(`/exams/results/${attempt.attemptId}`, searchHref));
    expect(JSON.parse(localStorage.getItem("security-learning-state")!).demoHistory).toHaveLength(1);
  });
  it.each([404, 503])("result HTTP %i offers search return during error and pending retry, then keeps related/retry context", async status => {
    const store = createDemoAttemptStore(), attempt = store.create("quiz-q-2", "owner");
    const result = store.submit(attempt.attemptId, "owner", { assessmentId: attempt.assessmentId, answers: [{ itemId: "item-1", choice: 0 }] });
    let resolve!: (response: Response) => void;
    vi.mocked(fetch).mockResolvedValueOnce(Response.json({}, { status })).mockImplementationOnce(() => new Promise(done => { resolve = done; }));
    render(await ResultPage({ params: Promise.resolve({ attemptId: attempt.attemptId }), searchParams: Promise.resolve({ search: searchHref }) }));
    await screen.findByRole("alert");
    expect(screen.getByRole("link", { name: "검색 결과로 돌아가기" }).getAttribute("href")).toBe(searchHref);
    expect(localStorage.getItem("security-learning-state")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "다시 조회" }));
    expect(screen.queryByRole("alert")).toBeNull();
    expect(screen.getByRole("link", { name: "검색 결과로 돌아가기" }).getAttribute("href")).toBe(searchHref);
    await act(async () => { resolve(Response.json(result)); });
    await screen.findByRole("heading", { name: "연습을 마쳤어요" });
    expect(screen.getByRole("link", { name: "관련 개념 보기" }).getAttribute("href")).toBe(withSearchReturn("/concepts/identity-authentication", searchHref));
    expect(screen.getByRole("link", { name: "새 시도로 다시 풀기" }).getAttribute("href")).toBe(withSearchReturn("/quiz?question=q-2", searchHref));
    expect(vi.mocked(fetch).mock.calls.map(([, options]) => options?.method)).toEqual(["GET", "GET"]);
  });
  it.each([undefined, "https://attacker.invalid/search", ["/search", "/search"], "/search?course=unknown"])("does not claim a search origin for absent or invalid context %j", async search => {
    vi.mocked(fetch).mockResolvedValueOnce(Response.json({}, { status: 404 }));
    render(await ResultPage({ params: Promise.resolve({ attemptId: "missing" }), searchParams: Promise.resolve({ search }) }));
    await screen.findByRole("alert");
    expect(screen.queryByRole("link", { name: "검색 결과로 돌아가기" })).toBeNull();
  });
});
