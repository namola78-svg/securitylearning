import assert from "node:assert/strict";
import { fileURLToPath } from "node:url";
import { mkdir } from "node:fs/promises";
import { chromium, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const base = process.env.BASE_URL ?? "http://localhost:3000";
const api = "/api/demo/assessments/attempts";
const selection = process.env.REVIEW_CASE ?? "all";
assert.ok(["all", "resume", "retry"].includes(selection), "invalid REVIEW_CASE");
if (process.env.CI) assert.equal(selection, "all", "CI runs all result review groups");
const browser = await chromium.launch({ headless: true, args: ["--no-zygote", "--disable-gpu"], ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}) });
console.log(`BROWSER_VERSION ${browser.version()}`);
const context = await browser.newContext({ locale: "ko-KR", viewport: { width: 375, height: 900 } });
const screenshots = new URL(`../test-results/assessment-review-browser/${process.env.BROWSER_MODE ?? "production"}/`, import.meta.url);
await mkdir(screenshots, { recursive: true });
try {
  if (selection === "all") {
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
  await page.getByRole("region", { name: "문항별 복습" }).screenshot({ path: fileURLToPath(new URL("review-filters-375.png", screenshots)) });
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
  await page.screenshot({ path: fileURLToPath(new URL("empty-review-375.png", screenshots)), fullPage: true });
  await page.getByRole("button", { name: "미응답 0문항", exact: true }).click();
  await expect(page.getByText("미응답 문항이 없습니다.", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "전체 문항 보기", exact: true }).click();
  await expect(page.getByText("문제 1 / 1 · 정답", { exact: true })).toBeVisible();
  assert.equal(requests.length, beforeEmpty);
  await page.getByRole("button", { name: "미응답 0문항", exact: true }).click();
  await page.getByRole("link", { name: "새 데모 시작", exact: true }).click();
  await page.getByRole("link", { name: "접근 통제 미니 모의고사 서버 결과 다시 확인", exact: true }).click();
  await page.waitForURL(`**/exams/results/${attempt.attemptId}`);
  await expect(page.getByRole("button", { name: "오답 2문항", exact: true })).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByText("문제 6 / 8 · 오답", { exact: true })).toBeVisible();
  const reopened = await page.evaluate(() => JSON.parse(localStorage.getItem("security-learning-state")));
  assert.ok(!reopened.wrong.includes("least-privilege")); assert.equal(reopened.demoHistory.length, 2);
  for (const width of [320, 375, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `result review must fit ${width}px`);
  }
  await page.screenshot({ path: fileURLToPath(new URL("review-all-1440.png", screenshots)), fullPage: true });
  assert.deepEqual(errors, []);
  console.log("PASS empty incorrect/unanswered filters recover to the full list; results retain independent review positions, with keyboard, responsive and Axe checks");
  }
  if (selection !== "retry") {
    const created = await context.request.post(`${base}${api}`, { headers: { origin: base }, data: { assessmentId: "demo-access" } });
    assert.equal(created.status(), 201); const attempt = await created.json();
    const graded = await context.request.post(`${base}${api}/${attempt.attemptId}/submit`, { headers: { origin: base }, data: {
      assessmentId: attempt.assessmentId, answers: attempt.items.map((item, i) => ({ itemId: item.itemId, choice: [1, 0, null, null, null, 0, null, null][i] })),
    } });
    assert.equal(graded.status(), 200); const original = await graded.json();
    const page = await context.newPage(), requests = [], errors = [];
    page.on("pageerror", error => errors.push(error.message));
    page.on("request", request => { if (request.url().includes(api)) requests.push(request.method()); });
    await page.addInitScript(() => {
      const set = Storage.prototype.setItem;
      Storage.prototype.setItem = function(key, value) {
        if (window.denyReviewWrite && this === sessionStorage) throw new Error("denied review write");
        return set.call(this, key, value);
      };
    });
    const url = `${base}/exams/results/${attempt.attemptId}`;
    await page.goto(url); await page.getByRole("heading", { name: "연습을 마쳤어요" }).waitFor();
    await page.getByRole("button", { name: "오답 2문항", exact: true }).click();
    await page.getByRole("button", { name: "6번 문항 검토 · 오답", exact: true }).focus(); await page.keyboard.press("Enter");
    const learning = await page.evaluate(() => localStorage.getItem("security-learning-state"));
    await page.getByRole("link", { name: "관련 개념 보기", exact: true }).click(); await page.waitForURL("**/concepts/least-privilege");
    await page.goBack(); await expect(page.getByText("문제 6 / 8 · 오답", { exact: true })).toBeVisible();
    await expect(page.getByRole("button", { name: "오답 2문항", exact: true })).toHaveAttribute("aria-pressed", "true");
    let release; const gate = new Promise(resolve => { release = resolve; });
    const handler = async route => { await gate; await route.continue(); };
    await page.route(`${base}${api}/${attempt.attemptId}`, handler);
    try {
      await page.reload(); await expect(page.getByText("서버의 제출 결과를 확인하고 있습니다…", { exact: true })).toBeVisible();
      await expect(page.getByRole("group", { name: "검토할 문항 유형" })).toHaveCount(0);
      await expect(page.getByText(original.items[5].explanation, { exact: true })).toHaveCount(0);
    } finally { release(); }
    await expect(page.getByText("문제 6 / 8 · 오답", { exact: true })).toBeVisible();
    await page.unroute(`${base}${api}/${attempt.attemptId}`, handler);
    await expect(page.getByText(/모든 사용자에게 동일한 관리자 권한을 부여한다 · 선택한 답/)).toBeVisible();
    assert.equal(await page.evaluate(() => localStorage.getItem("security-learning-state")), learning);
    assert.ok(requests.length >= 2); assert.ok(requests.every(method => method === "GET"), "review restoration never posts");
    const copied = await page.evaluate(() => sessionStorage.getItem("securitylearning-demo-review-v1"));
    const stranger = await browser.newContext({ locale: "ko-KR" });
    try {
      await stranger.addInitScript(value => sessionStorage.setItem("securitylearning-demo-review-v1", value), copied);
      const outsider = await stranger.newPage(); const rejected = outsider.waitForResponse(response => response.url() === `${base}${api}/${attempt.attemptId}`);
      await outsider.goto(url); assert.equal((await rejected).status(), 404);
      await expect(outsider.locator(".result-panel").getByRole("alert")).toContainText("찾을 수 없습니다");
      await expect(outsider.getByRole("group", { name: "검토할 문항 유형" })).toHaveCount(0);
      await expect(outsider.getByText(original.items[5].explanation, { exact: true })).toHaveCount(0);
      assert.equal(await outsider.evaluate(() => localStorage.getItem("security-learning-state")), null);
    } finally { await stranger.close(); }
    await page.evaluate(() => { window.denyReviewWrite = true; });
    const beforeControls = requests.length;
    await page.getByRole("button", { name: "미응답 5문항", exact: true }).click();
    await page.getByRole("button", { name: "8번 문항 검토 · 미응답", exact: true }).click();
    await expect(page.getByText("문제 8 / 8 · 미응답", { exact: true })).toBeVisible();
    assert.equal(requests.length, beforeControls);
    await page.reload(); await expect(page.getByText("문제 6 / 8 · 오답", { exact: true })).toBeVisible();
    assert.deepEqual((await new AxeBuilder({ page }).include(".narrow-column").analyze()).violations, []);
    for (const width of [320, 375, 1440]) {
      await page.setViewportSize({ width, height: 900 });
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    }
    await page.setViewportSize({ width: 375, height: 900 });
    await page.locator(".quiz-panel").evaluate(element => element.scrollIntoView({ block: "center", behavior: "instant" }));
    await page.screenshot({ path: fileURLToPath(new URL("resumed-review-375.png", screenshots)) });
    const unchanged = await context.request.get(`${base}${api}/${attempt.attemptId}`);
    assert.equal(unchanged.status(), 200); assert.deepEqual(await unchanged.json(), original); assert.deepEqual(errors, []);
    console.log("PASS owned review resumes its incorrect filter and distinct repeated item after concept return/reload; pending/unowned reads expose no cached result, denied storage keeps controls usable, and server answers/history remain unchanged with keyboard/responsive/Axe checks");
    await page.close();
  }
  if (selection !== "resume") {
    const retryContext = await browser.newContext({ locale: "ko-KR", viewport: { width: 375, height: 900 } });
    try {
    const created = await retryContext.request.post(`${base}${api}`, { headers: { origin: base }, data: { assessmentId: "demo-access" } });
    assert.equal(created.status(), 201); const attempt = await created.json();
    const graded = await retryContext.request.post(`${base}${api}/${attempt.attemptId}/submit`, { headers: { origin: base }, data: {
      assessmentId: attempt.assessmentId, answers: attempt.items.map(item => ({ itemId: item.itemId, choice: null })),
    } });
    assert.equal(graded.status(), 200); const original = await graded.json();
    const preference = JSON.stringify([{ attemptId: attempt.attemptId, filter: "unanswered", itemId: "item-6" }]);
    const fresh = await browser.newContext({ locale: "ko-KR", viewport: { width: 375, height: 900 } });
    try {
      for (const [owner, session] of [[true, retryContext], [false, fresh]]) {
        const page = await session.newPage(), requests = [], errors = [];
        page.on("pageerror", error => errors.push(error.message));
        page.on("request", request => { if (request.url().includes(api)) requests.push(request.method()); });
        await page.addInitScript(value => sessionStorage.setItem("securitylearning-demo-review-v1", value), preference);
        let release; const gate = new Promise(resolve => { release = resolve; }); let first = true;
        await page.route(`${base}${api}/${attempt.attemptId}`, async route => {
          if (first) { first = false; if (owner) { await route.abort("failed"); return; } await route.continue(); return; }
          await gate; await route.continue();
        });
        try {
          await page.goto(`${base}/exams/results/${attempt.attemptId}`);
          const panel = page.locator(".result-panel");
          await expect(panel.getByRole("alert")).toContainText(owner ? "서버 응답을 확인하지 못했습니다" : "찾을 수 없습니다");
          const retry = panel.getByRole("button", { name: "다시 조회", exact: true });
          await retry.focus(); await page.keyboard.press("Enter");
          await expect(panel).toHaveAttribute("aria-busy", "true");
          await expect(panel.getByRole("status")).toHaveText("서버의 제출 결과를 확인하고 있습니다…");
          await expect(panel.getByRole("alert")).toHaveCount(0); await expect(retry).toHaveCount(0);
          await expect(page.getByRole("group", { name: "검토할 문항 유형" })).toHaveCount(0);
          assert.equal(await page.evaluate(() => localStorage.getItem("security-learning-state")), null);
          await expect.poll(() => requests.length).toBe(2); assert.deepEqual(requests, ["GET", "GET"]);
          if (owner) {
            assert.deepEqual((await new AxeBuilder({ page }).include(".result-panel").analyze()).violations, []);
            for (const width of [320, 375, 1440]) {
              await page.setViewportSize({ width, height: 900 });
              assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
            }
            await page.setViewportSize({ width: 375, height: 900 });
            await panel.evaluate(element => element.scrollIntoView({ block: "center", behavior: "instant" }));
            await panel.screenshot({ path: fileURLToPath(new URL("pending-result-retry-375.png", screenshots)) });
          }
          release();
          if (owner) {
            await expect(page.getByText("문제 6 / 8 · 미응답", { exact: true })).toBeVisible();
            assert.equal(await page.evaluate(() => JSON.parse(localStorage.getItem("security-learning-state")).demoHistory.length), 1);
          } else {
            await expect(panel).toHaveAttribute("aria-busy", "false");
            await expect(panel.getByRole("alert")).toContainText("찾을 수 없습니다"); await expect(retry).toBeVisible();
            await expect(page.getByRole("group", { name: "검토할 문항 유형" })).toHaveCount(0);
            assert.equal(await page.evaluate(() => localStorage.getItem("security-learning-state")), null);
          }
          assert.deepEqual(requests, ["GET", "GET"]); assert.deepEqual(errors, []);
        } finally { release(); await page.close(); }
      }
      const unchanged = await retryContext.request.get(`${base}${api}/${attempt.attemptId}`);
      assert.equal(unchanged.status(), 200); assert.deepEqual(await unchanged.json(), original);
      console.log("PASS result retries show an accessible pending state without stale errors/duplicate actions or local fallback; one owned GET restores the saved review, an unowned retry stays 404/actionable, and server results remain unchanged with keyboard/responsive/Axe checks");
    } finally { await fresh.close(); }
    } finally { await retryContext.close(); }
  }
} finally { await context.close(); await browser.close(); }
