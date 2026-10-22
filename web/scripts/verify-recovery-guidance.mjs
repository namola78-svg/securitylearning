import assert from "node:assert/strict";
import { mkdir, writeFile } from "node:fs/promises";
import AxeBuilder from "@axe-core/playwright";
import { chromium, expect } from "@playwright/test";

const base = new URL(process.env.BASE_URL ?? "http://localhost:3000");
assert.equal(base.protocol, "http:");assert.ok(["localhost", "127.0.0.1"].includes(base.hostname));
const root = "/api/demo/assessments/attempts";
const search = `/search?${new URLSearchParams({ q: "비밀번호", course: "security-engineer" })}`;
const query = `search=${encodeURIComponent(search)}`;
const output = new URL(`../test-results/recovery-guidance-browser/${process.env.BROWSER_MODE ?? "production"}/`, import.meta.url);
const browser = await chromium.launch({ headless: true, args: ["--no-zygote", "--disable-gpu"], ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}) });
console.log(`BROWSER_VERSION ${browser.version()}`);
const report = { passed: false, browserVersion: browser.version(), checks: [], pageErrors: [] };
async function returnToSearch(page) {
  await page.getByRole("link", { name: "검색 결과로 돌아가기", exact: true }).click();
  await expect(page.getByRole("searchbox", { name: "검색어" })).toHaveValue("비밀번호");
  await expect(page.getByLabel("과정", { exact: true })).toHaveValue("security-engineer");
}
async function accessible(page, selector) {
  const result = await new AxeBuilder({ page }).include(selector).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
  assert.deepEqual(result.violations, [], "recovery guidance must retain WCAG 2.1 AA accessibility");
}
try {
  for (const scenario of ["result", "exam"]) {
    const context = await browser.newContext({ locale: "ko-KR", viewport: { width: 375, height: 900 } });
    try {
      const page = await context.newPage(), creates = [], submits = [];
      page.on("pageerror", error => report.pageErrors.push(error.message));
      page.on("request", request => {
        if (request.method() !== "POST") return;
        const path = new URL(request.url()).pathname;
        if (path === root) creates.push(request.postDataJSON());
        if (path.endsWith("/submit")) submits.push(request.postDataJSON());
      });
      if (scenario === "result") {
        await page.goto(`${base.origin}/quiz?question=q-2&${query}`);
        await page.getByRole("radio").first().check();await page.getByRole("button", { name: "답안 제출", exact: true }).click();
        await page.getByRole("link", { name: "제출 결과 보기", exact: true }).click();
        await expect(page.getByRole("heading", { name: "연습을 마쳤어요", exact: true })).toBeVisible();
        const id = new URL(page.url()).pathname.split("/").at(-1);
        assert.equal(creates.length, 1);assert.equal(submits.length, 1);
        const history = await page.evaluate(() => localStorage.getItem("security-learning-state"));
        await context.clearCookies();await page.reload();
        const panel = page.locator(".result-panel");
        await expect(panel.getByRole("alert")).toContainText("접근 정보");
        await expect(panel.getByText(/조회해도 유효시간은 늘어나지 않습니다/)).toBeVisible();
        const next = panel.getByRole("link", { name: "새 데모 선택", exact: true });
        const nextUrl = new URL(await next.getAttribute("href"), base.origin);assert.equal(nextUrl.pathname, "/exams");assert.equal(nextUrl.searchParams.get("search"), search);
        const recentUrl = new URL(await panel.getByRole("link", { name: "최근 제출 기록 보기", exact: true }).getAttribute("href"), base.origin);
        assert.equal(recentUrl.searchParams.get("search"), search);assert.equal(recentUrl.hash, "#demo-history-title");
        const retry = page.waitForResponse(r => new URL(r.url()).pathname === `${root}/${id}` && r.request().method() === "GET");
        await panel.getByRole("button", { name: "다시 조회", exact: true }).click();assert.equal((await retry).status(), 404);
        await expect(panel.getByRole("alert")).toBeVisible();
        assert.equal(creates.length, 1);assert.equal(submits.length, 1);
        assert.equal(await page.evaluate(() => localStorage.getItem("security-learning-state")), history);
        await accessible(page, ".result-panel");
        await next.click();await expect(page.getByRole("heading", { name: "연습 유형을 선택하세요", exact: true })).toBeVisible();
        assert.equal(new URL(page.url()).searchParams.get("search"), search);
        assert.equal(creates.length, 1);assert.equal(submits.length, 1);await returnToSearch(page);
        report.checks.push({ scenario, passed: true, createPosts: 1, submitPosts: 1, actualMissingCookieRead: 404, unchangedHistory: true, searchPreserved: true });
        console.log("PASS real result capability loss shows bounded guidance, retries only a read, preserves history/search and passes mobile Axe");
      } else {
        await page.goto(`${base.origin}/exams?${query}`);
        await page.getByRole("button", { name: /보안 기초 점검/ }).click();await page.getByRole("button", { name: "데모 시작", exact: true }).click();
        await expect(page.getByText("문제 1 / 5", { exact: true })).toBeVisible();await page.getByRole("radio").first().check();
        const oldId = await page.evaluate(() => sessionStorage.getItem("securitylearning-demo-active-v1"));
        const draftKey = `securitylearning-demo-answers-v1:${oldId}`;
        const draft = await page.evaluate(key => sessionStorage.getItem(key), draftKey);assert.ok(draft);
        await context.clearCookies();await page.reload();
        const notice = page.getByRole("region", { name: "저장된 시도 복구", exact: true });
        await expect(notice.getByRole("alert")).toContainText("접근 정보");
        assert.equal(await notice.getByRole("link", { name: "최근 제출 기록 보기", exact: true }).getAttribute("href"), "#demo-history-title");
        const retry = page.waitForResponse(r => new URL(r.url()).pathname === `${root}/${oldId}` && r.request().method() === "GET");
        await notice.getByRole("button", { name: "저장된 시도 다시 확인", exact: true }).click();assert.equal((await retry).status(), 404);
        await expect(notice.getByRole("alert")).toBeVisible();assert.equal(creates.length, 1);assert.equal(submits.length, 0);
        assert.equal(await page.evaluate(key => sessionStorage.getItem(key), draftKey), draft);
        await accessible(page, ".exam-picker");
        await page.getByRole("button", { name: /보안 기초 점검/ }).click();await page.getByRole("button", { name: "데모 시작", exact: true }).click();
        await expect(page.getByText("문제 1 / 5", { exact: true })).toBeVisible();
        const newId = await page.evaluate(() => sessionStorage.getItem("securitylearning-demo-active-v1"));assert.notEqual(newId, oldId);
        assert.equal(await page.evaluate(key => sessionStorage.getItem(key), draftKey), null);
        assert.equal(await page.getByRole("radio").evaluateAll(inputs => inputs.every(input => !input.checked)), true);
        await page.getByRole("button", { name: "시험 제출", exact: true }).click();await page.getByRole("button", { name: "제출하고 결과 보기", exact: true }).click();
        await expect(page.getByRole("heading", { name: "연습을 마쳤어요", exact: true })).toBeVisible();
        assert.equal(new URL(page.url()).pathname, `/exams/results/${newId}`);assert.equal(creates.length, 2);assert.equal(submits.length, 1);
        assert.deepEqual(submits[0].answers.map(answer => answer.choice), [null, null, null, null, null]);
        await returnToSearch(page);
        report.checks.push({ scenario, passed: true, createPosts: 2, submitPosts: 1, actualMissingCookieRead: 404, priorDraftKeptUntilExplicitStart: true, newDraftBlank: true, searchPreserved: true });
        console.log("PASS real exam capability loss retains its draft through read-only retry until explicit new creation, submits blank new answers once, preserves search and passes mobile Axe");
      }
    } finally { await context.close(); }
  }
  assert.deepEqual(report.pageErrors, []);report.passed = true;
} finally {
  await browser.close();await mkdir(output, { recursive: true });await writeFile(new URL("recovery-guidance.json", output), JSON.stringify(report, null, 2));
}
