import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { DemoResultReview } from "@/components/demo-result";
import { ExamSession } from "@/components/demo-exam";
import { QuizSession } from "@/components/demo-quiz";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";
import { createDemoAttemptStore } from "@/lib/server/demo-attempt-store";
import { withSearchReturn } from "@/lib/search-navigation";

const router = { push: vi.fn(), replace: vi.fn() };
vi.mock("next/navigation", () => ({ useRouter: () => router }));
const data = loadCanonicalUiData();
if (data.status !== "ready") throw new Error("synthetic fixture unavailable");
const questions = data.questions;
const id = "10000000-0000-4000-8000-000000000001";
const search = "/search?q=password&course=security-engineer";
beforeEach(() => { localStorage.clear(); sessionStorage.clear(); vi.stubGlobal("fetch", vi.fn()); });
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

describe("actionable, bounded demo recovery guidance", () => {
  it("explains an unavailable result without guessing its cause and offers search-preserving actions", async () => {
    localStorage.setItem("security-learning-state", '{"demoHistory":[]}');
    vi.mocked(fetch).mockResolvedValue(Response.json({}, { status: 404 }));
    render(<DemoResultReview attemptId={id} searchHref={search}/>);
    expect((await screen.findByRole("alert")).textContent).toContain("접근 정보");
    expect(screen.getByText(/조회해도 유효시간은 늘어나지 않습니다/)).toBeTruthy();
    expect(screen.getByRole("link", { name: "새 데모 선택" }).getAttribute("href")).toBe(withSearchReturn("/exams", search));
    expect(screen.getByRole("link", { name: "최근 제출 기록 보기" }).getAttribute("href")).toBe(withSearchReturn("/exams", search) + "#demo-history-title");
    expect(fetch).toHaveBeenCalledTimes(1);
    fireEvent.click(screen.getByRole("button", { name: "다시 조회" }));
    await waitFor(() => expect(fetch).toHaveBeenCalledTimes(2));
    expect(vi.mocked(fetch).mock.calls.every(([, options]) => options?.method === "GET")).toBe(true);
    expect(localStorage.getItem("security-learning-state")).toBe('{"demoHistory":[]}');
  });
  it("retains the saved exam draft through failed reads until an explicit, validated new start", async () => {
    const key = `securitylearning-demo-answers-v1:${id}`;
    sessionStorage.setItem("securitylearning-demo-active-v1", id);sessionStorage.setItem(key, '{"item-1":0}');
    const attempt = createDemoAttemptStore().create("demo-foundations", "owner");
    vi.mocked(fetch).mockResolvedValueOnce(Response.json({}, { status: 404 }))
      .mockResolvedValueOnce(Response.json({}, { status: 404 })).mockResolvedValueOnce(Response.json(attempt, { status: 201 }));
    render(<ExamSession canonicalQuestions={questions} searchHref={search}/>);
    await screen.findByRole("region", { name: "저장된 시도 복구" });
    expect(screen.getByRole("link", { name: "최근 제출 기록 보기" }).getAttribute("href")).toBe("#demo-history-title");
    expect(screen.getByText(/새 데모는 빈 답안으로/)).toBeTruthy();
    expect(sessionStorage.getItem(key)).toBe('{"item-1":0}');
    fireEvent.click(screen.getByRole("button", { name: "저장된 시도 다시 확인" }));
    await screen.findByRole("region", { name: "저장된 시도 복구" });
    expect(fetch).toHaveBeenCalledTimes(2);expect(sessionStorage.getItem(key)).toBe('{"item-1":0}');
    fireEvent.click(screen.getByRole("button", { name: /보안 기초 점검/ }));
    fireEvent.click(screen.getByRole("button", { name: "데모 시작" }));
    await screen.findByText("문제 1 / 5");
    expect(vi.mocked(fetch).mock.calls.map(([, options]) => options?.method)).toEqual(["GET", "GET", "POST"]);
    expect(sessionStorage.getItem(key)).toBeNull();
    expect(screen.getAllByRole("radio").every(input => !(input as HTMLInputElement).checked)).toBe(true);
  });
  it("keeps an ambiguous creation retry voluntary and explains refresh/restart limits without a recovery promise", async () => {
    vi.mocked(fetch).mockRejectedValue(new TypeError("creation response lost"));
    render(<QuizSession canonicalQuestions={questions}/>);
    fireEvent.click(screen.getAllByRole("radio")[0]);fireEvent.click(screen.getByRole("button", { name: "답안 제출" }));
    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain("새로고침");expect(alert.textContent).toContain("서버가 재시작");
    expect(alert.textContent).not.toContain("다시 시도하면 같은 데모를 확인합니다");
    expect(screen.getAllByRole("radio")[0]).toHaveProperty("checked", true);
    expect(fetch).toHaveBeenCalledTimes(1);expect(localStorage.length).toBe(0);expect(sessionStorage.length).toBe(0);
  });
  it.each(["server unavailable", "offline"])("does not describe a %s read as an expired or inaccessible attempt", async kind => {
    if (kind === "offline") vi.mocked(fetch).mockRejectedValue(new TypeError("offline"));
    else vi.mocked(fetch).mockResolvedValue(Response.json({}, { status: 503 }));
    render(<DemoResultReview attemptId={id} searchHref={search}/>);
    await screen.findByRole("alert");
    expect(screen.queryByRole("link", { name: "새 데모 선택" })).toBeNull();
    expect(screen.queryByText(/조회해도 유효시간은 늘어나지 않습니다/)).toBeNull();
    expect(screen.getByRole("button", { name: "다시 조회" })).toBeTruthy();
  });
});
