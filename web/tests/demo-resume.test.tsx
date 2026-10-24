import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { ExamSession } from "@/components/demo-exam";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";
import { createDemoAttemptStore } from "@/lib/server/demo-attempt-store";
import type { DemoAttempt } from "@/lib/demo-assessment";
import { forgetDemo, readDemoPosition } from "@/lib/demo-assessment-client";

const router = { push: vi.fn(), replace: vi.fn() };
vi.mock("next/navigation", () => ({ useRouter: () => router }));
const owner = "resume-browser";
let store: ReturnType<typeof createDemoAttemptStore>;
let attempt: DemoAttempt;
function questions() {
  const value = loadCanonicalUiData();
  if (value.status !== "ready") throw new Error("Synthetic canonical fixture unavailable");
  return value.questions;
}
function draft() { return sessionStorage.getItem(`securitylearning-demo-answers-v1:${attempt.attemptId}`); }
function positionKey() { return `securitylearning-demo-position-v1:${attempt.attemptId}`; }
beforeEach(() => {
  localStorage.clear(); sessionStorage.clear(); router.push.mockClear(); router.replace.mockClear();
  store = createDemoAttemptStore(); attempt = store.create("demo-foundations", owner);
  sessionStorage.setItem("securitylearning-demo-active-v1", attempt.attemptId);
  sessionStorage.setItem(`securitylearning-demo-answers-v1:${attempt.attemptId}`, JSON.stringify({ "item-1": 1 }));
  vi.stubGlobal("fetch", vi.fn(async () => Response.json(store.get(attempt.attemptId, owner))));
});
afterEach(() => { cleanup(); vi.useRealTimers(); vi.unstubAllGlobals(); });
function submitted() {
  return store.submit(attempt.attemptId, owner, { assessmentId: attempt.assessmentId, answers: attempt.items.map((item, i) => ({ itemId: item.itemId, choice: i === 0 ? 1 : null })) });
}

describe("retrying owned exam restoration", () => {
  it("recovers the same owned attempt and draft after an initial transport failure using GET only", async () => {
    vi.mocked(fetch).mockRejectedValueOnce(new TypeError("offline"));
    render(<ExamSession canonicalQuestions={questions()}/>);
    fireEvent.click(await screen.findByRole("button", { name: "저장된 시도 다시 확인" }));
    await screen.findByText("문제 1 / 5");
    expect(screen.getAllByRole("radio")[1]).toHaveProperty("checked", true);
    expect(sessionStorage.getItem("securitylearning-demo-active-v1")).toBe(attempt.attemptId);
    expect(draft()).toBe(JSON.stringify({ "item-1": 1 }));
    expect(localStorage.getItem("security-learning-state")).toBeNull();
    expect(fetch).toHaveBeenCalledTimes(2);
    for (const [url, options] of vi.mocked(fetch).mock.calls) {
      expect(String(url)).toMatch(new RegExp(`/${attempt.attemptId}$`)); expect(options?.method).toBe("GET");
    }
  });
  it("opens a server-confirmed submitted result after retry without another POST or duplicate history", async () => {
    sessionStorage.setItem(positionKey(), "item-4");
    const result = submitted();
    vi.mocked(fetch).mockRejectedValueOnce(new TypeError("lost lookup"));
    render(<ExamSession canonicalQuestions={questions()}/>);
    fireEvent.click(await screen.findByRole("button", { name: "저장된 시도 다시 확인" }));
    await waitFor(() => expect(router.replace).toHaveBeenCalledWith(`/exams/results/${attempt.attemptId}`));
    expect(JSON.parse(localStorage.getItem("security-learning-state")!).demoHistory).toHaveLength(1);
    expect(store.get(attempt.attemptId, owner)).toEqual(result);
    expect(fetch).toHaveBeenCalledTimes(2);
    expect(sessionStorage.getItem("securitylearning-demo-active-v1")).toBeNull();
    expect(sessionStorage.getItem(positionKey())).toBeNull();
  });
  it("keeps a failed retry available and preserves the exact draft until a later server read succeeds", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(Response.json({}, { status: 503 })).mockResolvedValueOnce(Response.json({}, { status: 503 }));
    render(<ExamSession canonicalQuestions={questions()}/>);
    fireEvent.click(await screen.findByRole("button", { name: "저장된 시도 다시 확인" }));
    const retry = await screen.findByRole("button", { name: "저장된 시도 다시 확인" });
    expect(screen.queryAllByRole("radio")).toHaveLength(0); expect(draft()).toBe(JSON.stringify({ "item-1": 1 }));
    expect(localStorage.getItem("security-learning-state")).toBeNull();
    fireEvent.click(retry); await screen.findByText("문제 1 / 5");
    expect(fetch).toHaveBeenCalledTimes(3);
  });
  it("does not navigate or apply a late retry result after unmount", async () => {
    const result = submitted(); let resolve!: (response: Response) => void;
    vi.mocked(fetch).mockRejectedValueOnce(new TypeError("offline"))
      .mockImplementationOnce(() => new Promise(done => { resolve = done; }));
    const view = render(<ExamSession canonicalQuestions={questions()}/>);
    fireEvent.click(await screen.findByRole("button", { name: "저장된 시도 다시 확인" }));
    expect(screen.getByText("이 탭의 데모 기록을 확인하고 있습니다…")).toBeTruthy();
    view.unmount(); await act(async () => { resolve(Response.json(result)); });
    expect(router.replace).not.toHaveBeenCalled(); expect(localStorage.getItem("security-learning-state")).toBeNull();
    expect(draft()).toBe(JSON.stringify({ "item-1": 1 }));
  });
  it.each([404, 503])("keeps a server %i rejection closed rather than reconstructing a question/result from local data", async status => {
    sessionStorage.setItem(positionKey(), "item-4");
    vi.mocked(fetch).mockResolvedValueOnce(Response.json({}, { status }));
    render(<ExamSession canonicalQuestions={questions()}/>);
    await screen.findByRole("alert");
    expect(screen.queryAllByRole("radio")).toHaveLength(0);
    expect(screen.queryByRole("button", { name: "시험 제출" })).toBeNull();
    expect(localStorage.getItem("security-learning-state")).toBeNull();
    expect(draft()).toBe(JSON.stringify({ "item-1": 1 })); expect(fetch).toHaveBeenCalledOnce();
  });
});

describe("returning from submission confirmation to review", () => {
  it("skips zero choices to a distinct unanswered occurrence and focuses its heading without changing the draft", async () => {
    attempt = store.create("demo-access", owner);
    sessionStorage.setItem("securitylearning-demo-active-v1", attempt.attemptId);
    const answers = Object.fromEntries(attempt.items.slice(0, 5).map(item => [item.itemId, 0]));
    sessionStorage.setItem(`securitylearning-demo-answers-v1:${attempt.attemptId}`, JSON.stringify(answers));
    render(<ExamSession canonicalQuestions={questions()}/>); await screen.findByText("문제 1 / 8");
    fireEvent.click(screen.getByRole("button", { name: "시험 제출" }));
    fireEvent.click(screen.getByRole("button", { name: "미응답 문항 확인" }));
    expect(screen.queryByRole("region", { name: "현재 답안을 제출할까요?" })).toBeNull();
    expect(screen.getByText("문제 6 / 8")).toBeTruthy();
    expect(document.activeElement).toBe(document.querySelector(".question-title"));
    expect(within(screen.getByRole("region", { name: "제출 전 답안 점검" })).getByRole("button", { name: "6번 문제 보기 · 미응답" }).getAttribute("aria-current")).toBe("step");
    expect(screen.getAllByRole("radio").every(radio => !(radio as HTMLInputElement).checked)).toBe(true);
    expect(draft()).toBe(JSON.stringify(answers)); expect(sessionStorage.getItem(positionKey())).toBe("item-6");
    expect(fetch).toHaveBeenCalledOnce(); expect(localStorage.getItem("security-learning-state")).toBeNull();
  });
  it("wraps through marked repeated occurrences and reopens a fresh confirmation without editing answers or marks", async () => {
    attempt = store.create("demo-access", owner);
    sessionStorage.setItem("securitylearning-demo-active-v1", attempt.attemptId);
    sessionStorage.setItem(positionKey(), "item-6");
    const key = `securitylearning-demo-marks-v1:${attempt.attemptId}`;
    sessionStorage.setItem(key, '["item-1","item-6"]');
    render(<ExamSession canonicalQuestions={questions()}/>); await screen.findByText("문제 6 / 8");
    fireEvent.click(screen.getAllByRole("radio")[0]); const saved = draft();
    for (const number of [1, 6]) {
      fireEvent.click(screen.getByRole("button", { name: "시험 제출" }));
      fireEvent.click(screen.getByRole("button", { name: "검토 표시 문항 확인" }));
      expect(screen.getByText(`문제 ${number} / 8`)).toBeTruthy();
      expect(document.activeElement).toBe(document.querySelector(".question-title"));
    }
    expect(screen.getAllByRole("radio")[0]).toHaveProperty("checked", true);
    expect(draft()).toBe(saved); expect(sessionStorage.getItem(key)).toBe('["item-1","item-6"]');
    expect(fetch).toHaveBeenCalledOnce(); expect(localStorage.getItem("security-learning-state")).toBeNull();
  });
  it("disables empty targets and focuses the sole current target even when its index and open check panel stay the same", async () => {
    sessionStorage.setItem(`securitylearning-demo-answers-v1:${attempt.attemptId}`, JSON.stringify(Object.fromEntries(attempt.items.map(item => [item.itemId, 0]))));
    render(<ExamSession canonicalQuestions={questions()}/>); await screen.findByText("문제 1 / 5");
    fireEvent.click(screen.getByRole("button", { name: "답안 점검" }));
    fireEvent.click(screen.getByRole("button", { name: "시험 제출" }));
    for (const name of ["미응답 문항 확인", "검토 표시 문항 확인"]) {
      const button = screen.getByRole("button", { name });
      expect(button).toHaveProperty("disabled", true); fireEvent.click(button);
    }
    expect(screen.getByRole("region", { name: "현재 답안을 제출할까요?" })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "선택 지우기" }));
    fireEvent.click(screen.getByRole("button", { name: "나중에 검토" }));
    for (const name of ["미응답 문항 확인", "검토 표시 문항 확인"]) {
      if (!screen.queryByRole("region", { name: "현재 답안을 제출할까요?" })) fireEvent.click(screen.getByRole("button", { name: "시험 제출" }));
      fireEvent.click(screen.getByRole("button", { name }));
      expect(screen.getByText("문제 1 / 5")).toBeTruthy();
      expect(document.activeElement).toBe(document.querySelector(".question-title"));
    }
    expect(fetch).toHaveBeenCalledOnce(); expect(localStorage.getItem("security-learning-state")).toBeNull();
  });
  it("blocks both return actions during submission without changing the submitted choices or saved cursor", async () => {
    sessionStorage.setItem(positionKey(), "item-3");
    sessionStorage.setItem(`securitylearning-demo-marks-v1:${attempt.attemptId}`, '["item-1"]');
    render(<ExamSession canonicalQuestions={questions()}/>); await screen.findByText("문제 3 / 5");
    fireEvent.click(screen.getByRole("button", { name: "시험 제출" }));
    let resolve!: (response: Response) => void;
    vi.mocked(fetch).mockImplementationOnce(() => new Promise(done => { resolve = done; }));
    fireEvent.click(screen.getByRole("button", { name: "제출하고 결과 보기" }));
    for (const name of ["미응답 문항 확인", "검토 표시 문항 확인"]) {
      const button = screen.getByRole("button", { name });
      expect(button).toHaveProperty("disabled", true); fireEvent.click(button);
    }
    expect(screen.getByText("문제 3 / 5")).toBeTruthy(); expect(sessionStorage.getItem(positionKey())).toBe("item-3");
    const body = JSON.parse(vi.mocked(fetch).mock.calls[1][1]!.body as string);
    expect(body.answers.map((item: { choice: number | null }) => item.choice)).toEqual([1, null, null, null, null]);
    await act(async () => { resolve(Response.json(store.submit(attempt.attemptId, owner, body))); });
    expect(fetch).toHaveBeenCalledTimes(2); expect(router.push).toHaveBeenCalledOnce();
  });
});

describe("confirming manual exam submission", () => {
  it.each(["시험 제출", "결과 보기"])("summarizes the current draft without submitting, then returns focus to %s", async triggerName => {
    sessionStorage.setItem(positionKey(), "item-5");
    sessionStorage.setItem(`securitylearning-demo-marks-v1:${attempt.attemptId}`, '["item-1","item-5"]');
    render(<ExamSession canonicalQuestions={questions()}/>); await screen.findByText("문제 5 / 5");
    const saved = draft(), trigger = screen.getByRole("button", { name: triggerName });
    fireEvent.click(trigger);
    const notice = screen.getByRole("region", { name: "현재 답안을 제출할까요?" });
    expect(document.activeElement).toBe(notice);
    expect(within(notice).getByText("응답 1개 · 미응답 4개 · 검토 표시 2개")).toBeTruthy();
    expect(notice.textContent).toContain("미응답 문항도 제출할 수 있습니다");
    expect(fetch).toHaveBeenCalledOnce(); expect(localStorage.getItem("security-learning-state")).toBeNull();
    fireEvent.click(within(notice).getByRole("button", { name: "답안 다시 확인" }));
    expect(screen.queryByRole("region", { name: "현재 답안을 제출할까요?" })).toBeNull();
    expect(document.activeElement).toBe(trigger); expect(draft()).toBe(saved);
    expect(sessionStorage.getItem(positionKey())).toBe("item-5");
  });
  it("submits only after confirmation, blocks duplicate/cancel while pending and retains the draft on explicit rejection", async () => {
    render(<ExamSession canonicalQuestions={questions()}/>); await screen.findByText("문제 1 / 5");
    fireEvent.click(screen.getByRole("button", { name: "시험 제출" }));
    const notice = screen.getByRole("region", { name: "현재 답안을 제출할까요?" });
    let resolve!: (response: Response) => void;
    vi.mocked(fetch).mockImplementationOnce(() => new Promise(done => { resolve = done; }));
    const confirm = within(notice).getByRole("button", { name: "제출하고 결과 보기" });
    fireEvent.click(confirm); fireEvent.click(confirm);
    expect(confirm).toHaveProperty("disabled", true);
    expect(within(notice).getByRole("button", { name: "답안 다시 확인" })).toHaveProperty("disabled", true);
    expect(fetch).toHaveBeenCalledTimes(2); expect(draft()).not.toBeNull();
    const body = JSON.parse(vi.mocked(fetch).mock.calls[1][1]!.body as string);
    expect(body.answers.map((item: { choice: number | null }) => item.choice)).toEqual([1, null, null, null, null]);
    await act(async () => { resolve(Response.json({ error: "ATTEMPT_UNAVAILABLE" }, { status: 404 })); });
    expect(confirm).toHaveProperty("disabled", false); expect(draft()).not.toBeNull();
    expect(store.get(attempt.attemptId, owner).status).toBe("in-progress");
    expect(router.push).not.toHaveBeenCalled(); expect(localStorage.getItem("security-learning-state")).toBeNull();
    fireEvent.click(within(notice).getByRole("button", { name: "답안 다시 확인" }));
    expect(screen.getAllByRole("radio")[1]).toHaveProperty("checked", true);
  });
  it("keeps the original timer running through confirmation and submits once without a manual confirmation click", async () => {
    vi.useFakeTimers({ toFake: ["Date", "setInterval", "clearInterval"] });
    vi.setSystemTime(Date.parse(attempt.createdAt) + 599_000);
    render(<ExamSession canonicalQuestions={questions()}/>); await screen.findByText("문제 1 / 5");
    fireEvent.click(screen.getByRole("button", { name: "시험 제출" }));
    const notice = screen.getByRole("region", { name: "현재 답안을 제출할까요?" });
    expect(notice.textContent).toContain("시간이 끝나면 현재 답안이 자동 제출됩니다");
    let resolve!: (response: Response) => void;
    vi.mocked(fetch).mockImplementationOnce(() => new Promise(done => { resolve = done; }));
    await act(async () => { await vi.advanceTimersByTimeAsync(1000); });
    expect(within(notice).getByRole("button", { name: "제출하고 결과 보기" })).toHaveProperty("disabled", true);
    expect(within(notice).getByRole("button", { name: "답안 다시 확인" })).toHaveProperty("disabled", true);
    const body = JSON.parse(vi.mocked(fetch).mock.calls[1][1]!.body as string);
    await act(async () => { resolve(Response.json(store.submit(attempt.attemptId, owner, body))); });
    await act(async () => { await vi.advanceTimersByTimeAsync(10_000); });
    expect(fetch).toHaveBeenCalledTimes(2); expect(router.push).toHaveBeenCalledOnce();
    expect(body.answers.map((item: { choice: number | null }) => item.choice)).toEqual([1, null, null, null, null]);
  });
  it("keeps exit and submit confirmations separate and refreshes counts after continuing to edit", async () => {
    render(<ExamSession canonicalQuestions={questions()}/>); await screen.findByText("문제 1 / 5");
    fireEvent.click(screen.getByRole("button", { name: "이 시도 나가기" }));
    fireEvent.click(screen.getByRole("button", { name: "시험 제출" }));
    expect(screen.queryByRole("region", { name: "답안을 지우고 나갈까요?" })).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "답안 다시 확인" }));
    fireEvent.click(screen.getByRole("button", { name: "선택 지우기" }));
    fireEvent.click(screen.getByRole("button", { name: "시험 제출" }));
    const notice = screen.getByRole("region", { name: "현재 답안을 제출할까요?" });
    expect(within(notice).getByText("응답 0개 · 미응답 5개 · 검토 표시 0개")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "이 시도 나가기" }));
    expect(screen.queryByRole("region", { name: "현재 답안을 제출할까요?" })).toBeNull();
    expect(screen.getByRole("region", { name: "답안을 지우고 나갈까요?" })).toBeTruthy();
    expect(fetch).toHaveBeenCalledOnce();
  });
});

describe("confirming exam exit", () => {
  async function open() {
    sessionStorage.setItem(positionKey(), "item-3");
    sessionStorage.setItem(`securitylearning-demo-answers-v1:${attempt.attemptId}`, JSON.stringify({ "item-1": 1, "item-3": 0 }));
    render(<ExamSession canonicalQuestions={questions()}/>); await screen.findByText("문제 3 / 5");
    const leave = screen.getByRole("button", { name: "이 시도 나가기" });
    fireEvent.click(leave);
    return { leave, notice: screen.getByRole("region", { name: "답안을 지우고 나갈까요?" }) };
  }
  it("requires an explicit discard and lets learners continue with the same answers, position and focus", async () => {
    const { leave, notice } = await open();
    expect(document.activeElement).toBe(notice);
    expect(screen.getAllByRole("radio")[0]).toHaveProperty("checked", true);
    expect(draft()).toBe(JSON.stringify({ "item-1": 1, "item-3": 0 }));
    expect(sessionStorage.getItem(positionKey())).toBe("item-3");
    fireEvent.click(within(notice).getByRole("button", { name: "계속 풀기" }));
    expect(screen.queryByRole("region", { name: "답안을 지우고 나갈까요?" })).toBeNull();
    expect(document.activeElement).toBe(leave); expect(screen.getByText("문제 3 / 5")).toBeTruthy();
    expect(fetch).toHaveBeenCalledOnce(); expect(localStorage.getItem("security-learning-state")).toBeNull();
  });
  it("discards only this tab's attempt records after confirmation without submitting or deleting the server attempt", async () => {
    sessionStorage.setItem("securitylearning-demo-position-v1:other", "item-2");
    const { notice } = await open();
    fireEvent.click(within(notice).getByRole("button", { name: "답안 지우고 나가기" }));
    expect(screen.getByRole("heading", { name: "연습 유형을 선택하세요" })).toBeTruthy();
    expect(draft()).toBeNull(); expect(sessionStorage.getItem(positionKey())).toBeNull();
    expect(sessionStorage.getItem("securitylearning-demo-active-v1")).toBeNull();
    expect(sessionStorage.getItem("securitylearning-demo-position-v1:other")).toBe("item-2");
    expect(store.get(attempt.attemptId, owner).status).toBe("in-progress");
    expect(fetch).toHaveBeenCalledOnce(); expect(localStorage.getItem("security-learning-state")).toBeNull();
  });
  it("blocks discard while submission is pending and preserves the server's exact submitted answers", async () => {
    await open();
    let resolve!: (response: Response) => void;
    vi.mocked(fetch).mockImplementationOnce(() => new Promise(done => { resolve = done; }));
    fireEvent.click(screen.getByRole("button", { name: "시험 제출" }));
    fireEvent.click(screen.getByRole("button", { name: "제출하고 결과 보기" }));
    expect(screen.queryByRole("region", { name: "답안을 지우고 나갈까요?" })).toBeNull();
    const leave = screen.getByRole("button", { name: "이 시도 나가기" });
    expect(leave).toHaveProperty("disabled", true);
    fireEvent.click(leave); expect(draft()).not.toBeNull();
    const body = JSON.parse(vi.mocked(fetch).mock.calls[1][1]!.body as string);
    expect(body.answers.map((item: { choice: number | null }) => item.choice)).toEqual([1, null, 0, null, null]);
    await act(async () => { resolve(Response.json(store.submit(attempt.attemptId, owner, body))); });
    expect(router.push).toHaveBeenCalledOnce(); expect(fetch).toHaveBeenCalledTimes(2);
  });
  it("keeps the original practice deadline and auto-submits once even while exit confirmation is open", async () => {
    vi.useFakeTimers({ toFake: ["Date", "setInterval", "clearInterval"] });
    vi.setSystemTime(Date.parse(attempt.createdAt) + 599_000);
    const { notice } = await open();
    expect(notice.textContent).toContain("시간이 끝나면 현재 답안이 자동 제출됩니다");
    vi.mocked(fetch).mockImplementationOnce(async (_url, options) => Response.json(store.submit(attempt.attemptId, owner, JSON.parse(options!.body as string))));
    await act(async () => { await vi.advanceTimersByTimeAsync(1000); });
    expect(router.push).toHaveBeenCalledOnce(); expect(fetch).toHaveBeenCalledTimes(2);
    const result = store.get(attempt.attemptId, owner);
    expect(result.status).toBe("submitted");
    if (result.status !== "submitted") throw new Error("Expected server result");
    expect(result.items.map(item => item.selectedChoice)).toEqual([1, null, 0, null, null]);
  });
});

describe("restoring the last viewed public item", () => {
  it("resolves item identity against the fresh manifest rather than reusing a saved array index", () => {
    sessionStorage.setItem(positionKey(), "item-4");
    expect(readDemoPosition({ ...attempt, items: [...attempt.items].reverse() })).toBe(1);
  });
  it("falls back to the first item when position reads are denied", () => {
    const spy = vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => { throw new Error("denied"); });
    try { expect(readDemoPosition(attempt)).toBe(0); } finally { spy.mockRestore(); }
  });
  it("removes only the requested attempt's convenience records when another attempt is active", () => {
    sessionStorage.setItem(positionKey(), "item-4");
    sessionStorage.setItem("securitylearning-demo-active-v1", "other");
    sessionStorage.setItem("securitylearning-demo-position-v1:other", "item-2");
    forgetDemo(attempt.attemptId);
    expect(sessionStorage.getItem(positionKey())).toBeNull(); expect(draft()).toBeNull();
    expect(sessionStorage.getItem("securitylearning-demo-active-v1")).toBe("other");
    expect(sessionStorage.getItem("securitylearning-demo-position-v1:other")).toBe("item-2");
  });
  it("restores a distinct repeated occurrence and choice zero after a fresh owned GET", async () => {
    attempt = store.create("demo-access", owner);
    sessionStorage.setItem("securitylearning-demo-active-v1", attempt.attemptId);
    sessionStorage.setItem(positionKey(), "item-6");
    sessionStorage.setItem(`securitylearning-demo-answers-v1:${attempt.attemptId}`, JSON.stringify({ "item-1": 1, "item-6": 0 }));
    render(<ExamSession canonicalQuestions={questions()}/>);
    await screen.findByText("문제 6 / 8");
    expect(screen.getAllByRole("radio")[0]).toHaveProperty("checked", true);
    expect(screen.getByRole("button", { name: "6번 문제로 이동" }).getAttribute("aria-current")).toBe("step");
    expect(fetch).toHaveBeenCalledOnce(); expect(vi.mocked(fetch).mock.calls[0][1]?.method).toBe("GET");
    expect(localStorage.getItem("security-learning-state")).toBeNull();
  });
  it("records all navigation controls and restores the last item on remount", async () => {
    const view = render(<ExamSession canonicalQuestions={questions()}/>);
    await screen.findByText("문제 1 / 5");
    fireEvent.click(screen.getByRole("button", { name: "3번 문제로 이동" }));
    expect(sessionStorage.getItem(positionKey())).toBe("item-3");
    fireEvent.click(screen.getByRole("button", { name: "다음" }));
    expect(sessionStorage.getItem(positionKey())).toBe("item-4");
    fireEvent.click(screen.getByRole("button", { name: "이전" }));
    expect(sessionStorage.getItem(positionKey())).toBe("item-3");
    fireEvent.click(screen.getByRole("button", { name: "답안 점검" }));
    fireEvent.click(screen.getByRole("button", { name: "5번 문제 보기 · 미응답" }));
    expect(sessionStorage.getItem(positionKey())).toBe("item-5");
    view.unmount(); render(<ExamSession canonicalQuestions={questions()}/>);
    await screen.findByText("문제 5 / 5");
    expect(fetch).toHaveBeenCalledTimes(2); expect(localStorage.getItem("security-learning-state")).toBeNull();
  });
  it.each(["item-999", "-1", "https://attacker.example/item-4"])("ignores an unknown/tampered position %s", async position => {
    sessionStorage.setItem(positionKey(), position);
    render(<ExamSession canonicalQuestions={questions()}/>);
    await screen.findByText("문제 1 / 5");
    expect(screen.getAllByRole("radio")[1]).toHaveProperty("checked", true);
    expect(fetch).toHaveBeenCalledOnce(); expect(localStorage.getItem("security-learning-state")).toBeNull();
  });
  it("waits for an owned read before using the stored position", async () => {
    sessionStorage.setItem(positionKey(), "item-4");
    let resolve!: (response: Response) => void;
    vi.mocked(fetch).mockImplementationOnce(() => new Promise(done => { resolve = done; }));
    render(<ExamSession canonicalQuestions={questions()}/>);
    expect(screen.queryAllByRole("radio")).toHaveLength(0);
    await act(async () => { resolve(Response.json(attempt)); });
    await screen.findByText("문제 4 / 5");
  });
  it("keeps in-memory navigation usable if position writes are denied", async () => {
    render(<ExamSession canonicalQuestions={questions()}/>); await screen.findByText("문제 1 / 5");
    const original = Storage.prototype.setItem;
    const spy = vi.spyOn(Storage.prototype, "setItem").mockImplementation(function (this: Storage, key, value) {
      if (key.startsWith("securitylearning-demo-position-v1:")) throw new Error("denied");
      original.call(this, key, value);
    });
    try {
      fireEvent.click(screen.getByRole("button", { name: "다음" }));
      await screen.findByText("문제 2 / 5");
      fireEvent.click(screen.getAllByRole("radio")[0]);
      expect(JSON.parse(draft()!)["item-2"]).toBe(0);
      expect(fetch).toHaveBeenCalledOnce();
    } finally { spy.mockRestore(); }
  });
  it("clears only the abandoned attempt's position and starts a new demo at item one", async () => {
    sessionStorage.setItem(positionKey(), "item-4");
    sessionStorage.setItem("securitylearning-demo-position-v1:other", "item-2");
    render(<ExamSession canonicalQuestions={questions()}/>); await screen.findByText("문제 4 / 5");
    fireEvent.click(screen.getByRole("button", { name: "이 시도 나가기" }));
    fireEvent.click(screen.getByRole("button", { name: "답안 지우고 나가기" }));
    expect(sessionStorage.getItem(positionKey())).toBeNull();
    expect(sessionStorage.getItem("securitylearning-demo-position-v1:other")).toBe("item-2");
    expect(draft()).toBeNull();
    const created = store.create("demo-foundations", owner);
    vi.mocked(fetch).mockResolvedValueOnce(Response.json(created, { status: 201 }));
    fireEvent.click(await screen.findByRole("button", { name: /보안 기초 점검/ }));
    fireEvent.click(screen.getByRole("button", { name: "데모 시작" }));
    await screen.findByText("문제 1 / 5");
    expect(screen.getAllByRole("radio").every(radio => !(radio as HTMLInputElement).checked)).toBe(true);
    expect(sessionStorage.getItem("securitylearning-demo-active-v1")).toBe(created.attemptId);
  });
});
