import assert from "node:assert/strict";
import { mkdir } from "node:fs/promises";
import { chromium, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const base = process.env.BASE_URL ?? "http://localhost:3000";
const api = "/api/demo/assessments/attempts";
const selection = process.env.RESUME_CASE ?? "all";
assert.ok(["all", "position"].includes(selection), "invalid RESUME_CASE");
if (process.env.CI) assert.equal(selection, "all", "CI runs all restoration groups");
const browser = await chromium.launch({ headless: true, args: ["--no-zygote", "--disable-gpu"], ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}) });
console.log(`BROWSER_VERSION ${browser.version()}`);
const screenshots = new URL(`../test-results/assessment-resume-browser/${process.env.BROWSER_MODE ?? "production"}/`, import.meta.url);
await mkdir(screenshots, { recursive: true });
try {
  if (selection === "all") {
    const context = await browser.newContext({ locale: "ko-KR", viewport: { width: 375, height: 900 } });
    try {
      const page = await context.newPage(), requests = [], errors = [];
      page.on("pageerror", error => errors.push(error.message));
      page.on("request", request => { if (request.url().includes(api)) requests.push({ method: request.method(), url: request.url(), body: request.postDataJSON() }); });
      await page.clock.install(); await page.goto(`${base}/exams`);
      await page.getByRole("button", { name: /보안 기초 점검/ }).click();
      const created = page.waitForResponse(response => response.url() === `${base}${api}` && response.request().method() === "POST");
      await page.getByRole("button", { name: "데모 시작", exact: true }).click();
      const creation = await created; assert.equal(creation.status(), 201); const attempt = await creation.json();
      await page.getByText("문제 1 / 5", { exact: true }).waitFor(); await page.getByRole("radio").nth(1).check();
      await page.getByRole("button", { name: "2번 문제로 이동", exact: true }).click(); await page.getByRole("radio").nth(1).check();
      const saved = await page.evaluate(id => sessionStorage.getItem(`securitylearning-demo-answers-v1:${id}`), attempt.attemptId);
      await page.clock.fastForward(120_000);
      let offline = true;
      await page.route(`${base}${api}/${attempt.attemptId}`, route => offline ? route.abort("failed") : route.continue());
      await page.reload();
      const retry = page.getByRole("button", { name: "저장된 시도 다시 확인", exact: true }); await expect(retry).toBeVisible();
      await expect(page.getByRole("radio")).toHaveCount(0);
      assert.equal(await page.evaluate(id => sessionStorage.getItem(`securitylearning-demo-answers-v1:${id}`), attempt.attemptId), saved);
      assert.equal(await page.evaluate(() => localStorage.getItem("security-learning-state")), null);
      const notice = page.getByRole("region", { name: "저장된 시도 복구" });
      assert.deepEqual((await new AxeBuilder({ page }).include(".demo-recovery-notice").analyze()).violations, []);
      for (const width of [320, 375, 1440]) {
        await page.setViewportSize({ width, height: 900 });
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `recovery notice must fit ${width}px`);
      }
      await page.setViewportSize({ width: 375, height: 900 });
      await notice.evaluate(element => element.scrollIntoView({ block: "center", behavior: "instant" }));
      await notice.screenshot({ path: new URL("retry-lookup-375.png", screenshots).pathname });
      offline = false;
      const resumed = page.waitForResponse(response => response.url() === `${base}${api}/${attempt.attemptId}`);
      await retry.focus(); await page.keyboard.press("Enter"); assert.equal((await resumed).status(), 200);
      await page.getByText("문제 2 / 5", { exact: true }).waitFor(); await expect(page.getByRole("radio").nth(1)).toBeChecked();
      await expect(page.getByText("응답 2 / 5 · 미응답 3", { exact: true })).toBeVisible();
      const timer = (await page.locator(".timer").innerText()).match(/(\d+):(\d{2})/);
      const remaining = Number(timer[1]) * 60 + Number(timer[2]); assert.ok(remaining <= 481 && remaining > 450, "recovery continues the original practice deadline rather than granting ten more minutes");
      assert.equal(await page.evaluate(() => sessionStorage.getItem("securitylearning-demo-active-v1")), attempt.attemptId);
      assert.equal(requests.filter(request => request.method === "POST").length, 1, "only the original creation has posted");
      const submitted = page.waitForResponse(response => response.url().endsWith(`/${attempt.attemptId}/submit`));
      await page.clock.fastForward(481_000);
      const response = await submitted; assert.equal(response.status(), 200); const result = await response.json();
      await page.waitForURL(`**/exams/results/${attempt.attemptId}`); await page.getByRole("heading", { name: "연습을 마쳤어요" }).waitFor();
      assert.deepEqual(result.items.map(item => item.selectedChoice), [1, 1, null, null, null]); assert.equal(result.correct, 2);
      assert.equal(requests.filter(request => request.method === "GET").length, 3, "failed lookup, manual retry and result read");
      assert.equal(requests.filter(request => request.url.endsWith("/submit")).length, 1);
      assert.equal(await page.evaluate(() => JSON.parse(localStorage.getItem("security-learning-state")).demoHistory.length), 1);
      assert.deepEqual(errors, []);
      console.log("PASS a failed initial lookup retries the same owned attempt with preserved draft, keyboard/responsive/Axe recovery and the original timer deadline; automatic submission occurs once");
    } finally { await context.close(); }
  }
  if (selection === "all") {
    const owner = await browser.newContext({ locale: "ko-KR" }), stranger = await browser.newContext({ locale: "ko-KR", viewport: { width: 375, height: 900 } });
    try {
      const created = await owner.request.post(`${base}${api}`, { headers: { origin: base }, data: { assessmentId: "demo-foundations" } });
      assert.equal(created.status(), 201); const attempt = await created.json();
      const saved = JSON.stringify({ "item-1": 1 });
      await stranger.addInitScript(({ origin, id, draft }) => {
        if (location.origin === origin) { sessionStorage.setItem("securitylearning-demo-active-v1", id); sessionStorage.setItem(`securitylearning-demo-answers-v1:${id}`, draft); sessionStorage.setItem(`securitylearning-demo-position-v1:${id}`, "item-4"); }
      }, { origin: base, id: attempt.attemptId, draft: saved });
      const page = await stranger.newPage(), requests = [], errors = [];
      page.on("pageerror", error => errors.push(error.message));
      page.on("request", request => { if (request.url().includes(api)) requests.push(request.method()); });
      const first = page.waitForResponse(response => response.url() === `${base}${api}/${attempt.attemptId}`);
      await page.goto(`${base}/exams`); assert.equal((await first).status(), 404);
      await expect(page.getByRole("button", { name: "저장된 시도 다시 확인", exact: true })).toBeVisible();
      const second = page.waitForResponse(response => response.url() === `${base}${api}/${attempt.attemptId}`);
      await page.getByRole("button", { name: "저장된 시도 다시 확인", exact: true }).click(); assert.equal((await second).status(), 404);
      await expect(page.getByRole("region", { name: "저장된 시도 복구" }).getByRole("alert")).toContainText("찾을 수 없습니다");
      await expect(page.getByRole("radio")).toHaveCount(0); await expect(page.getByRole("button", { name: "시험 제출", exact: true })).toHaveCount(0);
      assert.deepEqual(requests, ["GET", "GET"]); assert.equal(await page.evaluate(() => localStorage.getItem("security-learning-state")), null);
      assert.equal(await page.evaluate(id => sessionStorage.getItem(`securitylearning-demo-answers-v1:${id}`), attempt.attemptId), saved);
      const intact = await owner.request.get(`${base}${api}/${attempt.attemptId}`); assert.equal(intact.status(), 200); assert.equal((await intact.json()).status, "in-progress");
      await page.screenshot({ path: new URL("unowned-retry-375.png", screenshots).pathname });
      assert.deepEqual(errors, []);
      console.log("PASS copied active ID/draft still receives 404 on repeated lookup, with no local reconstruction, grading, history write or effect on the owner's in-progress attempt");
    } finally { await owner.close(); await stranger.close(); }
  }
  {
    const context = await browser.newContext({ locale: "ko-KR", viewport: { width: 375, height: 900 } });
    try {
      const page = await context.newPage(), requests = [], errors = [];
      page.on("pageerror", error => errors.push(error.message));
      page.on("request", request => { if (request.url().includes(api)) requests.push({ method: request.method(), url: request.url() }); });
      await page.addInitScript(() => {
        const original = Storage.prototype.setItem;
        Storage.prototype.setItem = function (key, value) {
          if (window.denyPositionWrite && key.startsWith("securitylearning-demo-position-v1:")) throw new Error("denied position write");
          return original.call(this, key, value);
        };
      });
      await page.clock.install(); await page.goto(`${base}/exams`);
      await page.getByRole("button", { name: /접근 통제/ }).click();
      const created = page.waitForResponse(response => response.url() === `${base}${api}` && response.request().method() === "POST");
      await page.getByRole("button", { name: "데모 시작", exact: true }).click();
      const creation = await created; assert.equal(creation.status(), 201); const attempt = await creation.json();
      await page.getByText("문제 1 / 8", { exact: true }).waitFor(); await page.getByRole("radio").nth(1).check();
      const sixth = page.getByRole("button", { name: "6번 문제로 이동", exact: true });
      await sixth.focus(); await page.keyboard.press("Enter"); await page.getByRole("radio").nth(0).check();
      const key = `securitylearning-demo-position-v1:${attempt.attemptId}`;
      assert.equal(await page.evaluate(key => sessionStorage.getItem(key), key), "item-6");
      await page.clock.fastForward(120_000);
      await page.reload(); await page.getByText("문제 6 / 8", { exact: true }).waitFor();
      await expect(page.getByRole("radio").nth(0)).toBeChecked();
      await expect(page.getByRole("button", { name: "6번 문제로 이동", exact: true })).toHaveAttribute("aria-current", "step");
      const timer = (await page.locator(".timer").innerText()).match(/(\d+):(\d{2})/);
      const remaining = Number(timer[1]) * 60 + Number(timer[2]); assert.ok(remaining <= 781 && remaining > 750);
      assert.equal(requests.filter(request => request.method === "POST").length, 1);
      assert.equal(await page.evaluate(() => localStorage.getItem("security-learning-state")), null);
      assert.deepEqual((await new AxeBuilder({ page }).include(".quiz-panel").analyze()).violations, []);
      for (const width of [320, 375, 1440]) {
        await page.setViewportSize({ width, height: 900 });
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      }
      await page.setViewportSize({ width: 375, height: 900 });
      await page.locator(".quiz-panel").evaluate(element => element.scrollIntoView({ block: "center", behavior: "instant" }));
      await page.screenshot({ path: new URL("restored-position-375.png", screenshots).pathname });
      await page.getByRole("button", { name: "답안 점검", exact: true }).click();
      await page.getByRole("button", { name: "7번 문제 보기 · 미응답", exact: true }).click();
      await page.reload(); await page.getByText("문제 7 / 8", { exact: true }).waitFor();
      await expect(page.locator('input[type="radio"]:checked')).toHaveCount(0);
      await page.evaluate(key => sessionStorage.setItem(key, "https://attacker.example/item-6"), key);
      await page.reload(); await page.getByText("문제 1 / 8", { exact: true }).waitFor(); await expect(page.getByRole("radio").nth(1)).toBeChecked();
      await page.getByRole("button", { name: "6번 문제로 이동", exact: true }).click();
      await page.evaluate(() => { window.denyPositionWrite = true; });
      await page.getByRole("button", { name: "8번 문제로 이동", exact: true }).click(); await page.getByText("문제 8 / 8", { exact: true }).waitFor();
      assert.equal(await page.evaluate(key => sessionStorage.getItem(key), key), "item-6");
      await page.reload(); await page.getByText("문제 6 / 8", { exact: true }).waitFor(); await expect(page.getByRole("radio").nth(0)).toBeChecked();
      const submitted = page.waitForResponse(response => response.url().endsWith(`/${attempt.attemptId}/submit`));
      await page.getByRole("button", { name: "시험 제출", exact: true }).click();
      const response = await submitted; assert.equal(response.status(), 200); const result = await response.json();
      await page.waitForURL(`**/exams/results/${attempt.attemptId}`);
      assert.deepEqual(result.items.map(item => item.selectedChoice), [1, null, null, null, null, 0, null, null]);
      assert.equal(await page.evaluate(key => sessionStorage.getItem(key), key), null);
      assert.equal(requests.filter(request => request.method === "POST").length, 2, "one creation and one explicit submission");
      assert.deepEqual(errors, []);
      console.log("PASS owned reload restores distinct repeated item/zero choice and original deadline; check navigation persists, tampered positions fall back, denied writes keep navigation usable, and submission clears position without changing answers");
    } finally { await context.close(); }
  }
} finally { await browser.close(); }
