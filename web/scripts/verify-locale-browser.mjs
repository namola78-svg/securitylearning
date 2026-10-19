import assert from "node:assert/strict";
import { spawn, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { once } from "node:events";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { createRequire } from "node:module";
import { createServer } from "node:net";
import { fileURLToPath } from "node:url";
import { setTimeout as delay } from "node:timers/promises";
import { after, before, describe, it } from "node:test";
import { chromium } from "@playwright/test";

// Loopback synthetic UI only. Own the server/browser lifecycle; never attach or deploy.
const mode = process.env.BROWSER_MODE ?? "production";
assert.ok(["production", "development"].includes(mode), "invalid BROWSER_MODE");
const webDir = fileURLToPath(new URL("../", import.meta.url));
const require = createRequire(import.meta.url);
const outputDir = new URL(`../test-results/locale-browser/${mode}/`, import.meta.url);
const evidence = { mode, javaScriptEnabled: false, requestedHead: process.env.SOURCE_HEAD ?? null, cases: [] };
let server, browser, base, serverError;
let serverLog = "";

describe(`Native locale recovery without JavaScript (${mode})`, { concurrency: false }, () => {
  before(async () => {
    await mkdir(outputDir, { recursive: true });
    evidence.sourceSha256 = {};
    for (const path of ["proxy.ts", "app/locale/route.ts", "lib/locale.ts", "lib/safe-return-path.ts", "lib/canonical/adapter.ts", "lib/canonical/course-route-aliases.ts", "scripts/verify-locale-browser.mjs"]) {
      evidence.sourceSha256[path] = createHash("sha256").update(await readFile(new URL(`../${path}`, import.meta.url))).digest("hex");
    }
    const gitHead = spawnSync("git", ["rev-parse", "HEAD"], { cwd: webDir, encoding: "utf8" });
    evidence.checkedOutCommit = gitHead.status === 0 ? gitHead.stdout.trim() : null;
    const probe = createServer();
    probe.listen(0, "127.0.0.1");
    await once(probe, "listening");
    const port = probe.address().port;
    await new Promise((resolve, reject) => probe.close(error => error ? reject(error) : resolve()));
    base = `http://localhost:${port}`;
    const args = mode === "development" ? ["dev", "--webpack"] : ["start"];
    server = spawn(process.execPath, [require.resolve("next/dist/bin/next"), ...args, "--hostname", "127.0.0.1", "--port", String(port)], {
      cwd: webDir, env: { ...process.env, NODE_ENV: mode, NEXT_TELEMETRY_DISABLED: "1" }, stdio: ["ignore", "pipe", "pipe"],
    });
    server.on("error", error => { serverError = error; });
    const capture = data => { serverLog = (serverLog + data.toString()).slice(-20000); };
    server.stdout.on("data", capture); server.stderr.on("data", capture);
    const deadline = Date.now() + 90000;
    while (!/Ready in/.test(serverLog)) {
      if (serverError) throw serverError;
      assert.equal(server.exitCode, null, "owned server exited before readiness");
      assert.equal(server.signalCode, null, "owned server was terminated before readiness");
      assert.ok(Date.now() < deadline, "owned server startup timed out");
      await delay(100);
    }
    browser = await chromium.launch({
      headless: true, args: ["--disable-gpu", "--no-zygote"],
      ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}),
    });
    evidence.browserVersion = browser.version();
  }, { timeout: 125000 });

  after(async () => {
    try { if (browser) await browser.close(); }
    finally {
      try {
        if (server && server.exitCode === null && server.signalCode === null && !serverError) {
          const exited = once(server, "exit");
          server.kill("SIGTERM");
          const timer = setTimeout(() => server.kill("SIGKILL"), 10000);
          try { await exited; } finally { clearTimeout(timer); }
        }
      } finally {
        evidence.passed = evidence.cases.filter(row => row.passed).length;
        evidence.failed = evidence.cases.filter(row => !row.passed).length;
        evidence.complete = evidence.passed === 8 && evidence.failed === 0;
        await mkdir(outputDir, { recursive: true });
        await writeFile(new URL("results.json", outputDir), JSON.stringify(evidence, null, 2));
        await writeFile(new URL("server.log", outputDir), serverLog);
      }
    }
  });

  for (const [language, status] of [["*;q=0", 406], ["en-US;q=1,en;q=0", 400]]) {
    for (const choice of ["ko", "en"]) {
      for (const [path, returnTo] of [["/courses/isms-p", "/courses/isms-p"], ["/concepts/unknown.concept", "/"]]) {
        it(`${status} → ${choice} → ${returnTo} from ${path}`, { timeout: 45000 }, async () => {
          const row = { status, choice, path, returnTo, passed: false };
          const context = await browser.newContext({ javaScriptEnabled: false, extraHTTPHeaders: { "Accept-Language": language } });
          try {
            // Keep the test on its owned loopback app, including any unexpected redirect.
            await context.route("**/*", route => new URL(route.request().url()).origin === base ? route.continue() : route.abort());
            const page = await context.newPage();
            const initial = await page.goto(`${base}${path}`);
            assert.equal(initial.status(), status);
            assert.match(initial.headers()["cache-control"], /no-store/);
            assert.equal(initial.headers()["x-robots-tag"], "noindex, nofollow");
            const form = page.locator('form[method="POST"][action="/locale"]');
            assert.equal(await form.count(), 1);
            assert.equal(await form.locator('input[name="returnTo"]').inputValue(), returnTo);
            await form.locator(`input[name="locale"][value="${choice}"]`).check();
            const posting = page.waitForResponse(response => response.request().method() === "POST" && response.url() === `${base}/locale`);
            // A successful form can navigate back to the exact same URL.
            const navigation = page.waitForNavigation({ waitUntil: "load" });
            await form.getByRole("button", { name: "적용 · Apply" }).click();
            const posted = await posting; await navigation;
            assert.equal(page.url(), `${base}${returnTo}`);
            assert.equal(posted.status(), 303);
            assert.equal(posted.headers().location, returnTo);
            assert.equal((await posted.request().allHeaders()).origin, base);
            const cookie = (await context.cookies()).find(item => item.name === "securitylearning-locale");
            assert.equal(cookie?.value, choice);
            assert.equal(cookie.httpOnly, true);
            assert.equal(cookie.sameSite, "Lax");
            assert.equal(cookie.secure, mode === "production");
            const recovered = await page.reload();
            assert.equal(recovered.status(), 200);
            assert.equal(await page.locator('form[action="/locale"]').count(), 0);
            if (returnTo !== "/") {
              const text = await page.locator("body").innerText();
              assert.match(text, /synthetic/i);
              assert.match(text, /DEMO/);
            }
            Object.assign(row, { postedStatus: posted.status(), recoveredStatus: recovered.status(), httpOnly: cookie.httpOnly, secure: cookie.secure, passed: true });
          } catch (error) { row.error = error.message; throw error; }
          finally { evidence.cases.push(row); await context.close(); }
        });
      }
    }
  }
});
