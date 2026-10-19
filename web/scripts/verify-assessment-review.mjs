import assert from "node:assert/strict";
import { mkdir } from "node:fs/promises";
import { chromium, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const base = process.env.BASE_URL ?? "http://localhost:3000";
const api = "/api/demo/assessments/attempts";
const browser = await chromium.launch({ headless: true, args: ["--no-zygote", "--disable-gpu"], ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}) });
console.log(`BROWSER_VERSION ${browser.version()}`);
const context = await browser.newContext({ locale: "ko-KR", viewport: { width: 375, height: 900 } });
const screenshots = new URL(`../test-results/assessment-review-browser/${process.env.BROWSER_MODE ?? "production"}/`, import.meta.url);
await mkdir(screenshots, { recursive: true });
try {
  const created = await context.request.post(`${base}${api}`, { headers: { origin: base }, data: { assessmentId: "demo-access" } });
  assert.equal(created.status(), 201);
  const attempt = await created.json();
  const choices = [1, 0, null, null, null, 0, null, null];
  const graded = await context.request.post(`${base}${api}/${attempt.attemptId}/submit`, {
    headers: { origin: base }, data: { assessmentId: attempt.assessmentId, answers: attempt.items.map((item, i) => ({ itemId: item.itemId, choice: choices[i] })) },
  });
  assert.equal(graded.status(), 200);
  const original = await graded.json();
  const page = await context.newPage();
  const errors = [], requests = [];
  page.on("pageerror", error => errors.push(error.message));
  page.on("request", request => { if (request.url().includes(api)) requests.push({ method: request.method(), url: request.url() }); });
  await page.goto(`${base}/exams/results/${attempt.attemptId}`);
  await page.getByRole("heading", { name: "연습을 마쳤어요" }).waitFor();
  const saved = await page.evaluate(() => localStorage.getItem("security-learning-state"));
  const readsBeforeFilters = requests.length;
  await page.getByRole("button", { name: "오답 2문항", exact: true }).focus(); await page.keyboard.press("Enter");
  await expect(page.getByRole("button", { name: "오답 2문항", exact: true })).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByText("문제 2 / 8 · 오답", { exact: true })).toBeVisible();
  await expect(page.getByRole("navigation", { name: "제출 문항 검토" }).getByRole("button")).toHaveCount(2);
  await page.getByRole("button", { name: "다음 문항", exact: true }).click();
  await expect(page.getByText("문제 6 / 8 · 오답", { exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: "다음 문항", exact: true })).toBeDisabled();
  await expect(page.getByRole("link", { name: "새 시도로 다시 풀기" })).toHaveAttribute("href", "/quiz?question=q-1");
  assert.deepEqual((await new AxeBuilder({ page }).include(".narrow-column").analyze()).violations, []);
  await page.getByRole("region", { name: "문항별 복습" }).screenshot({ path: new URL("review-filters-375.png", screenshots).pathname });
  await page.getByRole("button", { name: "미응답 5문항", exact: true }).click();
  await expect(page.getByText("문제 3 / 8 · 미응답", { exact: true })).toBeVisible();
  await expect(page.getByText("선택한 답: 미응답", { exact: true })).toBeVisible();
  assert.equal(await page.evaluate(() => localStorage.getItem("security-learning-state")), saved);
  assert.equal(requests.length, readsBeforeFilters, "filters only change the visible server items, without API calls or local learning-state writes");
  await page.getByRole("button", { name: "오답 2문항", exact: true }).click();
  await page.getByRole("button", { name: "다음 문항", exact: true }).click();
  await page.getByRole("link", { name: "새 시도로 다시 풀기" }).click();
  await page.waitForURL("**/quiz?question=q-1");
  await expect(page.getByRole("radio").first()).not.toBeChecked();
  await expect(page.getByRole("button", { name: "답안 제출", exact: true })).toBeDisabled();
  await page.getByRole("radio").nth(1).check();
  const creation = page.waitForResponse(response => response.url() === `${base}${api}` && response.request().method() === "POST");
  const submission = page.waitForResponse(response => response.url().startsWith(`${base}${api}/`) && response.url().endsWith("/submit"));
  await page.getByRole("button", { name: "답안 제출", exact: true }).click();
  const freshResponse = await creation; assert.equal(freshResponse.status(), 201);
  const fresh = await freshResponse.json(); assert.notEqual(fresh.attemptId, attempt.attemptId); assert.equal(fresh.assessmentId, "quiz-q-1");
  assert.equal((await submission).status(), 200);
  await expect(page.getByRole("status").filter({ hasText: "정답이에요" })).toBeVisible();
  const unchanged = await context.request.get(`${base}${api}/${attempt.attemptId}`); assert.equal(unchanged.status(), 200); assert.deepEqual(await unchanged.json(), original);
  const state = await page.evaluate(() => JSON.parse(localStorage.getItem("security-learning-state")));
  assert.ok(!state.wrong.includes("least-privilege")); assert.ok(state.wrong.includes("identity-authentication")); assert.equal(state.demoHistory.length, 2);
  console.log("PASS filtered server results preserve original/repeated item numbers and stored answers; direct retry server-grades a fresh attempt without changing the original result");

  await page.getByRole("link", { name: "제출 결과 보기", exact: true }).click();
  await page.waitForURL(`**/exams/results/${fresh.attemptId}`);
  await expect(page.getByText("문제 1 / 1 · 정답", { exact: true })).toBeVisible();
  const beforeEmpty = requests.length;
  await page.getByRole("button", { name: "오답 0문항", exact: true }).click();
  await expect(page.getByText("오답 문항이 없습니다.", { exact: true })).toBeVisible();
  await expect(page.getByRole("navigation", { name: "제출 문항 검토" })).toHaveCount(0);
  await expect(page.getByRole("link", { name: "새 시도로 다시 풀기" })).toHaveCount(0);
  assert.deepEqual((await new AxeBuilder({ page }).include(".narrow-column").analyze()).violations, []);
  for (const width of [320, 375, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `empty review filter must fit ${width}px`);
  }
  await page.setViewportSize({ width: 375, height: 900 });
  await page.screenshot({ path: new URL("empty-review-375.png", screenshots).pathname, fullPage: true });
  await page.getByRole("button", { name: "미응답 0문항", exact: true }).click();
  await expect(page.getByText("미응답 문항이 없습니다.", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "전체 문항 보기", exact: true }).click();
  await expect(page.getByText("문제 1 / 1 · 정답", { exact: true })).toBeVisible();
  assert.equal(requests.length, beforeEmpty);
  await page.getByRole("button", { name: "미응답 0문항", exact: true }).click();
  await page.getByRole("link", { name: "새 데모 시작", exact: true }).click();
  await page.getByRole("link", { name: "접근 통제 미니 모의고사 서버 결과 다시 확인", exact: true }).click();
  await page.waitForURL(`**/exams/results/${attempt.attemptId}`);
  await expect(page.getByRole("button", { name: "전체 8문항", exact: true })).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByText("문제 1 / 8 · 정답", { exact: true })).toBeVisible();
  const reopened = await page.evaluate(() => JSON.parse(localStorage.getItem("security-learning-state")));
  assert.ok(!reopened.wrong.includes("least-privilege")); assert.equal(reopened.demoHistory.length, 2);
  for (const width of [320, 375, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `result review must fit ${width}px`);
  }
  await page.screenshot({ path: new URL("review-all-1440.png", screenshots).pathname, fullPage: true });
  assert.deepEqual(errors, []);
  console.log("PASS empty incorrect/unanswered filters recover to the full list; a different result resets review state, with keyboard, responsive and Axe checks");
} finally { await context.close(); await browser.close(); }
