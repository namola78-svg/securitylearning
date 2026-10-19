import type { DemoAnswer, DemoAttempt, DemoResult } from "./demo-assessment";

const root = "/api/demo/assessments/attempts";
export async function demoRequest<T>(path: string, body?: unknown, signal?: AbortSignal): Promise<T> {
  const response = await fetch(`${root}${path}`, {
    method: body === undefined ? "GET" : "POST", credentials: "same-origin", cache: "no-store", signal,
    ...(body === undefined ? {} : { headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }),
  });
  if (!response.ok) {
    if (response.status === 404) throw new Error("이 데모 시도를 찾을 수 없습니다. 만료되었거나 서버가 재시작됐을 수 있습니다. 새 데모를 시작해 주세요.");
    if (response.status === 409) throw new Error("이미 제출된 시도입니다. 저장된 결과를 다시 조회해 주세요.");
    if (response.status === 503) throw new Error("데모 저장소를 사용할 수 없습니다. 잠시 후 새 데모를 시작해 주세요.");
    throw new Error("데모 요청을 처리하지 못했습니다. 답안은 유지됩니다. 다시 시도해 주세요.");
  }
  return response.json() as Promise<T>;
}
export const startDemoAttempt = (assessmentId: string) => demoRequest<DemoAttempt>("", { assessmentId });
export const readDemoAttempt = (attemptId: string, signal?: AbortSignal) => demoRequest<DemoAttempt | DemoResult>(`/${encodeURIComponent(attemptId)}`, undefined, signal);
export const submitDemoAttempt = (attempt: DemoAttempt, answers: DemoAnswer[]) =>
  demoRequest<DemoResult>(`/${encodeURIComponent(attempt.attemptId)}/submit`, { assessmentId: attempt.assessmentId, answers });

const activeKey = "securitylearning-demo-active-v1";
const draftKey = (id: string) => `securitylearning-demo-answers-v1:${id}`;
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
  try { sessionStorage.setItem(draftKey(attemptId), JSON.stringify(answers)); } catch { /* In-memory answers remain usable. */ }
}
