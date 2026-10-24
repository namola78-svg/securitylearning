import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { createRequire } from "node:module";
import { createServer } from "node:net";
import { fileURLToPath } from "node:url";
import { setTimeout as delay } from "node:timers/promises";
import { after, before, describe, it } from "node:test";
import { developmentCliEnvironment, observeNextCliReadiness } from "./next-cli-readiness.mjs";
import { collectBodyLifecycleSource } from "./body-lifecycle-source.mjs";
import { createStartupTrace, requestStartupPage, writeStartupTrace } from "./http-startup-probe.mjs";

// Synthetic/demo routes only. Start and stop our own loopback server; never deploy.
const mode = process.env.HTTP_MODE ?? "production";
assert.ok(["development", "production"].includes(mode), "HTTP_MODE must be development or production");
const require = createRequire(import.meta.url);
const webDir = fileURLToPath(new URL("../", import.meta.url));
let server;
let base;
let serverError;
let serverLog = "";
const startupTrace = createStartupTrace(mode);

async function request(path, options = {}) {
  const response = await fetch(`${base}${path}`, {
    redirect: "manual",
    ...options,
    signal: AbortSignal.timeout(30_000),
  });
  return { response, html: await response.text() };
}

function post(fields, headers = { origin: base }) {
  return request("/locale", { method: "POST", headers, body: new URLSearchParams(fields) });
}

function noRedirectOrCookie(response) {
  assert.equal(response.headers.has("set-cookie"), false);
  assert.equal(response.headers.has("location"), false);
  assert.match(response.headers.get("cache-control") ?? "", /no-store/);
}

describe(`HTTP ${mode} (Webpack, loopback)`, { concurrency: false }, () => {
  before(async () => {
    startupTrace.report.source = await collectBodyLifecycleSource(webDir);
    // Reserve an unused port, then fail if a different process wins the bind race.
    const probe = createServer();
    probe.listen(0, "127.0.0.1");
    await once(probe, "listening");
    const port = probe.address().port;
    await new Promise((resolve, reject) => probe.close(error => error ? reject(error) : resolve()));
    // NextURL canonicalizes loopback IPs to localhost for route-handler URLs.
    base = `http://localhost:${port}`;
    const args = mode === "development" ? ["dev", "--webpack"] : ["start"];
    const nextBin = require.resolve("next/dist/bin/next");
    const baseEnv = { ...process.env, NODE_ENV: mode, NEXT_TELEMETRY_DISABLED: "1" };
    server = spawn(process.execPath, [nextBin, ...args, "--hostname", "127.0.0.1", "--port", String(port)], {
      cwd: webDir,
      env: mode === "development" ? developmentCliEnvironment(nextBin, port, baseEnv) : baseEnv,
      stdio: ["ignore", "pipe", "pipe", ...(mode === "development" ? ["ipc"] : [])],
    });
    const readiness = observeNextCliReadiness(server, mode, port);
    startupTrace.record("spawn", { cliPid: server.pid, port });
    server.on("error", error => { serverError = error; });
    let bannerObserved = false;
    const capture = data => {
      serverLog = (serverLog + data.toString()).slice(-20_000);
      if (!bannerObserved && /Ready in/.test(serverLog)) {
        bannerObserved = true;
        startupTrace.record("ready-banner-observed");
      }
    };
    server.stdout.on("data", capture);
    server.stderr.on("data", capture);
    const deadline = Date.now() + 90_000;
    try {
      while (!readiness.isReady(serverLog)) {
        if (serverError) throw serverError;
        assert.equal(server.exitCode, null, "owned server exited before readiness");
        assert.ok(Date.now() < deadline, "owned server startup timed out");
        await delay(100);
      }
      if (readiness.snapshot()) console.log("NEXT_CLI_READY", JSON.stringify(readiness.snapshot()));
      startupTrace.record("ready", { channel: readiness.snapshot()?.channel ?? "ready-banner", workerPid: readiness.snapshot()?.workerPid });
      const { response } = await requestStartupPage(`${base}/`, startupTrace);
      assert.equal(response.status, 200, "startup probe must return HTTP 200");
      startupTrace.finish("PASS");
    } catch (error) {
      startupTrace.finish("FAIL", error);
      throw new Error(`SERVER_STARTUP_FAILURE: ${error.message}\n${serverLog}`, { cause: error });
    }
  }, { timeout: 125_000 });

  after(async () => {
    // Persist even after a failed before hook. File I/O must not skip cleanup.
    try {
      if (startupTrace.report.outcome === "RUNNING") startupTrace.finish("FAIL");
      await writeStartupTrace(new URL(`../test-results/http-startup/${mode}/results.json`, import.meta.url), startupTrace);
    } finally {
      if (server && server.exitCode === null && server.signalCode === null && !serverError) {
        const exited = once(server, "exit");
        server.kill("SIGTERM");
        const forceKill = setTimeout(() => server.kill("SIGKILL"), 10_000);
        try { await exited; } finally { clearTimeout(forceKill); }
      }
    }
  });

  const courseIds = ["isms-p", "cppg", "security-engineer", "security-industrial", "sw-weakness", "information-engineer", "information-industrial"];
  const conceptIds = ["least-privilege", "role-access", "access-review", "separation-duties", "identity-authentication", "input-validation", "control-purpose", "secure-design", "relational-data-model"];
  for (const path of ["/", ...courseIds.map(id => `/courses/${id}`), ...conceptIds.map(id => `/concepts/${id}`)]) {
    it(`GET ${path}: 200 with rendered heading`, async () => {
      const { response, html } = await request(path, { headers: { "accept-language": "ko" } });
      assert.equal(response.status, 200);
      assert.match(response.headers.get("content-type") ?? "", /text\/html/);
      assert.match(html, /<h1(?:\s|>)/);
      assert.doesNotMatch(html, /NEXT_HTTP_ERROR_FALLBACK/);
    });
  }

  for (const locale of ["ko", "en"]) {
    it(`GET /concepts/least-privilege (${locale}): known concept retains the page access boundary`, async () => {
      const { response, html } = await request("/concepts/least-privilege", { headers: { "accept-language": locale } });
      assert.equal(response.status, 200);
      assert.match(html, /SYNTHETIC/);
      assert.match(html, /DEMO/);
      assert.doesNotMatch(html, /NEXT_HTTP_ERROR_FALLBACK/);
    });
  }

  for (const path of ["/courses/unknown-course", "/courses/unknown.course", "/concepts/unknown-concept", "/concepts/unknown.concept", "/unknown-route"]) {
    for (const locale of ["ko", "en"]) {
      it(`GET ${path} (${locale}): localized 404`, async () => {
        const { response, html } = await request(path, { headers: { "accept-language": locale } });
        assert.equal(response.status, 404);
        assert.match(html, locale === "en" ? /Learning material not found/ : /학습 자료를 찾을 수 없어요/);
        assert.doesNotMatch(html, /NEXT_HTTP_ERROR_FALLBACK/);
      });
    }
  }

  for (const path of ["/", "/courses/isms-p", "/courses/unknown.course", "/concepts/unknown.concept", "/missing.page", "/courses/isms-p/missing.page"]) {
    for (const [language, status] of [["*;q=0", 406], ["en-US;q=1,en;q=0", 400]]) {
      it(`GET ${path} (${language}): ${status} with native language form`, async () => {
        const { response, html } = await request(path, { headers: { "accept-language": language } });
        assert.equal(response.status, status);
        assert.match(response.headers.get("cache-control") ?? "", /no-store/);
        assert.equal(response.headers.get("x-robots-tag"), "noindex, nofollow");
        assert.match(html, /<form\b[^>]*method="POST"[^>]*action="\/locale"/);
        assert.match(html, /name="locale" value="ko"/);
        assert.match(html, /name="locale" value="en"/);
        assert.doesNotMatch(html, /LocaleNegotiationBoundaryError|LocalePolicyUnresolvedError|OVERLAPPING_LANGUAGE_RANGES_UNRESOLVED/);
      });
    }
  }

  for (const locale of ["ko", "en"]) {
    it(`POST /locale (${locale}): 303, cookie flags and recovery without a loop`, async () => {
      const { response } = await post({ locale, returnTo: "/courses/isms-p" });
      assert.equal(response.status, 303);
      assert.equal(response.headers.get("location"), "/courses/isms-p");
      assert.match(response.headers.get("cache-control") ?? "", /no-store/);
      const cookie = response.headers.get("set-cookie") ?? "";
      assert.match(cookie, new RegExp(`^securitylearning-locale=${locale};`));
      assert.match(cookie, /;\s*Path=\//i);
      assert.match(cookie, /;\s*HttpOnly/i);
      assert.match(cookie, /;\s*SameSite=Lax/i);
      assert.equal(/;\s*Secure(?:;|$)/i.test(cookie), mode === "production");
      for (const language of ["*;q=0", "en-US;q=1,en;q=0"]) {
        const recovered = await request("/courses/isms-p", { headers: { cookie: cookie.split(";")[0], "accept-language": language } });
        assert.equal(recovered.response.status, 200);
      }
    });
  }

  it("POST /locale: same-origin Referer fallback", async () => {
    const { response } = await post({ locale: "en" }, { referer: `${base}/courses/isms-p` });
    assert.equal(response.status, 303);
    assert.equal(response.headers.get("location"), "/courses/isms-p");
  });

  for (const [name, headers] of [
    ["foreign Origin", () => ({ origin: "https://attacker.example" })],
    ["foreign Referer", () => ({ referer: "https://attacker.example/" })],
    ["opaque Origin without Referer", () => ({ origin: "null" })],
    ["missing Origin and Referer", () => ({})],
  ]) {
    it(`POST /locale: reject ${name} with 403`, async () => {
      const { response } = await post({ locale: "en" }, headers());
      assert.equal(response.status, 403);
      noRedirectOrCookie(response);
    });
  }

  for (const returnTo of ["https://attacker.example/", "//attacker.example/", "/api/private", "/locale", "/%2f%2fattacker", "/courses/../admin"]) {
    it(`POST /locale: unsafe return ${returnTo} falls back to /`, async () => {
      const { response } = await post({ locale: "en", returnTo });
      assert.equal(response.status, 303);
      assert.equal(response.headers.get("location"), "/");
    });
  }

  it("POST /locale: unsupported locale returns no-store 400", async () => {
    const { response } = await post({ locale: "fr" });
    assert.equal(response.status, 400);
    noRedirectOrCookie(response);
  });

  for (const [contentType, body] of [["text/plain", "locale=en"], ["multipart/form-data", "locale=en"], ["multipart/form-data; boundary=example", "--example\r\n"]]) {
    it(`POST /locale: malformed ${contentType} returns no-store 400`, async () => {
      const { response } = await request("/locale", { method: "POST", headers: { origin: base, "content-type": contentType }, body });
      assert.equal(response.status, 400);
      noRedirectOrCookie(response);
    });
  }

  it("GET /icon.svg: metadata asset remains available with unacceptable page locale", async () => {
    const { response } = await request("/icon.svg", { headers: { "accept-language": "*;q=0" } });
    assert.equal(response.status, 200);
    assert.match(response.headers.get("content-type") ?? "", /image\/svg\+xml/);
  });
});
