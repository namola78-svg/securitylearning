import type { DemoAnswer, DemoAttempt, DemoResult } from "./demo-assessment";
import { DEMO_CREATION_HEADER, isDemoCreationToken, type DemoCreation } from "./demo-creation";

const root = "/api/demo/assessments/attempts";
class DemoHttpError extends Error {
  constructor(readonly status: number, message: string) { super(message); }
}
export class DemoCapacityError extends DemoHttpError {
  constructor() { super(503, "새 데모를 만들 수 있는 한도에 도달했습니다. 기존 시도나 최근 제출 기록을 확인해 주세요."); }
}
export class DemoAttemptUnavailableError extends DemoHttpError {
  constructor() { super(404, "이 데모 시도를 찾을 수 없습니다. 만료되었거나 서버가 재시작됐거나 이 브라우저의 접근 정보가 없을 수 있습니다."); }
}
export async function demoRequest<T>(path: string, body?: unknown, signal?: AbortSignal, creationToken?: string): Promise<T> {
  const controller = new AbortController();
  const abort = () => controller.abort();
  if (signal?.aborted) abort();
  signal?.addEventListener("abort", abort, { once: true });
  const timeout = setTimeout(abort, 15_000);
  try {
    const response = await fetch(`${root}${path}`, {
      method: body === undefined ? "GET" : "POST", credentials: "same-origin", cache: "no-store", signal: controller.signal,
      ...(body === undefined ? {} : { headers: { "Content-Type": "application/json", ...(creationToken ? { [DEMO_CREATION_HEADER]: creationToken } : {}) }, body: JSON.stringify(body) }),
    });
    if (!response.ok) {
      if (path === "" && body !== undefined && response.status === 503 && response.headers.get("X-Demo-Error") === "DEMO_CAPACITY_REACHED") {
        throw new DemoCapacityError();
      }
      if (response.status === 404) throw new DemoAttemptUnavailableError();
      if (path === "" && response.status === 409 && response.headers.get("X-Demo-Error") === "DEMO_CREATION_CONFLICT") throw new DemoHttpError(409, "같은 복구 요청에 다른 데모가 지정됐습니다. 새 데모를 선택해 주세요.");
      if (response.status === 409) throw new DemoHttpError(409, "이미 제출된 시도입니다. 저장된 결과를 다시 조회해 주세요.");
      if (response.status === 503) throw new DemoHttpError(503, "데모 저장소를 사용할 수 없습니다. 잠시 후 새 데모를 시작해 주세요.");
      throw new DemoHttpError(response.status, "데모 요청을 처리하지 못했습니다. 답안은 유지됩니다. 다시 시도해 주세요.");
    }
    return await response.json() as T;
  } catch (error) {
    if (error instanceof DemoHttpError || signal?.aborted) throw error;
    throw new Error(creationToken
      ? "생성 응답을 확인하지 못했습니다. 이 화면에서 다시 시도해 주세요. 생성된 시도가 아직 남아 있으면 이어서 확인합니다. 새로고침하거나 서버가 재시작되면 새 시도가 만들어질 수 있습니다."
      : "서버 응답을 확인하지 못했습니다. 답안은 유지됩니다. 연결을 확인한 뒤 다시 시도해 주세요.");
  } finally {
    clearTimeout(timeout);
    signal?.removeEventListener("abort", abort);
    // Release unread error bodies too; clearing the timer alone leaves fetch active.
    controller.abort();
  }
}
export function startDemoAttempt(assessmentId: string, creation?: DemoCreation) {
  if (creation && (creation.assessmentId !== assessmentId || !isDemoCreationToken(creation.token))) throw new Error("생성 복구 요청이 선택한 데모와 일치하지 않습니다.");
  return demoRequest<DemoAttempt>("", { assessmentId }, undefined, creation?.token);
}
export const readDemoAttempt = (attemptId: string, signal?: AbortSignal) => demoRequest<DemoAttempt | DemoResult>(`/${encodeURIComponent(attemptId)}`, undefined, signal);
export async function submitDemoAttempt(attempt: DemoAttempt, answers: DemoAnswer[]): Promise<DemoResult> {
  try {
    return await demoRequest<DemoResult>(`/${encodeURIComponent(attempt.attemptId)}/submit`, { assessmentId: attempt.assessmentId, answers });
  } catch (error) {
    // A missing/unreadable response or 5xx does not establish whether the POST committed.
    // Never retry the mutation automatically or hide an explicit validation/ownership rejection.
    if (error instanceof DemoHttpError && error.status < 500) throw error;
    try {
      const current = await readDemoAttempt(attempt.attemptId);
      if (current.status === "submitted" && current.attemptId === attempt.attemptId && current.assessmentId === attempt.assessmentId) return current;
    } catch { /* The owned server read still enforces current eligibility; no local result fallback. */ }
    throw error;
  }
}

const activeKey = "securitylearning-demo-active-v1";
const draftKey = (id: string) => `securitylearning-demo-answers-v1:${id}`;
const positionKey = (id: string) => `securitylearning-demo-position-v1:${id}`;
const marksKey = (id: string) => `securitylearning-demo-marks-v1:${id}`;
export function activeDemoId(): string | null {
  try { return sessionStorage.getItem(activeKey); } catch { return null; }
}
export function rememberDemo(attemptId: string) {
  try { sessionStorage.setItem(activeKey, attemptId); } catch { /* This tab can continue without refresh recovery. */ }
}
export function forgetDemo(attemptId: string) {
  try {
    if (sessionStorage.getItem(activeKey) === attemptId) sessionStorage.removeItem(activeKey);
    sessionStorage.removeItem(draftKey(attemptId));
    sessionStorage.removeItem(positionKey(attemptId));
    sessionStorage.removeItem(marksKey(attemptId));
  } catch { /* Best effort display convenience only. */ }
}
export function readDemoAnswers(attempt: DemoAttempt): Record<string, number> {
  try {
    const raw: unknown = JSON.parse(sessionStorage.getItem(draftKey(attempt.attemptId)) ?? "{}");
    if (!raw || typeof raw !== "object" || Array.isArray(raw)) return {};
    return Object.fromEntries(attempt.items.flatMap(item => {
      const choice = (raw as Record<string, unknown>)[item.itemId];
      return typeof choice === "number" && Number.isInteger(choice) && choice >= 0 && choice < item.options.length ? [[item.itemId, choice]] : [];
    }));
  } catch { return {}; }
}
export function rememberDemoAnswers(attemptId: string, answers: Record<string, number>) {
  try { sessionStorage.setItem(draftKey(attemptId), JSON.stringify(answers)); return true; }
  catch { return false; /* In-memory answers remain usable; callers can explain refresh limitations. */ }
}
export function readDemoPosition(attempt: DemoAttempt): number {
  try {
    // Use only an item from the freshly authorized server manifest, never local content or an index.
    const itemId = sessionStorage.getItem(positionKey(attempt.attemptId));
    return Math.max(0, attempt.items.findIndex(item => item.itemId === itemId));
  } catch { return 0; }
}
export function rememberDemoPosition(attemptId: string, itemId: string) {
  try { sessionStorage.setItem(positionKey(attemptId), itemId); }
  catch { /* Navigation remains usable; restoring the position is best effort. */ }
}
export function readDemoMarks(attempt: DemoAttempt): string[] {
  try {
    const saved = sessionStorage.getItem(marksKey(attempt.attemptId)) ?? "[]";
    if (saved.length > 2048) return [];
    const raw: unknown = JSON.parse(saved);
    if (!Array.isArray(raw) || raw.length > attempt.items.length || raw.some(id => typeof id !== "string")) return [];
    // Local marks supply no content or authority; normalize against the fresh owned manifest.
    return attempt.items.filter(item => raw.includes(item.itemId)).map(item => item.itemId);
  } catch { return []; }
}
export function rememberDemoMarks(attemptId: string, itemIds: string[]): boolean {
  try { sessionStorage.setItem(marksKey(attemptId), JSON.stringify(itemIds)); return true; }
  catch { return false; }
}
