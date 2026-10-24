import assert from "node:assert/strict";
import { fileURLToPath } from "node:url";
import { mkdir } from "node:fs/promises";
import { chromium, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const base = process.env.BASE_URL ?? "http://localhost:3000";
const api = "/api/demo/assessments/attempts";
const selection = process.env.ANSWER_CHECK_CASE ?? "all";
assert.ok(["all", "unanswered", "marks"].includes(selection), "invalid ANSWER_CHECK_CASE");
if (process.env.CI) assert.equal(selection, "all", "CI runs all answer-check groups");
const browser = await chromium.launch({ headless: true, args: ["--no-zygote", "--disable-gpu"], ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}) });
console.log(`BROWSER_VERSION ${browser.version()}`);
const screenshots = new URL(`../test-results/assessment-answer-check-browser/${process.env.BROWSER_MODE ?? "production"}/`, import.meta.url);
await mkdir(screenshots, { recursive: true });
async function start(page, eight = false) {
  await page.goto(`${base}/exams`);
  await page.getByRole("button", { name: eight ? /접근 통제 미니/ : /보안 기초 점검/ }).click();
  const created = page.waitForResponse(response => response.url() === `${base}${api}` && response.request().method() === "POST");
  await page.getByRole("button", { name: "데모 시작", exact: true }).click();
  const response = await created; assert.equal(response.status(), 201);
  await page.getByText(`문제 1 / ${eight ? 8 : 5}`, { exact: true }).waitFor();
  return response.json();
}
try {
  if (selection === "all") {
    const context = await browser.newContext({ locale: "ko-KR", viewport: { width: 375, height: 900 } });
    try {
      const page = await context.newPage(), errors = [], submissions = [];
      page.on("pageerror", error => errors.push(error.message));
      page.on("request", request => { if (request.url().endsWith("/submit")) submissions.push(request.postDataJSON()); });
      const attempt = await start(page, true);
      await page.getByRole("radio").nth(0).check();
      await page.getByRole("button", { name: "답안 점검", exact: true }).focus(); await page.keyboard.press("Enter");
      const panel = page.getByRole("region", { name: "제출 전 답안 점검" });
      await expect(panel.getByRole("button", { name: /번 문제 보기/ })).toHaveCount(8);
      await expect(page.getByText("응답 1 / 8 · 미응답 7", { exact: true })).toBeVisible();
      await panel.getByRole("button", { name: "6번 문제 보기 · 미응답", exact: true }).focus(); await page.keyboard.press("Enter");
      await page.getByRole("radio").nth(1).check();
      await expect(page.getByText("응답 2 / 8 · 미응답 6", { exact: true })).toBeVisible();
      await page.getByRole("button", { name: "선택 지우기", exact: true }).focus(); await page.keyboard.press("Enter");
      await expect(page.getByText("응답 1 / 8 · 미응답 7", { exact: true })).toBeVisible();
      await expect(panel.getByRole("button", { name: "1번 문제 보기 · 응답", exact: true })).toBeVisible();
      await expect(panel.getByRole("button", { name: "6번 문제 보기 · 미응답", exact: true })).toHaveAttribute("aria-current", "step");
      assert.deepEqual(await page.evaluate(id => JSON.parse(sessionStorage.getItem(`securitylearning-demo-answers-v1:${id}`)), attempt.attemptId), { "item-1": 0 });
      assert.equal(await page.evaluate(() => localStorage.getItem("security-learning-state")), null);
      assert.equal(submissions.length, 0, "optional checking/clearing never submits or grades");
      assert.doesNotMatch(await panel.innerText(), /정답|오답|해설/);
      assert.deepEqual((await new AxeBuilder({ page }).include(".quiz-panel").analyze()).violations, []);
      for (const width of [320, 375, 1440]) {
        await page.setViewportSize({ width, height: 900 });
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `answer check must fit ${width}px`);
      }
      await page.setViewportSize({ width: 375, height: 900 });
      await panel.evaluate(element => element.scrollIntoView({ block: "center", behavior: "instant" }));
      await panel.screenshot({ path: fileURLToPath(new URL("answer-check-375.png", screenshots)) });
      await page.reload(); await page.getByText("문제 6 / 8", { exact: true }).waitFor();
      for (const radio of await page.getByRole("radio").all()) await expect(radio).not.toBeChecked();
      await page.getByRole("button", { name: "1번 문제로 이동", exact: true }).click();
      await expect(page.getByRole("radio").nth(0)).toBeChecked();
      await expect(page.getByText("응답 1 / 8 · 미응답 7", { exact: true })).toBeVisible();
      await page.getByRole("button", { name: "6번 문제로 이동", exact: true }).click();
      for (const radio of await page.getByRole("radio").all()) await expect(radio).not.toBeChecked();
      await page.getByRole("button", { name: "2번 문제로 이동", exact: true }).click(); await page.getByRole("radio").nth(1).check();
      const posted = page.waitForResponse(response => response.url().endsWith(`/${attempt.attemptId}/submit`));
      await page.getByRole("button", { name: "시험 제출", exact: true }).click(); await page.getByRole("button", { name: "제출하고 결과 보기", exact: true }).click();
      const response = await posted; assert.equal(response.status(), 200); const result = await response.json();
      assert.deepEqual(submissions[0].answers.map(answer => answer.choice), [0, 1, null, null, null, null, null, null]);
      assert.equal(result.items[0].selectedChoice, 0); assert.equal(result.items[5].selectedChoice, null); assert.equal(result.items[5].outcome, "unanswered");
      assert.equal(result.correct, 1); assert.equal(submissions.length, 1);
      await page.waitForURL(`**/exams/results/${attempt.attemptId}`);
      await page.getByRole("heading", { name: "연습을 마쳤어요" }).waitFor();
      await page.getByRole("button", { name: "6번 문항 검토 · 미응답", exact: true }).click();
      await expect(page.getByText("선택한 답: 미응답", { exact: true })).toBeVisible();
      assert.deepEqual(errors, []);
      console.log("PASS optional answer checking preserves repeated-item identity, keyboard navigation, clear/reload draft state and the exact manually submitted null choice, with responsive/Axe checks");
    } finally { await context.close(); }
  }
  if (selection === "all") {
    const context = await browser.newContext({ locale: "ko-KR", viewport: { width: 375, height: 900 } });
    try {
      const page = await context.newPage(), submissions = [], errors = [];
      page.on("pageerror", error => errors.push(error.message));
      page.on("request", request => { if (request.url().endsWith("/submit")) submissions.push(request.postDataJSON()); });
      await page.clock.install(); const attempt = await start(page);
      await page.getByRole("radio").nth(0).check();
      await page.evaluate(() => {
        const original = Storage.prototype.setItem;
        Storage.prototype.setItem = function(key, value) {
          if (this === sessionStorage && key.startsWith("securitylearning-demo-answers-v1:")) throw new DOMException("denied", "SecurityError");
          return original.call(this, key, value);
        };
      });
      await page.getByRole("button", { name: "선택 지우기", exact: true }).click();
      await expect(page.getByRole("status").filter({ hasText: "새로고침하면 마지막 변경을 잃을 수 있습니다" })).toBeVisible();
      await expect(page.getByText("응답 0 / 5 · 미응답 5", { exact: true })).toBeVisible();
      assert.deepEqual(await page.evaluate(id => JSON.parse(sessionStorage.getItem(`securitylearning-demo-answers-v1:${id}`)), attempt.attemptId), { "item-1": 0 }, "the refresh warning is required because a failed write leaves the earlier stored draft");
      await page.getByRole("button", { name: "답안 점검", exact: true }).click();
      await expect(page.getByRole("region", { name: "제출 전 답안 점검" }).getByRole("button", { name: /번 문제 보기/ })).toHaveCount(5);
      assert.deepEqual((await new AxeBuilder({ page }).include(".quiz-panel").analyze()).violations, []);
      await page.getByRole("status").filter({ hasText: "새로고침하면 마지막 변경을 잃을 수 있습니다" }).evaluate(element => element.scrollIntoView({ block: "center", behavior: "instant" }));
      await page.screenshot({ path: fileURLToPath(new URL("cleared-storage-warning-375.png", screenshots)) });
      const timed = page.waitForResponse(response => response.url().endsWith(`/${attempt.attemptId}/submit`));
      await page.clock.fastForward(601_000);
      const response = await timed; assert.equal(response.status(), 200); const result = await response.json();
      assert.equal(submissions.length, 1); assert.ok(submissions[0].answers.every(answer => answer.choice === null));
      assert.ok(result.items.every(item => item.selectedChoice === null && item.outcome === "unanswered")); assert.equal(result.correct, 0);
      await page.waitForURL(`**/exams/results/${attempt.attemptId}`); await page.getByRole("heading", { name: "연습을 마쳤어요" }).waitFor();
      await page.clock.fastForward(60_000); assert.equal(submissions.length, 1);
      assert.equal(await page.evaluate(() => JSON.parse(localStorage.getItem("security-learning-state")).demoHistory.length), 1);
      assert.deepEqual(errors, []);
      console.log("PASS clearing after denied storage writes explains refresh risk and timer zero submits the in-memory null answers once without restoring stale saved choices");
    } finally { await context.close(); }
  }
  if (selection === "all" || selection === "unanswered") {
    const context = await browser.newContext({ locale: "ko-KR", viewport: { width: 375, height: 900 } });
    try {
      const page = await context.newPage(), errors = [], requests = [];
      page.on("pageerror", error => errors.push(error.message));
      page.on("request", request => { if (request.url().includes(api)) requests.push({ method: request.method(), path: request.url(), body: request.postDataJSON() }); });
      const attempt = await start(page, true);
      for (let number = 1; number <= 5; number++) {
        await page.getByRole("button", { name: `${number}번 문제로 이동`, exact: true }).click(); await page.getByRole("radio").nth(0).check();
      }
      await page.getByRole("button", { name: "1번 문제로 이동", exact: true }).click();
      await page.getByRole("button", { name: "답안 점검", exact: true }).click();
      const panel = page.getByRole("region", { name: "제출 전 답안 점검" });
      const next = panel.getByRole("button", { name: "다음 미응답 문제로 이동", exact: true });
      const saved = await page.evaluate(id => sessionStorage.getItem(`securitylearning-demo-answers-v1:${id}`), attempt.attemptId);
      await next.focus(); await page.keyboard.press("Enter");
      await expect(page.getByText("문제 6 / 8", { exact: true })).toBeVisible();
      await expect(panel.getByRole("button", { name: "6번 문제 보기 · 미응답", exact: true })).toHaveAttribute("aria-current", "step");
      await expect(page.locator('input[type="radio"]:checked')).toHaveCount(0);
      assert.equal(await page.evaluate(id => sessionStorage.getItem(`securitylearning-demo-answers-v1:${id}`), attempt.attemptId), saved);
      assert.equal(await page.evaluate(() => localStorage.getItem("security-learning-state")), null);
      assert.deepEqual((await new AxeBuilder({ page }).include(".quiz-panel").analyze()).violations, []);
      for (const width of [320, 375, 1440]) {
        await page.setViewportSize({ width, height: 900 });
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      }
      await page.setViewportSize({ width: 375, height: 900 });
      await panel.evaluate(element => element.scrollIntoView({ block: "center", behavior: "instant" }));
      await panel.screenshot({ path: fileURLToPath(new URL("next-unanswered-375.png", screenshots)) });
      await page.reload(); await page.getByText("문제 6 / 8", { exact: true }).waitFor();
      await page.getByRole("button", { name: "답안 점검", exact: true }).click();
      for (let number = 6; number <= 8; number++) {
        await page.getByRole("radio").nth(0).check();
        if (number < 8) { await next.click(); await page.getByText(`문제 ${number + 1} / 8`, { exact: true }).waitFor(); }
      }
      await expect(next).toBeDisabled(); await expect(panel.getByText("미응답 문항이 없습니다.", { exact: true })).toBeVisible();
      await page.getByRole("button", { name: "2번 문제로 이동", exact: true }).click(); await page.getByRole("button", { name: "선택 지우기", exact: true }).click();
      await expect(next).toBeEnabled(); await page.getByRole("button", { name: "8번 문제로 이동", exact: true }).click();
      await next.click(); await page.getByText("문제 2 / 8", { exact: true }).waitFor();
      await next.click(); await page.getByText("문제 2 / 8", { exact: true }).waitFor();
      assert.equal(requests.filter(request => request.method === "POST").length, 1, "navigation only, with no submission");
      assert.equal(await page.evaluate(() => localStorage.getItem("security-learning-state")), null);
      let release; const gate = new Promise(resolve => { release = resolve; });
      await page.route(`${base}${api}/${attempt.attemptId}/submit`, async route => { await gate; await route.continue(); });
      const submitted = page.waitForResponse(response => response.url().endsWith(`/${attempt.attemptId}/submit`));
      try {
        await page.getByRole("button", { name: "시험 제출", exact: true }).click(); await page.getByRole("button", { name: "제출하고 결과 보기", exact: true }).click(); await expect(next).toBeDisabled();
        await expect(page.getByText("문제 2 / 8", { exact: true })).toBeVisible();
        assert.equal(await page.evaluate(id => sessionStorage.getItem(`securitylearning-demo-position-v1:${id}`), attempt.attemptId), "item-2");
      } finally { release(); }
      const response = await submitted; assert.equal(response.status(), 200); const result = await response.json();
      await page.waitForURL(`**/exams/results/${attempt.attemptId}`);
      assert.deepEqual(result.items.map(item => item.selectedChoice), [0, null, 0, 0, 0, 0, 0, 0]);
      assert.equal(requests.filter(request => request.path.endsWith("/submit")).length, 1); assert.deepEqual(errors, []);
      console.log("PASS next-unanswered navigation skips choice zero, preserves repeated occurrences/drafts and reload position, wraps safely, disables when complete/pending, and leaves the exact submitted answers unchanged with keyboard/responsive/Axe checks");
    } finally { await context.close(); }
  }
  if (selection === "all" || selection === "marks") {
    const context = await browser.newContext({ locale: "ko-KR", viewport: { width: 375, height: 900 } });
    const outsider = await browser.newContext({ locale: "ko-KR" });
    try {
      const page = await context.newPage(), errors = [], mutations = [];
      page.on("pageerror", error => errors.push(error.message));
      page.on("request", request => { if (request.method() === "POST" && request.url().includes(api)) mutations.push(request.postDataJSON()); });
      const attempt = await start(page, true);
      const toggle = page.getByRole("button", { name: "나중에 검토", exact: true });
      await page.getByRole("radio").nth(0).check(); await toggle.focus(); await page.keyboard.press("Enter");
      await expect(toggle).toHaveAttribute("aria-pressed", "true");
      await page.getByRole("button", { name: "6번 문제로 이동", exact: true }).click();
      await expect(toggle).toHaveAttribute("aria-pressed", "false");
      await page.getByRole("radio").nth(1).check(); await toggle.click();
      const saved = await page.evaluate(id => sessionStorage.getItem(`securitylearning-demo-answers-v1:${id}`), attempt.attemptId);
      await page.getByRole("button", { name: "답안 점검", exact: true }).click();
      const panel = page.getByRole("region", { name: "제출 전 답안 점검" });
      const next = panel.getByRole("button", { name: "다음 검토 표시로 이동", exact: true });
      await expect(panel.getByText("검토 표시 2개", { exact: true })).toBeVisible();
      await expect(panel.getByRole("button", { name: "6번 문제 보기 · 응답 · 검토 표시", exact: true })).toHaveAccessibleDescription("나중에 검토할 문항입니다.");
      await next.focus(); await page.keyboard.press("Enter"); await page.getByText("문제 1 / 8", { exact: true }).waitFor();
      await next.click(); await page.getByText("문제 6 / 8", { exact: true }).waitFor();
      assert.equal(await page.evaluate(id => sessionStorage.getItem(`securitylearning-demo-answers-v1:${id}`), attempt.attemptId), saved);
      assert.equal(mutations.length, 1); assert.equal(await page.evaluate(() => localStorage.getItem("security-learning-state")), null);
      await page.reload(); await page.getByText("문제 6 / 8", { exact: true }).waitFor();
      await expect(toggle).toHaveAttribute("aria-pressed", "true");
      await page.getByRole("button", { name: "답안 점검", exact: true }).click();
      await expect(panel.getByText("검토 표시 2개", { exact: true })).toBeVisible();
      assert.deepEqual((await new AxeBuilder({ page }).include(".quiz-panel").analyze()).violations, []);
      for (const width of [320, 375, 1440]) {
        await page.setViewportSize({ width, height: 900 });
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `review marks must fit ${width}px`);
      }
      await page.setViewportSize({ width: 375, height: 900 });
      await panel.evaluate(element => element.scrollIntoView({ block: "center", behavior: "instant" }));
      await panel.screenshot({ path: fileURLToPath(new URL("review-marks-375.png", screenshots)) });
      await toggle.screenshot({ path: fileURLToPath(new URL("review-mark-toggle-375.png", screenshots)) });
      const copied = await outsider.newPage(); await copied.goto(`${base}/exams`);
      await copied.evaluate(({ id }) => {
        sessionStorage.setItem("securitylearning-demo-active-v1", id);
        sessionStorage.setItem(`securitylearning-demo-marks-v1:${id}`, '["item-1","item-6"]');
      }, { id: attempt.attemptId });
      const denied = copied.waitForResponse(response => response.url().endsWith(`${api}/${attempt.attemptId}`));
      await copied.reload(); assert.equal((await denied).status(), 404);
      await expect(copied.getByRole("alert").filter({ hasText: "이 데모 시도를 찾을 수 없습니다" })).toBeVisible();
      await expect(copied.getByRole("button", { name: "나중에 검토", exact: true })).toHaveCount(0);
      await page.evaluate(() => {
        const original = Storage.prototype.setItem;
        Storage.prototype.setItem = function(key, value) {
          if (this === sessionStorage && key.startsWith("securitylearning-demo-marks-v1:")) throw new DOMException("denied", "SecurityError");
          return original.call(this, key, value);
        };
      });
      await toggle.click(); await expect(toggle).toHaveAttribute("aria-pressed", "false");
      await expect(page.getByRole("status").filter({ hasText: "새로고침하면 마지막 표시 변경을 잃을 수 있습니다" })).toBeVisible();
      await expect(panel.getByText("검토 표시 1개", { exact: true })).toBeVisible();
      await next.click(); await page.getByText("문제 1 / 8", { exact: true }).waitFor();
      let release; const gate = new Promise(resolve => { release = resolve; });
      await page.route(`${base}${api}/${attempt.attemptId}/submit`, async route => { await gate; await route.continue(); });
      const submitted = page.waitForResponse(response => response.url().endsWith(`/${attempt.attemptId}/submit`));
      try {
        await page.getByRole("button", { name: "시험 제출", exact: true }).click(); await page.getByRole("button", { name: "제출하고 결과 보기", exact: true }).click();
        await expect(toggle).toBeDisabled(); await expect(next).toBeDisabled();
        await expect(toggle).toHaveAttribute("aria-pressed", "true");
      } finally { release(); }
      const response = await submitted; assert.equal(response.status(), 200); const result = await response.json();
      await page.waitForURL(`**/exams/results/${attempt.attemptId}`);
      assert.deepEqual(result.items.map(item => item.selectedChoice), [0, null, null, null, null, 1, null, null]);
      assert.equal(mutations.length, 2); assert.deepEqual(Object.keys(mutations[1]).sort(), ["answers", "assessmentId"]);
      assert.equal(await page.evaluate(id => sessionStorage.getItem(`securitylearning-demo-marks-v1:${id}`), attempt.attemptId), null);
      assert.equal(await page.evaluate(() => JSON.parse(localStorage.getItem("security-learning-state")).demoHistory.length), 1);
      assert.deepEqual(errors, []);
      console.log("PASS per-attempt review marks preserve repeated occurrences, wrap and owned reload; copied marks cannot authorize access, denied writes remain usable, pending submission blocks edits and exact answers submit unchanged with keyboard/responsive/Axe checks");
    } finally { await outsider.close(); await context.close(); }
  }
} finally { await browser.close(); }
