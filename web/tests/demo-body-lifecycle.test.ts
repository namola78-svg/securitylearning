// @vitest-environment node
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";
import { getEventListeners } from "node:events";
import { createAttempt, submitAttempt } from "@/lib/server/demo-assessment-http";
import { demoAttemptStore } from "@/lib/server/demo-attempt-store";

const base = "https://demo.example";
const deadline = 10_000;
const encoder = new TextEncoder();
const valid = '{"assessmentId":"quiz-q-1"}';
const controllers: ReadableStreamDefaultController<Uint8Array>[] = [];
function streamRequest(cancel: UnderlyingSource<Uint8Array>["cancel"] = vi.fn(), signal?: AbortSignal) {
  let input!: ReadableStreamDefaultController<Uint8Array>;
  const body = new ReadableStream<Uint8Array>({ start(controller) { input = controller; controllers.push(controller); }, cancel });
  const request = new NextRequest(`${base}/api/demo/assessments/attempts`, {
    method: "POST", headers: { origin: base, "content-type": "application/json" }, body, signal,
    // Node's streamed Request constructor requires duplex; NextRequest accepts it at runtime.
    ...{ duplex: "half" as const },
  });
  return { request, input, body, cancel };
}
async function observe(pending: Promise<Response>, milliseconds = 0) {
  let response: Response | undefined;
  void pending.then(value => { response = value; });
  await vi.advanceTimersByTimeAsync(milliseconds);
  return response;
}
function expectReleased(body: ReadableStream, signal: AbortSignal) {
  expect(body.locked).toBe(false);
  expect(vi.getTimerCount()).toBe(0);
  expect(getEventListeners(signal, "abort")).toHaveLength(0);
}
const routes = [
  ["create", createAttempt],
  ["submit", (request: NextRequest) => submitAttempt(request, "00000000-0000-4000-8000-000000000001")],
] as const;
beforeEach(() => { vi.useFakeTimers(); vi.spyOn(demoAttemptStore, "create"); vi.spyOn(demoAttemptStore, "submit"); });
afterEach(async () => {
  for (const input of controllers.splice(0)) { try { input.error(new Error("test cleanup")); } catch { /* Already closed. */ } }
  await vi.advanceTimersByTimeAsync(0);
  vi.useRealTimers(); vi.restoreAllMocks();
});
function expectNoMutation() {
  expect(demoAttemptStore.create).not.toHaveBeenCalled();
  expect(demoAttemptStore.submit).not.toHaveBeenCalled();
}
async function expectFailure(response: Response | undefined, status: number, code: string) {
  expect(response, "handler must settle without waiting for more body bytes or cancel() completion").toBeDefined();
  expect(response!.status).toBe(status);
  expect(await response!.json()).toEqual({ error: code });
  expect(response!.headers.has("set-cookie")).toBe(false);
  expect(response!.headers.get("cache-control")).toContain("no-store");
  expectNoMutation();
}
describe("demo request body lifecycle", () => {
  it.each(routes)("%s bounds a stalled partial body and releases the reader", async (_name, route) => {
    const { request, input, body, cancel } = streamRequest();
    input.enqueue(encoder.encode('{"assessmentId":'));
    const pending = route(request);
    expect(await observe(pending, deadline - 1)).toBeUndefined();
    await expectFailure(await observe(pending, 1), 408, "BODY_READ_TIMEOUT");
    expect(cancel).toHaveBeenCalledOnce(); expectReleased(body, request.signal);
  });
  it("does not extend the total deadline for trickled chunks", async () => {
    const { request, input, body, cancel } = streamRequest();
    input.enqueue(encoder.encode("{"));
    const pending = createAttempt(request);
    for (let i = 0; i < 3; i++) {
      expect(await observe(pending, 3000)).toBeUndefined(); input.enqueue(encoder.encode(" "));
    }
    await expectFailure(await observe(pending, 1000), 408, "BODY_READ_TIMEOUT");
    expect(cancel).toHaveBeenCalledOnce(); expect(body.locked).toBe(false);
  });
  it.each(routes)("%s reacts to abort even when the stream itself stays open", async (_name, route) => {
    const abort = new AbortController();
    const { request, input, body, cancel } = streamRequest(vi.fn(), abort.signal);
    input.enqueue(encoder.encode("{")); const pending = route(request);
    expect(await observe(pending)).toBeUndefined(); abort.abort();
    await expectFailure(await observe(pending), 400, "REQUEST_ABORTED");
    expect(cancel).toHaveBeenCalledOnce(); expectReleased(body, request.signal);
  });
  it("does not create an attempt from an already aborted, complete body", async () => {
    const abort = new AbortController(); abort.abort();
    const { request, input, body, cancel } = streamRequest(vi.fn(), abort.signal);
    input.enqueue(encoder.encode(valid)); input.close();
    await expectFailure(await observe(createAttempt(request)), 400, "REQUEST_ABORTED");
    expect(body.locked).toBe(false); expect(cancel).toHaveBeenCalledOnce(); expect(vi.getTimerCount()).toBe(0);
  });
  it("checks cancellation before committing a body that reaches EOF in the same turn", async () => {
    const abort = new AbortController(); const { request, input, body } = streamRequest(vi.fn(), abort.signal);
    const pending = createAttempt(request); input.enqueue(encoder.encode(valid)); input.close(); abort.abort();
    await expectFailure(await observe(pending), 400, "REQUEST_ABORTED"); expect(body.locked).toBe(false);
  });
  it("accepts chunked JSON at exactly 4096 bytes without cancelling a completed reader", async () => {
    const { request, input, body, cancel } = streamRequest();
    const pending = createAttempt(request); input.enqueue(encoder.encode(valid));
    await vi.advanceTimersByTimeAsync(1000); input.enqueue(encoder.encode(" ".repeat(4096 - encoder.encode(valid).length))); input.close();
    const response = await observe(pending); expect(response!.status).toBe(201);
    expect(demoAttemptStore.create).toHaveBeenCalledOnce(); expect(cancel).not.toHaveBeenCalled();
    expectReleased(body, request.signal);
  });
  it("releases a reader whose source errors before EOF", async () => {
    const { request, input, body } = streamRequest();
    const pending = createAttempt(request); input.error(new Error("connection lost"));
    await expectFailure(await observe(pending), 400, "INVALID_JSON"); expectReleased(body, request.signal);
  });
  it("returns 413 even if source cancellation never settles", async () => {
    const cancel = vi.fn(() => new Promise<void>(() => {})); const { request, input, body } = streamRequest(cancel);
    input.enqueue(new Uint8Array(4097)); const pending = createAttempt(request);
    await expectFailure(await observe(pending), 413, "BODY_TOO_LARGE"); expect(cancel).toHaveBeenCalledOnce();
    expect(body.locked).toBe(false); expect(vi.getTimerCount()).toBe(0);
  });
  it.each(["pending", "rejected"])("returns 408 without awaiting %s source cancellation", async kind => {
    const cancel = vi.fn(() => kind === "pending" ? new Promise<void>(() => {}) : Promise.reject(new Error("cancel failed")));
    const { request, input, body } = streamRequest(cancel); input.enqueue(encoder.encode("{"));
    await expectFailure(await observe(createAttempt(request), deadline), 408, "BODY_READ_TIMEOUT");
    expect(cancel).toHaveBeenCalledOnce(); expect(body.locked).toBe(false); expect(vi.getTimerCount()).toBe(0);
  });
});
