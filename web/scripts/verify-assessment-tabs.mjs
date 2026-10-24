import assert from "node:assert/strict";
import { fileURLToPath } from "node:url";
import { mkdir } from "node:fs/promises";
import { chromium } from "@playwright/test";

const base = process.env.BASE_URL ?? "http://localhost:3000";
const api = "/api/demo/assessments/attempts";
const globalName = "securitylearning-demo-session";
const scopedName = id => `securitylearning-demo-attempt-${id}`;
const browser = await chromium.launch({ headless: true, args: ["--no-zygote", "--disable-gpu"], ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}) });
console.log(`BROWSER_VERSION ${browser.version()}`);
const screenshots = new URL(`../test-results/assessment-tabs-browser/${process.env.BROWSER_MODE ?? "production"}/`, import.meta.url);
await mkdir(screenshots, { recursive: true });
async function prepare(page) {
  await page.goto(`${base}/exams`); await page.getByRole("button", { name: /보안 기초 점검/ }).click();
}
try {
  {
    const context = await browser.newContext({ locale: "ko-KR" });
    const first = await context.newPage(); const second = await context.newPage();
    const errors = []; for (const page of [first, second]) page.on("pageerror", error => errors.push(error.message));
    await Promise.all([prepare(first), prepare(second)]);
    let arrived = 0; let release; const ready = new Promise(resolve => { release = resolve; });
    const attempts = [];
    const intercept = async route => {
      const original = await route.request().allHeaders();
      assert.equal(original.cookie ?? "", "", "both initial browser requests must be cookieless");
      arrived++; if (arrived === 2) release();
      await ready;
      // Force the observed initial empty Cookie header even if the other response wins the race.
      const response = await route.fetch({ headers: { ...original, cookie: "" } });
      assert.equal(response.status(), 201); attempts.push(await response.json());
      await route.fulfill({ response });
    };
    await context.route(`**${api}`, intercept);
    await Promise.all([first.getByRole("button", { name: "데모 시작" }).click(), second.getByRole("button", { name: "데모 시작" }).click()]);
    await Promise.all([first.getByText("문제 1 / 5").waitFor(), second.getByText("문제 1 / 5").waitFor()]);
    assert.equal(attempts.length, 2);
    for (const attempt of attempts) {
      const response = await context.request.get(`${base}${api}/${attempt.attemptId}`);
      assert.equal(response.status(), 200, "a later global cookie must not invalidate either initial attempt");
      const publicAttempt = await response.json(); assert.equal(publicAttempt.status, "in-progress");
      assert.doesNotMatch(JSON.stringify(publicAttempt), /correctChoice|explanation/);
    }
    const cookies = await context.cookies(); const global = cookies.find(cookie => cookie.name === globalName);
    for (const attempt of attempts) {
      const scoped = cookies.find(cookie => cookie.name === scopedName(attempt.attemptId));
      assert.ok(scoped?.httpOnly); assert.equal(scoped.sameSite, "Strict");
      assert.equal(scoped.path, `${api}/${attempt.attemptId}`);
      assert.ok(scoped.expires > Date.now() / 1000 + 1700 && scoped.expires <= Date.now() / 1000 + 1810);
      if (process.env.BROWSER_MODE === "production") assert.ok(scoped.secure);
      const globalOnly = await context.request.get(`${base}${api}/${attempt.attemptId}`, { headers: { cookie: `${globalName}=${global.value}` } });
      assert.equal(globalOnly.status(), 404);
    }
    await context.unroute(`**${api}`, intercept);
    await first.getByRole("radio").nth(1).check(); await second.getByRole("radio").nth(0).check();
    const firstId = await first.evaluate(() => sessionStorage.getItem("securitylearning-demo-active-v1"));
    const secondId = await second.evaluate(() => sessionStorage.getItem("securitylearning-demo-active-v1"));
    assert.notEqual(firstId, secondId);
    await Promise.all([first.reload(), second.reload()]);
    await Promise.all([first.getByText("문제 1 / 5").waitFor(), second.getByText("문제 1 / 5").waitFor()]);
    assert.ok(await first.getByRole("radio").nth(1).isChecked()); assert.ok(await second.getByRole("radio").nth(0).isChecked());
    await first.getByRole("button", { name: "시험 제출" }).click(); await first.getByRole("button", { name: "제출하고 결과 보기", exact: true }).click(); await first.waitForURL(`**/exams/results/${firstId}`);
    await first.getByRole("heading", { name: "연습을 마쳤어요" }).waitFor();
    await second.getByRole("button", { name: "시험 제출" }).click(); await second.getByRole("button", { name: "제출하고 결과 보기", exact: true }).click(); await second.waitForURL(`**/exams/results/${secondId}`);
    await second.getByRole("heading", { name: "연습을 마쳤어요" }).waitFor();
    const storedA = await (await context.request.get(`${base}${api}/${firstId}`)).json();
    const storedB = await (await context.request.get(`${base}${api}/${secondId}`)).json();
    assert.equal(storedA.correct, 1); assert.equal(storedB.correct, 0);
    assert.equal(await second.evaluate(() => JSON.parse(localStorage.getItem("security-learning-state")).demoHistory.length), 2);
    assert.deepEqual(errors, []);
    const stranger = await browser.newContext();
    for (const id of [firstId, secondId]) {
      assert.equal((await stranger.request.get(`${base}${api}/${id}`)).status(), 404);
      const response = await stranger.request.post(`${base}${api}/${id}/submit`, { headers: { origin: base }, data: { assessmentId: "demo-foundations", answers: [] } });
      assert.equal(response.status(), 404);
    }
    await stranger.close(); await context.close();
    console.log("PASS simultaneous cookieless tabs retain both owned attempts, isolated drafts, scoped cookie flags and outsider rejection");
  }
  {
    const context = await browser.newContext({ locale: "ko-KR", viewport: { width: 375, height: 900 } });
    const page = await context.newPage(); const errors = []; page.on("pageerror", error => errors.push(error.message));
    await prepare(page); await page.getByRole("button", { name: "데모 시작" }).click(); await page.getByText("문제 1 / 5").waitFor();
    await page.getByRole("radio").nth(1).check();
    const id = await page.evaluate(() => sessionStorage.getItem("securitylearning-demo-active-v1"));
    const popup = page.waitForEvent("popup");
    await page.evaluate(() => { window.open("/exams", "demo-copy"); });
    const copied = await popup; copied.on("pageerror", error => errors.push(error.message));
    await copied.getByText("문제 1 / 5").waitFor();
    assert.equal(await copied.evaluate(() => sessionStorage.getItem("securitylearning-demo-active-v1")), id);
    assert.ok(await copied.getByRole("radio").nth(1).isChecked());
    await copied.getByRole("radio").nth(0).check(); assert.ok(await page.getByRole("radio").nth(1).isChecked());
    await page.getByRole("button", { name: "시험 제출" }).click(); await page.getByRole("button", { name: "제출하고 결과 보기", exact: true }).click(); await page.waitForURL(`**/exams/results/${id}`);
    await page.getByRole("heading", { name: "연습을 마쳤어요" }).waitFor();
    const before = await (await context.request.get(`${base}${api}/${id}`)).json();
    const collision = copied.waitForResponse(response => response.url().endsWith(`/${id}/submit`));
    await copied.getByRole("button", { name: "시험 제출" }).click(); await copied.getByRole("button", { name: "제출하고 결과 보기", exact: true }).click(); assert.equal((await collision).status(), 409);
    await copied.getByRole("alert").filter({ hasText: "이미 제출된" }).waitFor();
    assert.ok(await copied.getByRole("radio").nth(0).isChecked());
    await copied.screenshot({ path: fileURLToPath(new URL("copied-tab-conflict.png", screenshots)), fullPage: true });
    await copied.getByRole("link", { name: "서버의 제출 결과 확인" }).click();
    await copied.waitForURL(`**/exams/results/${id}`); await copied.getByRole("heading", { name: "연습을 마쳤어요" }).waitFor();
    assert.match(await copied.locator(".result-options").innerText(), /업무 수행에 필요한 최소 수준의 권한만 부여한다 · 선택한 답 · 정답/);
    const after = await (await context.request.get(`${base}${api}/${id}`)).json(); assert.deepEqual(after, before);
    assert.equal(await copied.evaluate(() => JSON.parse(localStorage.getItem("security-learning-state")).demoHistory.length), 1);
    assert.deepEqual(errors, []); await context.close();
    console.log("PASS copied-tab conflicting submission stays 409 and links to the immutable stored selection without duplicate history");
  }
} finally { await browser.close(); }
