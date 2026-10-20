import { URL } from "node:url";

export const EOF_LOG_CONTRACT = "NODE_PARSER_EOF_TRANSPORT_V1";
export const HEALTHY_LOG_CONTRACT = "COMPLETED_RESPONSE_LOG_PARITY_V1";

// The EOF exception must never apply to completed application responses.
export function classifyHealthyResponseLog({ correlation, testCase, trace, expectedHookSha256, runtimeNode }) {
  const id = correlation?.requestId;
  const events = Array.isArray(trace?.events) ? trace.events : [];
  const matching = name => events.filter(item => item.requestId === id && item.event === name);
  const requests = matching("request"), finishes = matching("response-finish"), closes = matching("response-close");
  const [request] = requests, [finish] = finishes, [close] = closes;
  const group = item => item && [item.pid, item.serverId, item.localPort, item.remotePort];
  const validGroup = item => group(item)?.every(value => Number.isInteger(value) && value > 0) === true;
  const sameGroup = [request, finish, close].every(validGroup) && JSON.stringify(group(request)) === JSON.stringify(group(finish)) && JSON.stringify(group(finish)) === JSON.stringify(group(close));
  let markerMatches = false, requestPath = null;
  try {
    const url = new URL(testCase.requestUrl);
    requestPath = url.pathname + url.search;
    markerMatches = url.searchParams.getAll("lifecycle_probe").length === 1 && url.searchParams.get("lifecycle_probe") === id && testCase.responseUrl === url.toString();
  } catch { /* Missing or malformed URL evidence fails verification. */ }
  const logMatches = Array.isArray(correlation?.logMatches) ? correlation.logMatches : [];
  const loggedStatus = logMatches.length === 1 ? logMatches[0].status : null;
  const escapedPath = requestPath?.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const exactLog = requestPath !== null && typeof logMatches[0]?.line === "string" && new RegExp(`^\\s*POST ${escapedPath} 201(?:\\s|$)`).test(logMatches[0].line);
  const checks = {
    healthyCase: testCase?.id === "healthy-after" && testCase.bodyComplete === true,
    requestIdentity: typeof id === "string" && /^[0-9a-f-]{36}$/i.test(id) && testCase?.requestId === id && markerMatches,
    actualCreatedResponse: testCase?.status === 201 && correlation?.clientStatus === 201,
    strictLogParity: correlation?.required === true && correlation.status === "MATCH" && logMatches.length === 1 && loggedStatus === 201 && exactLog,
    traceCaptured: trace?.enabled === true && trace.captureStatus === "CAPTURED",
    hookIdentity: typeof expectedHookSha256 === "string" && /^[a-f0-9]{64}$/.test(expectedHookSha256) && trace?.hookSourceSha256 === expectedHookSha256,
    initializedObserver: typeof runtimeNode === "string" && /^v[0-9]+\.[0-9]+\.[0-9]+$/.test(runtimeNode) && events.some(item => item.event === "hook-ready" && item.pid === request?.pid && item.node === runtimeNode && item.hookSourceSha256 === expectedHookSha256),
    uniqueEvents: requests.length === 1 && finishes.length === 1 && closes.length === 1 && matching("client-error").length === 0,
    sameSocketAndResponse: sameGroup,
    eventOrder: request !== undefined && finish !== undefined && close !== undefined && events.indexOf(request) < events.indexOf(finish) && events.indexOf(finish) < events.indexOf(close),
    initialResponseObject: request?.statusCode === 200 && request.headersSent === false && request.writableFinished === false,
    completedResponseObject: [finish, close].every(item => item?.statusCode === 201 && item.headersSent === true && item.writableFinished === true),
  };
  const passed = Object.values(checks).every(Boolean);
  return {
    contract: HEALTHY_LOG_CONTRACT, verification: passed ? "PASS" : "FAIL",
    classification: passed ? "COMPLETED_APPLICATION_RESPONSE" : "UNVERIFIED_HEALTHY_RESPONSE",
    transportStatus: correlation?.clientStatus ?? null, loggedStatus,
    rawComparison: correlation?.status ?? null, checks,
  };
}

// A raw status difference remains MISMATCH. Verification proves a narrow EOF path.
export function classifyEofTransportLog({ correlation, testCase, trace, expectedHookSha256, runtimeNode }) {
  const id = correlation?.requestId;
  const events = Array.isArray(trace?.events) ? trace.events : [];
  const matching = event => events.filter(item => item.requestId === id && item.event === event);
  const requests = matching("request"), errors = matching("client-error"), closes = matching("response-close");
  const [request] = requests, [error] = errors, [close] = closes;
  const group = item => item && [item.pid, item.serverId, item.localPort, item.remotePort];
  const validGroup = item => group(item)?.every(value => Number.isInteger(value) && value > 0) === true;
  const sameGroup = validGroup(request) && validGroup(error) && validGroup(close) && JSON.stringify(group(request)) === JSON.stringify(group(error)) && JSON.stringify(group(error)) === JSON.stringify(group(close));
  let markerMatches = false, requestPath = null;
  try {
    const url = new URL(testCase.requestUrl);
    requestPath = url.pathname + url.search;
    markerMatches = url.searchParams.getAll("lifecycle_probe").length === 1 && url.searchParams.get("lifecycle_probe") === id;
  } catch { /* Invalid or absent request evidence fails the contract. */ }
  const logMatches = Array.isArray(correlation?.logMatches) ? correlation.logMatches : [];
  const loggedStatus = logMatches.length === 1 ? logMatches[0].status : null;
  const escapedPath = requestPath?.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const exactLog = requestPath !== null && typeof logMatches[0]?.line === "string" && new RegExp(`^\\s*POST ${escapedPath} ${loggedStatus}(?:\\s|$)`).test(logMatches[0].line);
  const expectedRawComparison = loggedStatus === correlation?.clientStatus ? "MATCH" : "MISMATCH";
  const checks = {
    eofCase: testCase?.id === "premature-eof" && testCase.closed === true,
    requestIdentity: typeof id === "string" && /^[0-9a-f-]{36}$/i.test(id) && testCase?.requestId === id && markerMatches,
    actualTransportRejection: /^HTTP\/1\.[01] 400(?:\s|$)/.test(testCase?.wire ?? "") && testCase?.status === 400 && correlation?.clientStatus === 400,
    uniqueLog: correlation?.required === true && logMatches.length === 1,
    exactRequestLog: exactLog,
    boundedLogStatus: loggedStatus === 400 || loggedStatus === 200,
    rawComparisonRetained: correlation?.status === expectedRawComparison,
    traceCaptured: trace?.enabled === true && trace.captureStatus === "CAPTURED",
    hookIdentity: typeof expectedHookSha256 === "string" && /^[a-f0-9]{64}$/.test(expectedHookSha256) && trace?.hookSourceSha256 === expectedHookSha256,
    uniqueEvents: requests.length === 1 && errors.length === 1 && closes.length === 1 && matching("response-finish").length === 0,
    sameSocketAndResponse: sameGroup,
    initializedObserver: typeof runtimeNode === "string" && /^v[0-9]+\.[0-9]+\.[0-9]+$/.test(runtimeNode) && events.some(item => item.event === "hook-ready" && item.pid === request?.pid && item.node === runtimeNode && item.hookSourceSha256 === expectedHookSha256),
    parserEofError: error?.code === "HPE_INVALID_EOF_STATE",
    defaultParserReply: request?.clientErrorListeners === 0 && error?.handled === false && error?.socketWritable === true,
    unsentResponseObject: [request, error, close].every(item => item?.statusCode === 200 && item?.headersSent === false) && request?.writableFinished === false && close?.writableFinished === false,
  };
  return {
    contract: EOF_LOG_CONTRACT,
    verification: Object.values(checks).every(Boolean) ? "PASS" : "FAIL",
    classification: loggedStatus === 400 ? "TRANSPORT_AND_LOG_MATCH" : "PARSER_REJECTION_WITH_UNSENT_RESPONSE_LOG",
    transportStatus: correlation?.clientStatus ?? null,
    loggedStatus,
    rawComparison: correlation?.status ?? null,
    checks,
  };
}

