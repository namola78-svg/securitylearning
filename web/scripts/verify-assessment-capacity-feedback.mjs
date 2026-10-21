import assert from "node:assert/strict";
import { mkdir } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { chromium, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const base = new URL(process.env.BASE_URL ?? "http://localhost:3000");
assert.equal(base.protocol, "http:"); assert.ok(["localhost", "127.0.0.1"].includes(base.hostname), "owned loopback app only");
const api = "/api/demo/assessments/attempts";
const browser = await chromium.launch({ headless: true, args: ["--no-zygote", "--disable-gpu"], ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}) });
console.log(`BROWSER_VERSION ${browser.version()}`);
const screenshots = new URL(`../test-results/assessment-capacity-feedback-browser/${process.env.BROWSER_MODE ?? "production"}/`, import.meta.url);
await mkdir(screenshots, { recursive: true });
async function session() {
  const context = await browser.newContext({ locale: "ko-KR", viewport: { width: 375, height: 900 } });
  const created = [];
  for (let index = 0; index < 16; index++) {
    const response = await context.request.post(`${base.origin}${api}`, { headers: { origin: base.origin }, data: { assessmentId: index === 1 ? "demo-foundations" : "quiz-q-1" } });
    assert.equal(response.status(), 201); created.push(await response.json());
  }
  const quiz = created[0], exam = created[1];
  const response = await context.request.post(`${base.origin}${api}/${quiz.attemptId}/submit`, {
    headers: { origin: base.origin }, data: { assessmentId: quiz.assessmentId, answers: [{ itemId: quiz.items[0].itemId, choice: null }] },
  });
  assert.equal(response.status(), 200); const result = await response.json();
  const page = await context.newPage(), errors = [], requests = [];
  page.on("pageerror", error => errors.push(error.message));
  page.on("request", request => { if (request.url().includes(api)) requests.push({ method: request.method(), url: request.url() }); });
  await page.addInitScript(({ exam, result }) => {
    sessionStorage.setItem("securitylearning-demo-active-v1", exam.attemptId);
    sessionStorage.setItem(`securitylearning-demo-answers-v1:${exam.attemptId}`, '{"item-2":0}');
    sessionStorage.setItem(`securitylearning-demo-position-v1:${exam.attemptId}`, "item-2");
    localStorage.setItem("security-learning-state", JSON.stringify({ completed: [], wrong: [], reviewed: [], demoHistory: [{
      attemptId: result.attemptId, assessmentId: result.assessmentId, submittedAt: result.submittedAt, correct: result.correct, total: result.total,
    }] }));
  }, { exam, result });
  return { context, page, exam, result, errors, requests };
}
async function verifyNotice(page, file) {
  const notice = page.getByRole("region", { name: "새 데모를 잠시 시작할 수 없습니다", exact: true });
  await expect(notice).toBeVisible(); await expect(notice).toBeFocused();
  await expect(notice.getByRole("alert")).toContainText("한도에 도달");
  await expect(notice).toContainText("생성 후 30분");
  assert.deepEqual((await new AxeBuilder({ page }).include(".demo-recovery-notice").analyze()).violations, []);
  for (const width of [320, 375, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    assert.ok(await page.evaluate(() => window.document.documentElement.scrollWidth <= window.innerWidth), `capacity notice fits ${width}px`);
  }
  await page.setViewportSize({ width: 375, height: 900 }); await notice.screenshot({ path: fileURLToPath(new URL(file, screenshots)) });
  return notice;
}
async function storage(page, exam) {
  return page.evaluate(id => ({ active: sessionStorage.getItem("securitylearning-demo-active-v1"),
    draft: sessionStorage.getItem(`securitylearning-demo-answers-v1:${id}`),
    position: sessionStorage.getItem(`securitylearning-demo-position-v1:${id}`), state: localStorage.getItem("security-learning-state") }), exam.attemptId);
}
try {
  {
    const { context, page, exam, result, errors, requests } = await session();
    try {
      const searchHref = "/search?q=%EA%B6%8C%ED%95%9C&course=security-engineer";
      await page.goto(`${base.origin}/quiz?question=q-1&search=${encodeURIComponent(searchHref)}`); const saved = await storage(page, exam);
      await page.getByRole("radio").nth(0).check();
      const refused = page.waitForResponse(response => response.url() === `${base.origin}${api}`);
      await page.getByRole("button", { name: "답안 제출", exact: true }).click();
      const response = await refused; assert.equal(response.status(), 503); assert.equal(response.headers()["x-demo-error"], "DEMO_CAPACITY_REACHED");
      const notice = await verifyNotice(page, "quiz-capacity-375.png");
      await expect(page.getByRole("radio").nth(0)).toBeChecked();
      await expect(page.getByRole("link", { name: "검색 결과로 돌아가기", exact: true })).toHaveAttribute("href", searchHref);
      const conceptHref = await page.getByRole("link", { name: "관련 개념 보기", exact: true }).getAttribute("href");
      assert.equal(new URL(conceptHref, base).searchParams.get("search"), searchHref);
      await expect(page.getByRole("button", { name: "새 문항 시도", exact: true })).toHaveCount(0);
      await expect(notice.getByRole("link", { name: "저장된 시도 확인", exact: true })).toHaveAttribute("href", `/exams?search=${encodeURIComponent(searchHref)}`);
      assert.equal(requests.length, 1); assert.equal(requests[0].method, "POST");
      assert.deepEqual(await storage(page, exam), saved);
      const history = notice.getByRole("link", { name: "최근 제출 기록 보기", exact: true });
      await history.focus(); await page.keyboard.press("Enter");
      await page.waitForURL(url => url.pathname === "/exams" && url.searchParams.get("search") === searchHref && url.hash === "#demo-history-title");
      await page.getByText("문제 2 / 5", { exact: true }).waitFor();
      await expect(page.getByRole("heading", { name: "최근 제출 기록", exact: true })).toBeFocused();
      const lookup = page.getByRole("link", { name: "쪽지시험 · 문제 1 서버 결과 다시 확인", exact: true });
      await lookup.focus(); await page.keyboard.press("Enter");
      await page.waitForURL(url => url.pathname === `/exams/results/${result.attemptId}` && url.searchParams.get("search") === searchHref);
      await page.getByRole("heading", { name: "연습을 마쳤어요", exact: true }).waitFor();
      assert.equal(requests.filter(row => row.method === "POST").length, 1, "lookup links must never repeat creation or submit");
      assert.equal((await storage(page, exam)).active, exam.attemptId);
      assert.equal((await storage(page, exam)).draft, saved.draft);
      const stored = await (await context.request.get(`${base.origin}${api}/${result.attemptId}`)).json();
      assert.deepEqual(stored, result); assert.deepEqual(errors, []);
      console.log("PASS real capacity refusal preserves the quiz choice/draft/history and offers keyboard-accessible owned result lookup with responsive/Axe checks");
    } finally { await context.close(); }
  }
  {
    const { context, page, exam, errors, requests } = await session();
    try {
      let lookups = 0;
      await page.route(`${base.origin}${api}/${exam.attemptId}`, async route => {
        if (++lookups === 1) await route.abort("failed"); else await route.continue();
      });
      await page.goto(`${base.origin}/exams`);
      await page.getByRole("button", { name: "저장된 시도 다시 확인", exact: true }).waitFor();
      const saved = await storage(page, exam);
      await page.getByRole("button", { name: /보안 기초 점검/ }).click();
      const refused = page.waitForResponse(response => response.url() === `${base.origin}${api}`);
      await page.getByRole("button", { name: "데모 시작", exact: true }).click();
      assert.equal((await refused).status(), 503);
      const notice = await verifyNotice(page, "exam-capacity-375.png");
      await expect(page.getByRole("button", { name: "저장된 시도 다시 확인", exact: true })).toHaveCount(1);
      assert.deepEqual(await storage(page, exam), saved);
      const retry = notice.getByRole("button", { name: "저장된 시도 다시 확인", exact: true });
      await retry.focus(); await page.keyboard.press("Enter");
      await page.getByText("문제 2 / 5", { exact: true }).waitFor();
      await expect(page.getByRole("radio").nth(0)).toBeChecked();
      await expect(notice).toHaveCount(0);
      assert.equal(lookups, 2); assert.equal(requests.filter(row => row.method === "POST").length, 1);
      assert.deepEqual(await storage(page, exam), saved);
      const stored = await (await context.request.get(`${base.origin}${api}/${exam.attemptId}`)).json();
      assert.deepEqual(stored, exam); assert.deepEqual(errors, []);
      console.log("PASS exam capacity feedback keeps one recovery action and restores the retained owned draft/item through GET only without another creation or submission");
    } finally { await context.close(); }
  }
} finally { await browser.close(); }
