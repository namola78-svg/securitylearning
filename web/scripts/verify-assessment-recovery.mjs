import assert from "node:assert/strict";
import { fileURLToPath } from "node:url";
import { mkdir } from "node:fs/promises";
import { chromium } from "@playwright/test";

const base = process.env.BASE_URL ?? "http://localhost:3000";
const root = "/api/demo/assessments/attempts";
const browser = await chromium.launch({ headless: true, args: ["--no-zygote", "--disable-gpu"], ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}) });
console.log(`BROWSER_VERSION ${browser.version()}`);
const screenshotDir = new URL(`../test-results/assessment-recovery-browser/${process.env.BROWSER_MODE ?? "production"}/`, import.meta.url);
await mkdir(screenshotDir, { recursive: true });
async function session() {
  const context = await browser.newContext({ locale: "ko-KR", viewport: { width: 375, height: 900 } });
  const page = await context.newPage();
  const errors = []; page.on("pageerror", error => errors.push(error.message));
  return { context, page, errors };
}
async function startExam(page) {
  await page.goto(`${base}/exams`);
  await page.getByRole("button", { name: /보안 기초 점검/ }).click();
  const started = page.waitForResponse(response => response.url() === `${base}${root}` && response.request().method() === "POST");
  await page.getByRole("button", { name: "데모 시작" }).click();
  const attempt = await (await started).json();
  await page.getByText("문제 1 / 5").waitFor(); return attempt;
}
async function history(page) {
  return page.evaluate(() => JSON.parse(localStorage.getItem("security-learning-state") ?? "{}").demoHistory ?? []);
}
try {
  {
    const { context, page, errors } = await session();
    const attempt = await startExam(page); let posts = 0; let committed;
    await page.route(`**${root}/*/submit`, async route => {
      posts++;
      const response = await route.fetch(); assert.equal(response.status(), 200);
      committed = await response.json();
      // Forward the real request to the owned server, then lose only its response.
      await route.abort("failed");
    });
    await page.getByRole("radio").nth(1).check();
    await page.getByRole("button", { name: "시험 제출" }).click(); await page.getByRole("button", { name: "제출하고 결과 보기", exact: true }).click();
    await page.waitForURL(`**/exams/results/${attempt.attemptId}`);
    await page.getByRole("heading", { name: "연습을 마쳤어요" }).waitFor();
    assert.equal(posts, 1); assert.equal(committed.correct, 1);
    assert.equal((await history(page)).length, 1);
    const stored = await (await context.request.get(`${base}${root}/${attempt.attemptId}`)).json();
    assert.deepEqual(stored, committed);
    await page.screenshot({ path: fileURLToPath(new URL("recovered-result.png", screenshotDir)), fullPage: true });
    assert.deepEqual(errors, []); await context.close();
    console.log("PASS committed exam response loss recovers the unchanged owned result with one POST and one local history entry");
  }
  {
    const { context, page, errors } = await session();
    const attempt = await startExam(page); let posts = 0;
    const intercept = async route => { posts++; await route.abort("failed"); };
    await page.route(`**${root}/*/submit`, intercept);
    await page.getByRole("radio").nth(1).check();
    await page.getByRole("button", { name: "시험 제출" }).click(); await page.getByRole("button", { name: "제출하고 결과 보기", exact: true }).click();
    await page.getByRole("alert").filter({ hasText: "서버 응답을 확인하지 못했습니다" }).waitFor();
    assert.equal(posts, 1); assert.ok(await page.getByRole("radio").nth(1).isChecked());
    assert.deepEqual(await history(page), []);
    const unsubmitted = await (await context.request.get(`${base}${root}/${attempt.attemptId}`)).json();
    assert.equal(unsubmitted.status, "in-progress"); assert.doesNotMatch(JSON.stringify(unsubmitted), /correctChoice|explanation/);
    await page.screenshot({ path: fileURLToPath(new URL("uncommitted-error.png", screenshotDir)), fullPage: true });
    await page.unroute(`**${root}/*/submit`, intercept);
    await page.getByRole("button", { name: "시험 제출" }).click(); await page.getByRole("button", { name: "제출하고 결과 보기", exact: true }).click();
    await page.waitForURL(`**/exams/results/${attempt.attemptId}`);
    await page.getByRole("heading", { name: "연습을 마쳤어요" }).waitFor();
    assert.equal((await history(page)).length, 1); assert.deepEqual(errors, []); await context.close();
    console.log("PASS uncommitted network failure preserves choices, reveals no result and permits a manual retry");
  }
  {
    const { context, page, errors } = await session(); let submissions = 0; let attempt;
    await page.route(`**${root}`, async route => {
      const response = await route.fetch(); assert.equal(response.status(), 201);
      attempt = await response.json(); attempt.items[0].options.reverse();
      await route.fulfill({ response, json: attempt });
    });
    page.on("request", request => { if (request.url().endsWith("/submit")) submissions++; });
    await page.goto(`${base}/quiz`);
    await page.getByRole("radio").nth(0).check(); await page.getByRole("button", { name: "답안 제출" }).click();
    await page.getByRole("alert").filter({ hasText: "현재 서버 구성이 다릅니다" }).waitFor();
    assert.equal(submissions, 0); assert.ok(await page.getByRole("radio").nth(0).isChecked());
    assert.deepEqual(await history(page), []); assert.equal(await page.getByRole("status").count(), 0);
    const stored = await (await context.request.get(`${base}${root}/${attempt.attemptId}`)).json();
    assert.equal(stored.status, "in-progress");
    assert.deepEqual(errors, []); await context.close();
    console.log("PASS stale quiz choice order is refused before submission without changing choices or learning state");
  }
  {
    const { context, page, errors } = await session();
    await context.addInitScript(() => Object.defineProperty(window, "sessionStorage", { get() { throw new DOMException("blocked for test", "SecurityError"); } }));
    const attempt = await startExam(page);
    await page.getByRole("radio").nth(1).check();
    await page.getByRole("button", { name: "2번 문제로 이동" }).click();
    await page.getByRole("button", { name: "1번 문제로 이동" }).click();
    assert.ok(await page.getByRole("radio").nth(1).isChecked());
    await page.getByRole("button", { name: "시험 제출" }).click(); await page.getByRole("button", { name: "제출하고 결과 보기", exact: true }).click();
    await page.waitForURL(`**/exams/results/${attempt.attemptId}`); await page.getByRole("heading", { name: "연습을 마쳤어요" }).waitFor();
    assert.equal((await history(page))[0].correct, 1); assert.deepEqual(errors, []); await context.close();
    console.log("PASS denied sessionStorage reads/writes retain in-memory choices through navigation and server submission");
  }
  {
    const { context, page, errors } = await session();
    await page.clock.install();
    const attempt = await startExam(page); let submissions = 0;
    page.on("request", request => { if (request.url().endsWith("/submit")) submissions++; });
    await page.getByRole("radio").nth(1).check();
    await page.clock.fastForward(601_000);
    await page.waitForURL(`**/exams/results/${attempt.attemptId}`); await page.getByRole("heading", { name: "연습을 마쳤어요" }).waitFor();
    assert.equal(submissions, 1);
    const stored = await (await context.request.get(`${base}${root}/${attempt.attemptId}`)).json();
    assert.deepEqual(stored.items.map(item => item.selectedChoice), [1, null, null, null, null]);
    assert.equal(stored.correct, 1); assert.equal(stored.items.filter(item => item.outcome === "unanswered").length, 4);
    assert.deepEqual(errors, []); await context.close();
    console.log("PASS practice timer zero submits latest choices/unanswered items once through the real server boundary");
  }
} finally { await browser.close(); }
