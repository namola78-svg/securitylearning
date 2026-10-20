import { describe, it } from "vitest";
import assert from "node:assert/strict";
import { classifyEofTransportLog } from "../scripts/demo-eof-log-contract.mjs";

const id = "40094b20-2ada-423b-817b-446d60d418c3";
const other = "3e28a242-6915-46d2-886e-5ddc4ebf75d6";
const hash = "a".repeat(64);
function fixture() {
  const socket = { requestId: id, pid: 2703, serverId: 1, localPort: 35383, remotePort: 37864, statusCode: 200, headersSent: false };
  const requestUrl = `http://localhost:35383/api/demo/assessments/attempts?lifecycle_probe=${id}`;
  return {
    correlation: { required: true, requestId: id, clientStatus: 400, status: "MISMATCH", logMatches: [{ line: ` POST /api/demo/assessments/attempts?lifecycle_probe=${id} 200 in 18ms`, status: 200 }] },
    testCase: { id: "premature-eof", requestId: id, requestUrl, closed: true, status: 400, wire: "HTTP/1.1 400 Bad Request\r\nConnection: close\r\n\r\n" },
    expectedHookSha256: hash, runtimeNode: "v24.21.0",
    trace: { enabled: true, captureStatus: "CAPTURED", hookSourceSha256: hash, events: [
      { event: "hook-ready", pid: 2703, node: "v24.21.0", hookSourceSha256: hash },
      { ...socket, event: "request", writableFinished: false, clientErrorListeners: 0 },
      { ...socket, event: "client-error", code: "HPE_INVALID_EOF_STATE", handled: false, socketWritable: true },
      { ...socket, event: "response-close", writableFinished: false },
    ] },
  };
}
const event = (input, name) => input.trace.events.find(row => row.event === name);
const rejectCases = [
  ["actual wire success", f => { f.testCase.wire = "HTTP/1.1 200 OK\r\n\r\n"; }],
  ["reported client success", f => { f.correlation.clientStatus = 200; }],
  ["wrong case", f => { f.testCase.id = "healthy-after"; }],
  ["open connection", f => { f.testCase.closed = false; }],
  ["different case ID", f => { f.testCase.requestId = other; }],
  ["different query marker", f => { f.testCase.requestUrl = f.testCase.requestUrl.replace(id, other); }],
  ["duplicate query marker", f => { f.testCase.requestUrl += `&lifecycle_probe=${id}`; }],
  ["missing log", f => { f.correlation.logMatches = []; }],
  ["duplicate log", f => { f.correlation.logMatches.push(f.correlation.logMatches[0]); }],
  ["unrelated log line", f => { f.correlation.logMatches[0].line = f.correlation.logMatches[0].line.replace(id, other); }],
  ["unexpected logged error", f => { f.correlation.logMatches[0].status = 500; }],
  ["rewritten raw comparison", f => { f.correlation.status = "MATCH"; }],
  ["not required bypass", f => { f.correlation.required = false; }],
  ["disabled trace", f => { f.trace.enabled = false; }],
  ["capture failure", f => { f.trace.captureStatus = "FAIL"; }],
  ["wrong trace source", f => { f.trace.hookSourceSha256 = "b".repeat(64); }],
  ["wrong preload source", f => { event(f, "hook-ready").hookSourceSha256 = "b".repeat(64); }],
  ["wrong runtime", f => { event(f, "hook-ready").node = "v24.19.0"; }],
  ["unbound observer PID", f => { event(f, "hook-ready").pid = 999; }],
  ["missing parser event", f => { f.trace.events = f.trace.events.filter(row => row.event !== "client-error"); }],
  ["different parser request", f => { event(f, "client-error").requestId = other; }],
  ["custom handler", f => { event(f, "client-error").handled = true; }],
  ["registered error listener", f => { event(f, "request").clientErrorListeners = 1; }],
  ["different parser error", f => { event(f, "client-error").code = "HPE_HEADER_OVERFLOW"; }],
  ["nonwritable socket", f => { event(f, "client-error").socketWritable = false; }],
  ["sent headers", f => { event(f, "response-close").headersSent = true; }],
  ["finished response", f => { event(f, "response-close").writableFinished = true; }],
  ["changed response object status", f => { event(f, "response-close").statusCode = 500; }],
  ["different socket", f => { event(f, "response-close").remotePort += 1; }],
  ["undefined server identity", f => { for (const row of f.trace.events) delete row.serverId; }],
  ["ambiguous request event", f => { f.trace.events.push({ ...event(f, "request") }); }],
  ["unexpected response finish", f => { f.trace.events.push({ ...event(f, "response-close"), event: "response-finish" }); }],
];

describe("EOF transport and response log contract", () => {
  it("retains 400/200 MISMATCH while proving the parser rejection", () => {
    const input = fixture(), result = classifyEofTransportLog(input);
    assert.equal(result.verification, "PASS");
    assert.equal(result.rawComparison, "MISMATCH");
    assert.equal(input.correlation.status, "MISMATCH");
    assert.equal(result.transportStatus, 400);
    assert.equal(result.loggedStatus, 200);
  });
  it("accepts a matching 400 log only with the same parser evidence", () => {
    const input = fixture();
    input.correlation.status = "MATCH";
    input.correlation.logMatches[0] = { line: ` POST /api/demo/assessments/attempts?lifecycle_probe=${id} 400 in 18ms`, status: 400 };
    const result = classifyEofTransportLog(input);
    assert.equal(result.verification, "PASS");
    assert.equal(result.classification, "TRANSPORT_AND_LOG_MATCH");
  });
  for (const [name, mutate] of rejectCases) it(`fails closed: ${name}`, () => {
    const input = fixture(); mutate(input);
    assert.equal(classifyEofTransportLog(input).verification, "FAIL");
  });
});
