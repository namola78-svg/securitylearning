import { describe, it } from "vitest";
import assert from "node:assert/strict";
import { classifyEofTransportLog, classifyHealthyResponseLog } from "../scripts/demo-eof-log-contract.mjs";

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
  for (const status of [200, 201, 401, 403, 408, 413, 500, 503]) it(`rejects actual EOF HTTP ${status} even with internally consistent status evidence`, () => {
    const input = fixture();
    input.testCase.status = input.correlation.clientStatus = status;
    input.testCase.wire = `HTTP/1.1 ${status} Unexpected\r\n\r\n`;
    input.correlation.status = "MATCH";
    input.correlation.logMatches[0] = { line: ` POST /api/demo/assessments/attempts?lifecycle_probe=${id} ${status} in 18ms`, status };
    assert.equal(classifyEofTransportLog(input).verification, "FAIL");
  });
});

function healthyFixture() {
  const input = fixture();
  input.testCase = { id: "healthy-after", requestId: id, requestUrl: input.testCase.requestUrl, responseUrl: input.testCase.requestUrl, status: 201, bodyComplete: true };
  input.correlation = { required: true, requestId: id, clientStatus: 201, status: "MATCH", logMatches: [{ line: ` POST /api/demo/assessments/attempts?lifecycle_probe=${id} 201 in 79ms`, status: 201 }] };
  const completed = { ...event(input, "request"), statusCode: 201, headersSent: true, writableFinished: true };
  input.trace.events = [event(input, "hook-ready"), event(input, "request"), { ...completed, event: "response-finish" }, { ...completed, event: "response-close" }];
  return input;
}
const healthyRejectCases = [
  ["EOF case in healthy verifier", f => { f.testCase.id = "premature-eof"; }],
  ["incomplete client body", f => { f.testCase.bodyComplete = false; }],
  ["different case marker", f => { f.testCase.requestId = other; }],
  ["duplicate query marker", f => { f.testCase.requestUrl += `&lifecycle_probe=${id}`; f.testCase.responseUrl = f.testCase.requestUrl; }],
  ["redirected response", f => { f.testCase.responseUrl = f.testCase.responseUrl.replace(id, other); }],
  ["client status change", f => { f.testCase.status = 200; }],
  ["reported status change", f => { f.correlation.clientStatus = 200; }],
  ["raw mismatch", f => { f.correlation.status = "MISMATCH"; }],
  ["EOF log exception reused", f => { f.correlation.logMatches[0] = { line: ` POST /api/demo/assessments/attempts?lifecycle_probe=${id} 200 in 18ms`, status: 200 }; }],
  ["missing healthy log", f => { f.correlation.logMatches = []; }],
  ["duplicate healthy log", f => { f.correlation.logMatches.push(f.correlation.logMatches[0]); }],
  ["different healthy log marker", f => { f.correlation.logMatches[0].line = f.correlation.logMatches[0].line.replace(id, other); }],
  ["log check bypass", f => { f.correlation.required = false; }],
  ["disabled observer", f => { f.trace.enabled = false; }],
  ["failed capture", f => { f.trace.captureStatus = "FAIL"; }],
  ["wrong source", f => { f.trace.hookSourceSha256 = "b".repeat(64); }],
  ["wrong observer PID", f => { event(f, "hook-ready").pid += 1; }],
  ["wrong runtime", f => { event(f, "hook-ready").node = "v24.19.0"; }],
  ["missing finish", f => { f.trace.events = f.trace.events.filter(row => row.event !== "response-finish"); }],
  ["duplicate finish", f => { f.trace.events.push({ ...event(f, "response-finish") }); }],
  ["missing close", f => { f.trace.events = f.trace.events.filter(row => row.event !== "response-close"); }],
  ["parser failure on healthy socket", f => { f.trace.events.push({ ...event(f, "request"), event: "client-error", code: "HPE_INVALID_EOF_STATE" }); }],
  ["wrong socket", f => { event(f, "response-finish").remotePort += 1; }],
  ["close before finish", f => { [f.trace.events[2], f.trace.events[3]] = [f.trace.events[3], f.trace.events[2]]; }],
  ["unfinished server response", f => { event(f, "response-close").writableFinished = false; }],
  ["unsent server headers", f => { event(f, "response-finish").headersSent = false; }],
  ["default response status retained", f => { event(f, "response-finish").statusCode = 200; }],
];

describe("completed healthy response contract", () => {
  it("requires completed client body, server finish and close at 201, and exact log parity", () => {
    const input = healthyFixture(), result = classifyHealthyResponseLog(input);
    assert.equal(result.verification, "PASS");
    assert.equal(result.classification, "COMPLETED_APPLICATION_RESPONSE");
    assert.equal(result.rawComparison, "MATCH");
  });
  for (const [name, mutate] of healthyRejectCases) it(`fails closed: ${name}`, () => {
    const input = healthyFixture(); mutate(input);
    const result = classifyHealthyResponseLog(input);
    assert.equal(result.verification, "FAIL");
    assert.equal(result.classification, "UNVERIFIED_HEALTHY_RESPONSE");
  });
  for (const status of [200, 400, 401, 403, 408, 413, 500, 503]) it(`rejects healthy HTTP ${status} even if client, log and completed server response agree`, () => {
    const input = healthyFixture();
    input.testCase.status = input.correlation.clientStatus = status;
    input.correlation.logMatches[0] = { line: ` POST /api/demo/assessments/attempts?lifecycle_probe=${id} ${status} in 79ms`, status };
    event(input, "response-finish").statusCode = event(input, "response-close").statusCode = status;
    assert.equal(classifyHealthyResponseLog(input).verification, "FAIL");
  });
});

