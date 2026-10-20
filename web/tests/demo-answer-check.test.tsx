import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { ExamSession } from "@/components/demo-exam";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";
import { createDemoAttemptStore } from "@/lib/server/demo-attempt-store";

const router = { push: vi.fn(), replace: vi.fn() };
vi.mock("next/navigation", () => ({ useRouter: () => router }));
let store: ReturnType<typeof createDemoAttemptStore>;
const owner = "answer-check-browser";
beforeEach(() => {
  localStorage.clear(); sessionStorage.clear(); router.push.mockClear(); router.replace.mockClear();
  store = createDemoAttemptStore();
  vi.stubGlobal("fetch", vi.fn(async (url: string, options: RequestInit) => {
    const path = url.split("/api/demo/assessments/attempts")[1];
    if (!path) return Response.json(store.create(JSON.parse(options.body as string).assessmentId, owner));
    const id = path.split("/")[1];
    return Response.json(path.endsWith("/submit") ? store.submit(id, owner, JSON.parse(options.body as string)) : store.get(id, owner));
  }));
});

describe("next unanswered item navigation", () => {
  it("skips choice zero and keeps repeated occurrences distinct without submitting or changing the draft", async () => {
    await start(true); fireEvent.click(screen.getAllByRole("radio")[0]);
    for (let number = 2; number <= 5; number++) {
      fireEvent.click(screen.getByRole("button", { name: `${number}번 문제로 이동` })); fireEvent.click(screen.getAllByRole("radio")[0]);
    }
    fireEvent.click(screen.getByRole("button", { name: "1번 문제로 이동" }));
    const panel = check(), id = sessionStorage.getItem("securitylearning-demo-active-v1")!;
    const saved = sessionStorage.getItem(`securitylearning-demo-answers-v1:${id}`);
    fireEvent.click(within(panel).getByRole("button", { name: "다음 미응답 문제로 이동" }));
    expect(screen.getByText("문제 6 / 8")).toBeTruthy();
    expect(screen.getAllByRole("radio").every(radio => !(radio as HTMLInputElement).checked)).toBe(true);
    expect(sessionStorage.getItem(`securitylearning-demo-position-v1:${id}`)).toBe("item-6");
    expect(sessionStorage.getItem(`securitylearning-demo-answers-v1:${id}`)).toBe(saved);
    expect(fetch).toHaveBeenCalledOnce(); expect(localStorage.getItem("security-learning-state")).toBeNull();
    expect(router.push).not.toHaveBeenCalled();
  });
  it("wraps to an earlier unanswered item, stays on the only unanswered item and disables after it is answered", async () => {
    await start();
    for (let number = 1; number <= 5; number++) {
      fireEvent.click(screen.getByRole("button", { name: `${number}번 문제로 이동` }));
      if (number !== 2) fireEvent.click(screen.getAllByRole("radio")[0]);
    }
    const panel = check(), next = within(panel).getByRole("button", { name: "다음 미응답 문제로 이동" });
    fireEvent.click(next); expect(screen.getByText("문제 2 / 5")).toBeTruthy();
    fireEvent.click(next); expect(screen.getByText("문제 2 / 5")).toBeTruthy();
    fireEvent.click(screen.getAllByRole("radio")[0]);
    expect(next).toHaveProperty("disabled", true); expect(screen.getByText("미응답 문항이 없습니다.")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "선택 지우기" }));
    expect(next).toHaveProperty("disabled", false);
    expect(fetch).toHaveBeenCalledOnce(); expect(localStorage.getItem("security-learning-state")).toBeNull();
  });
  it("blocks unanswered navigation during submission without changing the submitted draft or saved position", async () => {
    await start(); fireEvent.click(screen.getAllByRole("radio")[0]);
    const panel = check(), id = sessionStorage.getItem("securitylearning-demo-active-v1")!;
    let resolve!: (response: Response) => void;
    vi.mocked(fetch).mockImplementationOnce(() => new Promise(done => { resolve = done; }));
    fireEvent.click(screen.getByRole("button", { name: "시험 제출" }));
    fireEvent.click(screen.getByRole("button", { name: "제출하고 결과 보기" }));
    const next = within(panel).getByRole("button", { name: "다음 미응답 문제로 이동" });
    expect(next).toHaveProperty("disabled", true); fireEvent.click(next);
    expect(screen.getByText("문제 1 / 5")).toBeTruthy(); expect(sessionStorage.getItem(`securitylearning-demo-position-v1:${id}`)).toBeNull();
    const body = submittedBody(); expect(body.answers.map((entry: { choice: number | null }) => entry.choice)).toEqual([0, null, null, null, null]);
    await act(async () => { resolve(Response.json(store.submit(id, owner, body))); });
    expect(router.push).toHaveBeenCalledOnce(); expect(fetch).toHaveBeenCalledTimes(2);
  });
});
afterEach(() => { cleanup(); vi.restoreAllMocks(); vi.unstubAllGlobals(); });
function questions() {
  const value = loadCanonicalUiData();
  if (value.status !== "ready") throw new Error("Synthetic canonical fixture unavailable");
  return value.questions;
}
async function start(eight = false) {
  const view = render(<ExamSession canonicalQuestions={questions()}/>);
  fireEvent.click(await screen.findByRole("button", { name: eight ? /접근 통제 미니/ : /보안 기초 점검/ }));
  fireEvent.click(screen.getByRole("button", { name: "데모 시작" }));
  await screen.findByText(`문제 1 / ${eight ? 8 : 5}`);
  return view;
}
function check() { fireEvent.click(screen.getByRole("button", { name: "답안 점검" })); return screen.getByRole("region", { name: "제출 전 답안 점검" }); }
function submittedBody() { const call = vi.mocked(fetch).mock.calls.find(([url]) => String(url).endsWith("/submit")); return JSON.parse(call![1]!.body as string); }

describe("exam review marks", () => {
  it("marks distinct repeated occurrences and wraps between them without changing answers or submitting", async () => {
    await start(true); fireEvent.click(screen.getAllByRole("radio")[0]);
    const id = sessionStorage.getItem("securitylearning-demo-active-v1")!;
    const draft = sessionStorage.getItem(`securitylearning-demo-answers-v1:${id}`);
    fireEvent.click(screen.getByRole("button", { name: "나중에 검토" }));
    fireEvent.click(screen.getByRole("button", { name: "6번 문제로 이동" }));
    expect(screen.getByRole("button", { name: "나중에 검토" }).getAttribute("aria-pressed")).toBe("false");
    fireEvent.click(screen.getByRole("button", { name: "나중에 검토" }));
    const panel = check(), next = within(panel).getByRole("button", { name: "다음 검토 표시로 이동" });
    expect(within(panel).getByText("검토 표시 2개")).toBeTruthy();
    expect(within(panel).getByRole("button", { name: "1번 문제 보기 · 응답 · 검토 표시" }).textContent).toContain("검토");
    expect(within(panel).getByRole("button", { name: "6번 문제 보기 · 미응답 · 검토 표시" }).textContent).toContain("검토");
    fireEvent.click(next); expect(screen.getByText("문제 1 / 8")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "나중에 검토" }));
    fireEvent.click(next); expect(screen.getByText("문제 6 / 8")).toBeTruthy();
    fireEvent.click(next); expect(screen.getByText("문제 6 / 8")).toBeTruthy();
    expect(JSON.parse(sessionStorage.getItem(`securitylearning-demo-marks-v1:${id}`)!)).toEqual(["item-6"]);
    expect(sessionStorage.getItem(`securitylearning-demo-answers-v1:${id}`)).toBe(draft);
    expect(fetch).toHaveBeenCalledOnce(); expect(localStorage.getItem("security-learning-state")).toBeNull();
  });
  it("restores only current manifest marks after a fresh owned lookup settles", async () => {
    const view = await start(true), id = sessionStorage.getItem("securitylearning-demo-active-v1")!;
    sessionStorage.setItem(`securitylearning-demo-marks-v1:${id}`, JSON.stringify(["item-6", "unknown-item", "item-6"]));
    view.unmount();
    let resolve!: (response: Response) => void;
    vi.mocked(fetch).mockImplementationOnce(() => new Promise(done => { resolve = done; }));
    render(<ExamSession canonicalQuestions={questions()}/>);
    expect(screen.queryByRole("button", { name: "나중에 검토" })).toBeNull();
    await act(async () => { resolve(Response.json(store.get(id, owner))); });
    const panel = check(); expect(within(panel).getByText("검토 표시 1개")).toBeTruthy();
    fireEvent.click(within(panel).getByRole("button", { name: "다음 검토 표시로 이동" }));
    expect(screen.getByText("문제 6 / 8")).toBeTruthy();
    expect(screen.getByRole("button", { name: "나중에 검토" }).getAttribute("aria-pressed")).toBe("true");
    expect(fetch).toHaveBeenCalledTimes(2); expect(localStorage.getItem("security-learning-state")).toBeNull();
  });
  it("keeps denied mark writes usable in memory, blocks pending edits and submits unchanged choices", async () => {
    await start(); fireEvent.click(screen.getAllByRole("radio")[0]);
    const id = sessionStorage.getItem("securitylearning-demo-active-v1")!;
    const original = Storage.prototype.setItem;
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(function(this: Storage, key, value) {
      if (this === sessionStorage && key.startsWith("securitylearning-demo-marks-v1:")) throw new DOMException("denied", "SecurityError");
      original.call(this, key, value);
    });
    fireEvent.click(screen.getByRole("button", { name: "나중에 검토" }));
    expect(screen.getByRole("status").textContent).toContain("새로고침하면 마지막 표시 변경을 잃을 수 있습니다");
    const panel = check(); expect(within(panel).getByText("검토 표시 1개")).toBeTruthy();
    let resolve!: (response: Response) => void;
    vi.mocked(fetch).mockImplementationOnce(() => new Promise(done => { resolve = done; }));
    fireEvent.click(screen.getByRole("button", { name: "시험 제출" }));
    fireEvent.click(screen.getByRole("button", { name: "제출하고 결과 보기" }));
    const toggle = screen.getByRole("button", { name: "나중에 검토" });
    expect(toggle).toHaveProperty("disabled", true); fireEvent.click(toggle);
    expect(within(panel).getByRole("button", { name: "다음 검토 표시로 이동" })).toHaveProperty("disabled", true);
    expect(toggle.getAttribute("aria-pressed")).toBe("true");
    const body = submittedBody(); expect(body.answers.map((entry: { choice: number | null }) => entry.choice)).toEqual([0, null, null, null, null]);
    expect(Object.keys(body).sort()).toEqual(["answers", "assessmentId"]);
    await act(async () => { resolve(Response.json(store.submit(id, owner, body))); });
    expect(router.push).toHaveBeenCalledOnce(); expect(sessionStorage.getItem(`securitylearning-demo-marks-v1:${id}`)).toBeNull();
  });
  it("discards only this attempt's marks and starts the next attempt without old flags", async () => {
    await start(); const id = sessionStorage.getItem("securitylearning-demo-active-v1")!;
    sessionStorage.setItem("securitylearning-demo-marks-v1:other-attempt", '["item-2"]');
    fireEvent.click(screen.getByRole("button", { name: "나중에 검토" }));
    fireEvent.click(screen.getByRole("button", { name: "이 시도 나가기" }));
    fireEvent.click(screen.getByRole("button", { name: "답안 지우고 나가기" }));
    expect(sessionStorage.getItem(`securitylearning-demo-marks-v1:${id}`)).toBeNull();
    expect(sessionStorage.getItem("securitylearning-demo-marks-v1:other-attempt")).toBe('["item-2"]');
    expect(store.get(id, owner).status).toBe("in-progress");
    fireEvent.click(screen.getByRole("button", { name: /보안 기초 점검/ })); fireEvent.click(screen.getByRole("button", { name: "데모 시작" }));
    await screen.findByText("문제 1 / 5"); const panel = check();
    expect(within(panel).getByText("검토 표시 0개")).toBeTruthy();
    expect(within(panel).getByRole("button", { name: "다음 검토 표시로 이동" })).toHaveProperty("disabled", true);
    expect(fetch).toHaveBeenCalledTimes(2); expect(router.push).not.toHaveBeenCalled();
  });
  it.each(["{", '["item-1",false]', JSON.stringify(Array(6).fill("item-1"))])("ignores a malformed or over-count saved mark list (%s)", async raw => {
    const view = await start(), id = sessionStorage.getItem("securitylearning-demo-active-v1")!;
    sessionStorage.setItem(`securitylearning-demo-marks-v1:${id}`, raw); view.unmount();
    render(<ExamSession canonicalQuestions={questions()}/>); await screen.findByText("문제 1 / 5");
    const panel = check(); expect(within(panel).getByText("검토 표시 0개")).toBeTruthy();
    expect(within(panel).getByRole("button", { name: "다음 검토 표시로 이동" })).toHaveProperty("disabled", true);
    expect(fetch).toHaveBeenCalledTimes(2); expect(localStorage.getItem("security-learning-state")).toBeNull();
  });
});

describe("exam answer check and clearing", () => {
  it("counts choice zero as answered and exposes only response status without grading or learning-state writes", async () => {
    await start();
    expect(screen.getByText("응답 0 / 5 · 미응답 5")).toBeTruthy();
    fireEvent.click(screen.getAllByRole("radio")[0]);
    const panel = check();
    expect(screen.getByText("응답 1 / 5 · 미응답 4")).toBeTruthy();
    expect(within(panel).getByRole("button", { name: "1번 문제 보기 · 응답" })).toBeTruthy();
    expect(within(panel).getAllByRole("button", { name: /번 문제 보기/ })).toHaveLength(5);
    expect(panel.textContent).not.toMatch(/정답|오답|해설/);
    expect(fetch).toHaveBeenCalledTimes(1);
    expect(localStorage.getItem("security-learning-state")).toBeNull();
  });
  it("keeps repeated questions separate and clears only the current item", async () => {
    await start(true);
    fireEvent.click(screen.getAllByRole("radio")[0]);
    const panel = check();
    fireEvent.click(within(panel).getByRole("button", { name: "6번 문제 보기 · 미응답" }));
    expect(screen.getByText("문제 6 / 8")).toBeTruthy();
    fireEvent.click(screen.getAllByRole("radio")[1]);
    expect(screen.getByText("응답 2 / 8 · 미응답 6")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "선택 지우기" }));
    expect(screen.getByText("응답 1 / 8 · 미응답 7")).toBeTruthy();
    fireEvent.click(within(panel).getByRole("button", { name: "1번 문제 보기 · 응답" }));
    expect(screen.getAllByRole("radio")[0]).toHaveProperty("checked", true);
    const id = sessionStorage.getItem("securitylearning-demo-active-v1");
    expect(JSON.parse(sessionStorage.getItem(`securitylearning-demo-answers-v1:${id}`)!)).toEqual({ "item-1": 0 });
  });
  it("restores a cleared item as unanswered after remounting the same owned attempt", async () => {
    const view = await start();
    fireEvent.click(screen.getAllByRole("radio")[0]);
    fireEvent.click(screen.getByRole("button", { name: "선택 지우기" }));
    expect(screen.getByRole("button", { name: "선택 지우기" })).toHaveProperty("disabled", true);
    const id = sessionStorage.getItem("securitylearning-demo-active-v1");
    view.unmount(); render(<ExamSession canonicalQuestions={questions()}/>);
    await screen.findByText("문제 1 / 5");
    expect(screen.getAllByRole("radio").every(option => !(option as HTMLInputElement).checked)).toBe(true);
    expect(screen.getByText("응답 0 / 5 · 미응답 5")).toBeTruthy();
    expect(sessionStorage.getItem("securitylearning-demo-active-v1")).toBe(id);
    expect(fetch).toHaveBeenCalledTimes(2);
  });
  it("submits a cleared choice as null while retaining another item's selected choice", async () => {
    await start(); fireEvent.click(screen.getAllByRole("radio")[0]);
    fireEvent.click(screen.getByRole("button", { name: "선택 지우기" }));
    fireEvent.click(screen.getByRole("button", { name: "2번 문제로 이동" }));
    fireEvent.click(screen.getAllByRole("radio")[1]);
    fireEvent.click(screen.getByRole("button", { name: "시험 제출" }));
    fireEvent.click(screen.getByRole("button", { name: "제출하고 결과 보기" }));
    await waitFor(() => expect(router.push).toHaveBeenCalledOnce());
    expect(submittedBody().answers.map((item: { choice: number | null }) => item.choice)).toEqual([null, 1, null, null, null]);
    expect(JSON.parse(localStorage.getItem("security-learning-state")!).demoHistory[0].correct).toBe(1);
  });
  it("keeps clearing usable in memory when sessionStorage writes are denied", async () => {
    await start();
    fireEvent.click(screen.getAllByRole("radio")[0]);
    const original = Storage.prototype.setItem;
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(function(this: Storage, key, value) {
      if (this === sessionStorage) throw new DOMException("denied", "SecurityError");
      original.call(this, key, value);
    });
    fireEvent.click(screen.getByRole("button", { name: "선택 지우기" }));
    expect(screen.getByText("응답 0 / 5 · 미응답 5")).toBeTruthy();
    expect(screen.getByRole("status").textContent).toContain("새로고침하면 마지막 변경을 잃을 수 있습니다");
    expect(screen.queryByText(/새로고침하면 이 탭에 저장된 답안을 복구합니다/)).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "시험 제출" }));
    fireEvent.click(screen.getByRole("button", { name: "제출하고 결과 보기" }));
    await waitFor(() => expect(router.push).toHaveBeenCalledOnce());
    expect(submittedBody().answers.every((item: { choice: number | null }) => item.choice === null)).toBe(true);
  });
  it("disables checking, clearing and review navigation while submission is pending", async () => {
    await start(); fireEvent.click(screen.getAllByRole("radio")[0]); const panel = check();
    let resolve!: (response: Response) => void;
    vi.mocked(fetch).mockImplementationOnce(() => new Promise(done => { resolve = done; }));
    fireEvent.click(screen.getByRole("button", { name: "시험 제출" }));
    fireEvent.click(screen.getByRole("button", { name: "제출하고 결과 보기" }));
    expect(screen.getByRole("button", { name: "점검 닫기" })).toHaveProperty("disabled", true);
    expect(screen.getByRole("button", { name: "선택 지우기" })).toHaveProperty("disabled", true);
    expect(within(panel).getAllByRole("button").every(button => (button as HTMLButtonElement).disabled)).toBe(true);
    const id = sessionStorage.getItem("securitylearning-demo-active-v1")!;
    const body = submittedBody();
    await act(async () => { resolve(Response.json(store.submit(id, owner, body))); });
    await waitFor(() => expect(router.push).toHaveBeenCalledOnce());
    expect(body.answers[0].choice).toBe(0);
    expect(fetch).toHaveBeenCalledTimes(2);
  });
  it("shows all answered without claiming correctness and closes the optional panel without submitting", async () => {
    await start();
    for (let i = 1; i <= 5; i++) {
      fireEvent.click(screen.getByRole("button", { name: `${i}번 문제로 이동` })); fireEvent.click(screen.getAllByRole("radio")[0]);
    }
    const panel = check();
    expect(screen.getByText("응답 5 / 5 · 미응답 0")).toBeTruthy();
    expect(within(panel).getByText("미응답 문항이 없습니다.")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "점검 닫기" }));
    expect(screen.queryByRole("region", { name: "제출 전 답안 점검" })).toBeNull();
    expect(screen.getByRole("button", { name: "답안 점검" }).getAttribute("aria-expanded")).toBe("false");
    expect(fetch).toHaveBeenCalledTimes(1); expect(router.push).not.toHaveBeenCalled();
  });
});
