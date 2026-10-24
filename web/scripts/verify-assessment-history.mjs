import assert from "node:assert/strict";
import { fileURLToPath } from "node:url";
import { mkdir } from "node:fs/promises";
import { chromium, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const base = process.env.BASE_URL ?? "http://localhost:3000";
const api = "/api/demo/assessments/attempts";
const browser = await chromium.launch({ headless: true, args: ["--no-zygote", "--disable-gpu"], ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}) });
console.log(`BROWSER_VERSION ${browser.version()}`);
const screenshots = new URL(`../test-results/assessment-history-browser/${process.env.BROWSER_MODE ?? "production"}/`, import.meta.url);
await mkdir(screenshots, { recursive: true });
let context;
const records = [];
async function submit(assessmentId) {
  const created = await context.request.post(`${base}${api}`, { headers: { origin: base }, data: { assessmentId } });
  assert.equal(created.status(), 201);
  const attempt = await created.json();
  const response = await context.request.post(`${base}${api}/${attempt.attemptId}/submit`, {
    headers: { origin: base }, data: { assessmentId, answers: attempt.items.map(item => ({ itemId: item.itemId, choice: null })) },
  });
  assert.equal(response.status(), 200);
  return response.json();
}
try {
  context = await browser.newContext({ locale: "ko-KR", viewport: { width: 375, height: 900 } });
  const page = await context.newPage();
  const errors = []; page.on("pageerror", error => errors.push(error.message));
  const exam = await submit("demo-access"), quiz = await submit("quiz-q-5");
  for (const result of [exam, quiz]) {
    await page.goto(`${base}/exams/results/${result.attemptId}`);
    await page.getByRole("heading", { name: "연습을 마쳤어요" }).waitFor();
  }
  const reads = [];
  page.on("request", request => { if (request.url().includes(api) && request.method() === "GET") reads.push(request.url()); });
  await page.goto(`${base}/exams`);
  const history = page.getByRole("region", { name: "최근 제출 기록" });
  await expect(history.getByRole("link")).toHaveCount(2);
  assert.match(await history.getByRole("link").first().getAttribute("href"), new RegExp(`${quiz.attemptId}$`));
  assert.deepEqual(reads, [], "the local lookup list must not prefetch private result data");
  records.push(...await page.evaluate(() => JSON.parse(localStorage.getItem("security-learning-state")).demoHistory));
  for (const width of [320, 375, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `history layout must fit ${width}px`);
  }
  await page.setViewportSize({ width: 375, height: 900 });
  assert.deepEqual((await new AxeBuilder({ page }).include('section[aria-labelledby="demo-history-title"]').analyze()).violations, []);
  await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
  await history.screenshot({ path: fileURLToPath(new URL("recent-records-375.png", screenshots)) });
  await history.getByRole("link", { name: "접근 통제 미니 모의고사 서버 결과 다시 확인" }).focus();
  await page.keyboard.press("Enter");
  await page.waitForURL(`**/exams/results/${exam.attemptId}`);
  await expect(page.getByText("문제 1 / 8 · 미응답", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "8번 문항 검토 · 미응답" }).click();
  await page.getByRole("link", { name: "새 데모 시작" }).click();
  await page.getByRole("link", { name: "쪽지시험 · 문제 5 서버 결과 다시 확인" }).click();
  await page.waitForURL(`**/exams/results/${quiz.attemptId}`);
  await expect(page.getByText("문제 1 / 1 · 미응답", { exact: true })).toBeVisible();
  await expect(page.getByRole("heading", { name: quiz.items[0].prompt })).toBeVisible();
  assert.ok(reads.some(url => url.endsWith(exam.attemptId)) && reads.some(url => url.endsWith(quiz.attemptId)));
  assert.equal(await page.evaluate(() => JSON.parse(localStorage.getItem("security-learning-state")).demoHistory.length), 2);
  assert.deepEqual(errors, []);
  console.log("PASS recent exam/quiz history reopens owned server results with keyboard navigation, bounded layouts, Axe and no private prefetch or duplicate history");

  const stranger = await browser.newContext({ locale: "ko-KR", viewport: { width: 375, height: 900 } });
  try {
    await stranger.addInitScript(({ origin, history }) => {
      if (location.origin === origin) localStorage.setItem("security-learning-state", JSON.stringify({ completed: [], wrong: [], reviewed: [], demoHistory: history }));
    }, { origin: base, history: records.map(record => ({ ...record, correct: record.total })) });
    const outsider = await stranger.newPage();
    const requests = []; outsider.on("request", request => { if (request.url().includes(api)) requests.push(request.method()); });
    await outsider.goto(`${base}/exams`);
    await expect(outsider.getByRole("region", { name: "최근 제출 기록" }).getByRole("link")).toHaveCount(2);
    assert.equal(await outsider.getByText(/8개 정답|1개 정답/).count(), 0, "editable score summaries must not be presented as a result");
    const denied = outsider.waitForResponse(response => response.url().endsWith(`${api}/${quiz.attemptId}`));
    await outsider.getByRole("link", { name: "쪽지시험 · 문제 5 서버 결과 다시 확인" }).click();
    assert.equal((await denied).status(), 404);
    await expect(outsider.getByRole("alert").filter({ hasText: "찾을 수 없습니다" })).toBeVisible();
    await expect(outsider.getByRole("heading", { name: "연습을 마쳤어요" })).toHaveCount(0);
    await expect(outsider.getByText(quiz.items[0].explanation, { exact: true })).toHaveCount(0);
    const retry = outsider.waitForResponse(response => response.url().endsWith(`${api}/${quiz.attemptId}`));
    await outsider.getByRole("button", { name: "다시 조회" }).click(); assert.equal((await retry).status(), 404);
    assert.deepEqual(requests, ["GET", "GET"], "reopening/retrying never creates or resubmits an attempt");
    await outsider.screenshot({ path: fileURLToPath(new URL("unowned-history-375.png", screenshots)), fullPage: true });
    console.log("PASS copied local history and forged scores cannot authorize a result; failed lookup/retry stays 404 without grading or cached-answer fallback");
  } finally { await stranger.close(); }
} finally { await context?.close(); await browser.close(); }
