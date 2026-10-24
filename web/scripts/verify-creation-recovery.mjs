/* global document, location */
// Owned loopback verification; fault injection follows real server commits.
import assert from "node:assert/strict";
import { randomBytes } from "node:crypto";
import { mkdir, writeFile } from "node:fs/promises";
import { chromium, expect } from "@playwright/test";

const base = new URL(process.env.BASE_URL ?? "http://localhost:3000");
assert.equal(base.protocol, "http:");assert.ok(["localhost", "127.0.0.1"].includes(base.hostname));
const root = "/api/demo/assessments/attempts";
const header = "X-Demo-Creation-Token";
const search = `/search?${new URLSearchParams({ q: "비밀번호", course: "security-engineer" })}`;
const output = new URL(`../test-results/creation-recovery-browser/${process.env.BROWSER_MODE ?? "production"}/`, import.meta.url);
const browser = await chromium.launch({ headless: true, args: ["--no-zygote", "--disable-gpu"], ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}) });
console.log(`BROWSER_VERSION ${browser.version()}`);
const report = { passed: false, browserVersion: browser.version(), checks: [], pageErrors: [] };
const post = (context, assessmentId, token) => context.request.post(base.origin + root, { headers: { origin: base.origin, ...(token ? { [header]: token } : {}) }, data: { assessmentId } });
async function privateState(page, secret) {
  assert.equal(await page.evaluate(key => document.documentElement.outerHTML.includes(key)
    || JSON.stringify(Object.entries(localStorage)).includes(key) || JSON.stringify(Object.entries(sessionStorage)).includes(key)
    || location.href.includes(key), secret), false, "creation capability must stay out of DOM, URL and browser storage");
}
try {
  {
    const context = await browser.newContext({ locale: "ko-KR" });
    try {
      const key = randomBytes(32).toString("hex");
      const first = await post(context, "quiz-q-1", key);assert.equal(first.status(), 201);const attempt = await first.json();
      const initialCookies = await context.cookies(base.origin + root + "/" + attempt.attemptId);
      const group = initialCookies.find(c => c.name === "securitylearning-demo-session");assert.ok(group);
      for (let i = 0; i < 15; i++) assert.equal((await post(context, "quiz-q-1")).status(), 201);
      assert.equal((await post(context, "quiz-q-1")).status(), 503);
      await context.clearCookies();
      assert.equal((await context.request.get(`${base.origin}${root}/${attempt.attemptId}`)).status(), 404);
      const replay = await post(context, "quiz-q-1", key);assert.equal(replay.status(), 200);
      assert.equal(replay.headers()["x-demo-creation-replayed"], "1");assert.deepEqual(await replay.json(), attempt);
      assert.deepEqual(await (await context.request.get(`${base.origin}${root}/${attempt.attemptId}`)).json(), attempt);
      const restored = await context.cookies(base.origin + root + "/" + attempt.attemptId);
      const access = restored.find(c => c.name === `securitylearning-demo-attempt-${attempt.attemptId}`);
      assert.ok(access?.httpOnly && access.sameSite === "Strict");
      assert.equal(restored.find(c => c.name === "securitylearning-demo-session").value, group.value);
      assert.equal((await post(context, "quiz-q-1")).status(), 503, "replay must retain the original capacity group");
      const conflict = await post(context, "demo-foundations", key);assert.equal(conflict.status(), 409);assert.equal(conflict.headers()["set-cookie"], undefined);
      const other = await browser.newContext();
      try {
        await other.addCookies([{ name: group.name, value: group.value, url: base.origin }]);
        assert.equal((await other.request.get(`${base.origin}${root}/${attempt.attemptId}`)).status(), 404);
      } finally { await other.close(); }
      const concurrent = await browser.newContext();
      try {
        const nonce = randomBytes(32).toString("hex");
        const wave = await Promise.all(Array.from({ length: 6 }, () => post(concurrent, "quiz-q-1", nonce)));
        assert.deepEqual(wave.map(r => r.status()).sort(), [200, 200, 200, 200, 200, 201]);
        assert.equal(new Set((await Promise.all(wave.map(r => r.json()))).map(a => a.attemptId)).size, 1);
      } finally { await concurrent.close(); }
      report.checks.push({ name: "real capacity/group boundary, lost cookies, conflict and concurrent duplicate creation", passed: true });
      console.log("PASS real full-group replay consumes no extra slot, restores only the original capability/group, rejects conflicting assessment and coalesces six concurrent requests");
    } finally { await context.close(); }
  }
  for (const kind of ["quiz", "exam"]) {
    const context = await browser.newContext({ locale: "ko-KR", viewport: { width: 375, height: 900 } });
    try {
      const page = await context.newPage(), creates = [], submits = [];
      page.on("pageerror", error => report.pageErrors.push(error.message));
      page.on("request", request => {
        if (request.method() === "POST" && request.url().endsWith("/submit")) submits.push(request.postDataJSON());
      });
      let original, secret;
      await page.route(base.origin + root, async route => {
        const request = route.request();
        assert.equal(request.method(), "POST");
        const token = request.headers()[header.toLowerCase()];assert.match(token, /^[0-9a-f]{64}$/);
        assert.deepEqual(Object.keys(request.postDataJSON()), ["assessmentId"]);
        creates.push(token);
        if (creates.length !== 1) return route.continue();
        secret = token;
        const committed = await route.fetch();assert.equal(committed.status(), 201);original = await committed.json();
        if (kind === "quiz") {
          await context.clearCookies();
          await route.fulfill({ status: 503, json: { error: "AUDIT_CREATION_RESPONSE_LOST" } });
        } else {
          await route.fulfill({ response: committed, body: "{" }); // Valid headers, unreadable JSON body.
        }
      });
      if (kind === "quiz") {
        await page.goto(base.origin + search);
        await page.getByRole("link", { name: "식별과 인증", exact: true }).click();
        await page.getByRole("link", { name: "합성 퀴즈 풀기", exact: true }).click();
        await page.getByRole("radio", { name: /식별/ }).check();
        await page.getByRole("button", { name: "답안 제출", exact: true }).click();
      } else {
        await page.goto(`${base.origin}/exams?search=${encodeURIComponent(search)}`);
        await page.getByRole("button", { name: /보안 기초 점검/ }).click();
        await page.getByRole("button", { name: "데모 시작", exact: true }).click();
      }
      await expect(page.locator('p[role="alert"]')).toBeVisible();
      assert.equal(creates.length, 1);assert.equal(submits.length, 0);
      assert.equal(await page.evaluate(() => localStorage.getItem("security-learning-state")), null);
      assert.equal(await page.evaluate(() => sessionStorage.getItem("securitylearning-demo-active-v1")), null);
      await privateState(page, secret);
      if (kind === "quiz") {
        assert.equal((await context.request.get(`${base.origin}${root}/${original.attemptId}`)).status(), 404, "first response capability was lost");
        await expect(page.getByRole("radio", { name: /식별/ })).toBeChecked();
      }
      const replayed = page.waitForResponse(response => response.url() === base.origin + root && response.request().method() === "POST");
      await page.getByRole("button", { name: kind === "quiz" ? "답안 제출" : "데모 시작", exact: true }).click();
      const response = await replayed;assert.equal(response.status(), 200);assert.equal(response.headers()["x-demo-creation-replayed"], "1");
      assert.equal(creates.length, 2);assert.equal(creates[1], creates[0]);
      if (kind === "exam") {
        await expect(page.getByText("문제 1 / 5", { exact: true })).toBeVisible();
        assert.equal(await page.getByRole("radio").evaluateAll(inputs => inputs.every(input => !input.checked)), true);
        await page.getByRole("radio").first().check();
        await page.getByRole("button", { name: "시험 제출", exact: true }).click();
        await page.getByRole("button", { name: "제출하고 결과 보기", exact: true }).click();
        await expect(page.getByRole("heading", { name: "연습을 마쳤어요", exact: true })).toBeVisible();
        assert.equal(new URL(page.url()).pathname, `/exams/results/${original.attemptId}`);
        assert.deepEqual(submits[0].answers.map(a => a.choice), [0, null, null, null, null]);
      } else {
        await expect(page.locator(".quiz-panel").getByRole("status")).toContainText("정답이에요");
        const link = page.getByRole("link", { name: "제출 결과 보기", exact: true });
        const url = new URL(await link.getAttribute("href"), base.origin);
        assert.equal(url.pathname, `/exams/results/${original.attemptId}`);assert.equal(url.searchParams.get("search"), search);
        await link.click();await expect(page.getByRole("heading", { name: "연습을 마쳤어요", exact: true })).toBeVisible();
      }
      assert.equal(submits.length, 1);
      const saved = await context.request.get(`${base.origin}${root}/${original.attemptId}`);assert.equal(saved.status(), 200);
      const result = await saved.json();assert.equal(result.status, "submitted");assert.equal(result.expiresAt, original.expiresAt);
      assert.equal(await page.evaluate(() => JSON.parse(localStorage.getItem("security-learning-state")).demoHistory.length), 1);
      await privateState(page, secret);
      await page.getByRole("link", { name: "검색 결과로 돌아가기", exact: true }).click();
      await expect(page.getByRole("searchbox", { name: "검색어" })).toHaveValue("비밀번호");
      await expect(page.getByLabel("과정", { exact: true })).toHaveValue("security-engineer");
      report.checks.push({ name: `${kind}: explicit retry after a real commit and injected ${kind === "quiz" ? "full response/cookie loss" : "JSON body loss"}`, passed: true, createPosts: 2, submitPosts: 1, attemptId: original.attemptId, unchangedExpiry: true, tokenInStorageOrUrl: false });
      console.log(`PASS ${kind} recovers the same real creation after injected response loss, retains search/draft, submits once and keeps its volatile capability out of storage/URL`);
    } finally { await context.close(); }
  }
  assert.deepEqual(report.pageErrors, []);report.passed = true;
} finally {
  await browser.close();await mkdir(output, { recursive: true });
  await writeFile(new URL("creation-recovery.json", output), JSON.stringify(report, null, 2));
}
