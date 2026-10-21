import "server-only";
import { randomUUID } from "node:crypto";
import { NextRequest, NextResponse } from "next/server";
import { isSameOriginReferer } from "@/lib/safe-return-path";
import { DEMO_CREATION_HEADER, isDemoCreationToken } from "@/lib/demo-creation";
import { demoAttemptStore, DemoError, DEMO_TTL_MS, exactKeys, isObject } from "./demo-attempt-store";

export const DEMO_SESSION_COOKIE = "securitylearning-demo-session";
const attemptCookieName = (id: string) => `securitylearning-demo-attempt-${id}`;
const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;
const maxBodyBytes = 4096;
// Total body-read deadline, independent of the client's 15-second request timeout.
const bodyReadTimeoutMs = 10_000;
const headers = { "Cache-Control": "private, no-store", "X-Robots-Tag": "noindex, nofollow", "Vary": "Cookie" };
function reply(value: unknown, status = 200) {
  const response = NextResponse.json(value, { status, headers });
  const reader = response.body!.getReader();
  // Next 16.4's writer can await `finish` after a backpressured, already-closed
  // JSON source loses its connection. Defer EOF until the next downstream read
  // so abort can cancel the open source instead of entering that close race.
  const body = new ReadableStream<Uint8Array>({
    async pull(controller) {
      try {
        const { done, value } = await reader.read();
        if (done) { reader.releaseLock(); controller.close(); }
        else controller.enqueue(value);
      } catch (error) { reader.releaseLock(); controller.error(error); }
    },
    async cancel(reason) {
      try { await reader.cancel(reason); }
      finally { reader.releaseLock(); }
    },
  }, { highWaterMark: 0 });
  return new NextResponse(body, { status, headers: response.headers });
}
function failure(error: unknown) {
  const response = error instanceof DemoError ? reply({ error: error.code }, error.status) : reply({ error: "DEMO_UNAVAILABLE" }, 503);
  // Public creation feedback without requiring clients to consume an error body.
  if (error instanceof DemoError && error.status === 503 && error.code === "DEMO_CAPACITY_REACHED") {
    response.headers.set("X-Demo-Error", "DEMO_CAPACITY_REACHED");
  }
  if (error instanceof DemoError && error.code === "DEMO_CREATION_CONFLICT") response.headers.set("X-Demo-Error", error.code);
  return response;
}
function credential(request: NextRequest, cookieName: string) {
  const value = request.cookies.get(cookieName)?.value;
  return value && uuid.test(value) ? value : undefined;
}
function sameOrigin(request: NextRequest) {
  const expected = new URL(request.url).origin;
  const header = request.headers.get("origin");
  if (header !== null) {
    // Opaque or malformed origins never fall back to Referer for this JSON API.
    try {
      const parsed = new URL(header);
      return parsed.origin === expected && parsed.pathname === "/" && !parsed.username && !parsed.password && !parsed.search && !parsed.hash;
    } catch { return false; }
  }
  return isSameOriginReferer(request.headers.get("referer"), expected);
}
async function readBody(request: NextRequest): Promise<unknown> {
  if (!sameOrigin(request)) throw new DemoError(403, "ORIGIN_REJECTED");
  if (request.headers.get("content-type")?.split(";")[0].trim().toLowerCase() !== "application/json") {
    throw new DemoError(415, "JSON_REQUIRED");
  }
  const length = request.headers.get("content-length");
  if (length && (!/^\d+$/.test(length) || Number(length) > maxBodyBytes)) throw new DemoError(413, "BODY_TOO_LARGE");
  const reader = request.body?.getReader();
  if (!reader) throw new DemoError(400, "INVALID_JSON");
  let completed = false;
  let interrupt!: (error: DemoError) => void;
  const interrupted = new Promise<never>((_resolve, reject) => { interrupt = reject; });
  const abort = () => interrupt(new DemoError(400, "REQUEST_ABORTED"));
  const timeout = setTimeout(() => interrupt(new DemoError(408, "BODY_READ_TIMEOUT")), bodyReadTimeoutMs);
  request.signal.addEventListener("abort", abort, { once: true });
  try {
    // AbortSignal does not itself cancel an arbitrary Request body stream.
    if (request.signal.aborted) throw new DemoError(400, "REQUEST_ABORTED");
    const consume = async () => {
      const chunks: Uint8Array[] = [];
      let size = 0;
      for (;;) {
        const { done, value } = await reader.read();
        if (done) break;
        size += value.byteLength;
        if (size > maxBodyBytes) throw new DemoError(413, "BODY_TOO_LARGE");
        chunks.push(value);
      }
      const bytes = new Uint8Array(size);
      let offset = 0;
      for (const chunk of chunks) { bytes.set(chunk, offset); offset += chunk.byteLength; }
      return JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes));
    };
    const body = await Promise.race([consume(), interrupted]);
    if (request.signal.aborted) throw new DemoError(400, "REQUEST_ABORTED");
    completed = true;
    return body;
  } catch (error) {
    if (error instanceof DemoError) throw error;
    throw new DemoError(400, "INVALID_JSON");
  } finally {
    clearTimeout(timeout);
    request.signal.removeEventListener("abort", abort);
    // Cancel pending reads, but never let slow/rejected source cleanup hold the response.
    // In the Node adapter this may close the transport before an error can be delivered.
    if (!completed) void reader.cancel().catch(() => {});
    reader.releaseLock();
  }
}
export async function createAttempt(request: NextRequest) {
  try {
    const body = await readBody(request);
    if (!isObject(body) || !exactKeys(body, ["assessmentId"]) || typeof body.assessmentId !== "string" || body.assessmentId.length > 80) {
      throw new DemoError(400, "INVALID_ASSESSMENT");
    }
    const token = request.headers.get(DEMO_CREATION_HEADER);
    if (token !== null && !isDemoCreationToken(token)) throw new DemoError(400, "INVALID_CREATION_TOKEN");
    const group = credential(request, DEMO_SESSION_COOKIE) ?? randomUUID();
    const proposedAccess = randomUUID();
    const creation = token === null
      ? { attempt: demoAttemptStore.create(body.assessmentId, group, proposedAccess), owner: group, accessKey: proposedAccess, replayed: false }
      : demoAttemptStore.createRecoverable(body.assessmentId, group, proposedAccess, token);
    const { attempt, accessKey, owner: session } = creation;
    const response = reply(attempt, creation.replayed ? 200 : 201);
    if (creation.replayed) response.headers.set("X-Demo-Creation-Replayed", "1");
    // The shared cookie groups capacity only. Concurrent initial responses can replace it.
    response.cookies.set(DEMO_SESSION_COOKIE, session, { httpOnly: true, sameSite: "strict", secure: process.env.NODE_ENV === "production", path: "/" });
    // A distinct capability per attempt keeps that replacement from invalidating a sibling tab.
    response.cookies.set(attemptCookieName(attempt.attemptId), accessKey, {
      httpOnly: true, sameSite: "strict", secure: process.env.NODE_ENV === "production",
      path: `/api/demo/assessments/attempts/${attempt.attemptId}`,
      maxAge: creation.replayed ? Math.max(0, Math.ceil((Date.parse(attempt.expiresAt) - Date.now()) / 1000)) : DEMO_TTL_MS / 1000,
    });
    return response;
  } catch (error) { return failure(error); }
}
export async function getAttempt(request: NextRequest, attemptId: string) {
  try {
    if (!uuid.test(attemptId)) throw new DemoError(404, "ATTEMPT_UNAVAILABLE");
    return reply(demoAttemptStore.get(attemptId, credential(request, attemptCookieName(attemptId))));
  } catch (error) { return failure(error); }
}
export async function submitAttempt(request: NextRequest, attemptId: string) {
  try {
    const body = await readBody(request);
    if (!uuid.test(attemptId)) throw new DemoError(404, "ATTEMPT_UNAVAILABLE");
    return reply(demoAttemptStore.submit(attemptId, credential(request, attemptCookieName(attemptId)), body));
  } catch (error) { return failure(error); }
}
