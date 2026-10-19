import assert from "node:assert/strict";
import { mkdir, writeFile } from "node:fs/promises";
import { chromium, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const base = process.env.BASE_URL ?? "http://localhost:3000";
const browser = await chromium.launch({ headless: true, args: ["--no-zygote", "--disable-gpu"], ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}) });
console.log(`BROWSER_VERSION ${browser.version()}`);
const output = new URL(`../test-results/learning-search-browser/${process.env.BROWSER_MODE ?? "production"}/`, import.meta.url);
await mkdir(output, { recursive: true });
try {
  const context = await browser.newContext({ locale: "ko-KR", viewport: { width: 375, height: 900 } });
  try {
    const page = await context.newPage(), errors = [], mutations = [];
    page.on("pageerror", error => errors.push(error.message));
    page.on("request", request => { if (request.method() !== "GET") mutations.push(request.url()); });
    await page.goto(base);
    await page.getByRole("link", { name: "과정·개념 검색", exact: true }).focus(); await page.keyboard.press("Enter");
    await expect(page.getByRole("heading", { name: "과정·개념 검색", exact: true })).toBeVisible();
    await expect(page.getByRole("status")).toHaveText("검색 결과 16개 · 과정 7개 · 개념 9개");
    await expect(page.getByLabel("과정", { exact: true }).getByRole("option")).toHaveCount(8);
    await page.getByRole("searchbox", { name: "검색어" }).fill("비밀번호");
    await page.getByLabel("과정", { exact: true }).selectOption("security-engineer");
    await page.getByRole("button", { name: "검색", exact: true }).focus(); await page.keyboard.press("Enter");
    await expect(page.getByRole("status")).toHaveText("검색 결과 1개 · 과정 0개 · 개념 1개");
    assert.equal(new URL(page.url()).searchParams.get("q"), "비밀번호");
    assert.equal(new URL(page.url()).searchParams.get("course"), "security-engineer");
    await page.reload();
    await expect(page.getByRole("searchbox", { name: "검색어" })).toHaveValue("비밀번호");
    await expect(page.getByLabel("과정", { exact: true })).toHaveValue("security-engineer");
    await page.getByRole("link", { name: "식별과 인증", exact: true }).click();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText("식별과 인증");
    await page.goBack();
    await expect(page.getByRole("searchbox", { name: "검색어" })).toHaveValue("비밀번호");
    await expect(page.getByLabel("과정", { exact: true })).toHaveValue("security-engineer");
    await page.getByRole("searchbox", { name: "검색어" }).fill("아직 제출하지 않은 변경");
    await page.getByRole("link", { name: "검색 초기화", exact: true }).click();
    await expect(page.getByRole("searchbox", { name: "검색어" })).toHaveValue("");
    await expect(page.getByLabel("과정", { exact: true })).toHaveValue("");
    await expect(page.getByRole("status")).toHaveText("검색 결과 16개 · 과정 7개 · 개념 9개");
    await page.goBack();
    await expect(page.getByRole("searchbox", { name: "검색어" })).toHaveValue("비밀번호");
    await expect(page.getByLabel("과정", { exact: true })).toHaveValue("security-engineer");
    await expect(page.getByRole("status")).toHaveText("검색 결과 1개 · 과정 0개 · 개념 1개");
    await page.goForward();
    await expect(page.getByRole("searchbox", { name: "검색어" })).toHaveValue("");
    await expect(page.getByRole("status")).toHaveText("검색 결과 16개 · 과정 7개 · 개념 9개");
    for (const width of [320, 375, 768, 1440]) {
      await page.setViewportSize({ width, height: 900 });
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `search must fit ${width}px`);
      assert.deepEqual((await new AxeBuilder({ page }).analyze()).violations, []);
      await page.mouse.move(width - 3, 3);
      if (width === 320 || width === 1440) await page.screenshot({ path: new URL(`catalogue-${width}.png`, output).pathname, fullPage: true });
    }
    assert.deepEqual(errors, []); assert.deepEqual(mutations, []);
    assert.equal(await page.evaluate(() => localStorage.getItem("security-learning-state")), null);
    console.log("PASS discoverable keyboard search, definition match, combined course scope, URL/reload/back/forward/reset, four widths and Axe without grading or local learning-state writes");

    await page.goto(`${base}/search?q=${encodeURIComponent('ｉｓｍｓ－ｐ')}`);
    await expect(page.getByRole("region", { name: "과정 검색 결과" }).getByRole("link", { name: "ISMS-P 인증심사원", exact: true })).toBeVisible();
    await page.goto(`${base}/search?q=unlikely-empty-search`);
    await expect(page.getByText("검색 결과가 없습니다", { exact: true })).toBeVisible();
    for (const query of ["q=x&q=y", "course=cppg&course=isms-p", "course=unknown", `q=${"a".repeat(101)}`]) {
      await page.goto(`${base}/search?${query}`);
      await expect(page.locator(".search-page").getByRole("alert")).toBeVisible();
      await expect(page.getByRole("region", { name: "개념 검색 결과" })).toHaveCount(0);
      await expect(page.getByRole("region", { name: "과정 검색 결과" })).toHaveCount(0);
    }
    const markup = '<img src=x onerror="window.searchInjected=1">';
    await page.goto(`${base}/search?q=${encodeURIComponent(markup)}`);
    await expect(page.getByRole("searchbox", { name: "검색어" })).toHaveValue(markup);
    assert.equal(await page.evaluate(() => Object.hasOwn(window, "searchInjected")), false);
    await expect(page.locator(".search-page img")).toHaveCount(0);
    await expect(page.getByText("검색 결과가 없습니다", { exact: true })).toBeVisible();
    assert.deepEqual(errors, []); assert.deepEqual(mutations, []);
    console.log("PASS width/case normalization, recoverable no-match/invalid/repeated/oversize filters and literal escaped markup without broadening results");
  } finally { await context.close(); }
  const native = await browser.newContext({ javaScriptEnabled: false, locale: "ko-KR", viewport: { width: 375, height: 900 } });
  try {
    const page = await native.newPage();
    await page.goto(`${base}/search`);
    await writeFile(new URL("native-search.html", output), await page.content());
    await expect(page.getByRole("searchbox", { name: "검색어" })).toBeVisible();
    await page.getByRole("searchbox", { name: "검색어" }).fill("입력값 검증");
    await page.getByLabel("과정", { exact: true }).selectOption("sw-weakness");
    await page.getByRole("button", { name: "검색", exact: true }).click();
    await expect(page.getByRole("link", { name: "입력값 검증", exact: true })).toBeVisible();
    await expect(page.getByLabel("과정", { exact: true })).toHaveValue("sw-weakness");
    await page.screenshot({ path: new URL("native-search-375.png", output).pathname, fullPage: true });
    await page.getByRole("link", { name: "입력값 검증", exact: true }).click();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText("입력값 검증");
    await page.locator(".breadcrumbs").getByRole("link", { name: "SW보안약점진단원", exact: true }).click();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText("SW보안약점진단원");
    console.log("PASS JavaScript-disabled native GET search, selected course and canonical concept/course navigation");
  } finally { await native.close(); }
  const recoveries = [];
  for (const [language, status] of [["*;q=0", 406], ["en-US;q=1,en;q=0", 400]]) {
    for (const choice of ["ko", "en"]) {
      const context = await browser.newContext({ javaScriptEnabled: false, extraHTTPHeaders: { "Accept-Language": language } });
      try {
        await context.route("**/*", route => new URL(route.request().url()).origin === base ? route.continue() : route.abort());
        const page = await context.newPage();
        const initial = await page.goto(`${base}/search?q=${encodeURIComponent("비밀번호")}&course=security-engineer`);
        assert.equal(initial.status(), status);
        assert.match(initial.headers()["cache-control"], /no-store/);
        assert.equal(initial.headers()["x-robots-tag"], "noindex, nofollow");
        await expect(page.getByRole("searchbox")).toHaveCount(0);
        const form = page.locator('form[method="POST"][action="/locale"]');
        await expect(form.locator('input[name="returnTo"]')).toHaveValue("/search");
        await form.locator(`input[name="locale"][value="${choice}"]`).check();
        const posting = page.waitForResponse(response => response.request().method() === "POST" && response.url() === `${base}/locale`);
        const navigation = page.waitForNavigation({ waitUntil: "load" });
        await form.getByRole("button", { name: "적용 · Apply" }).click();
        const posted = await posting; await navigation;
        assert.equal(posted.status(), 303);
        assert.equal(posted.headers().location, "/search");
        assert.equal(page.url(), `${base}/search`);
        await expect(page.locator('form[action="/locale"]')).toHaveCount(0);
        await expect(page.getByRole("searchbox", { name: "검색어" })).toHaveValue("");
        await expect(page.getByLabel("과정", { exact: true })).toHaveValue("");
        assert.equal((await page.reload()).status(), 200);
        await page.getByRole("searchbox", { name: "검색어" }).fill("비밀번호");
        await page.getByLabel("과정", { exact: true }).selectOption("security-engineer");
        await page.getByRole("button", { name: "검색", exact: true }).click();
        await expect(page.getByRole("status")).toHaveText("검색 결과 1개 · 과정 0개 · 개념 1개");
        recoveries.push({ initialStatus: status, locale: choice, postedStatus: posted.status(), recoveredStatus: 200, returnPath: "/search", queryPreserved: false, passed: true });
      } finally { await context.close(); }
    }
  }
  await writeFile(new URL("locale-recovery.json", output), JSON.stringify(recoveries, null, 2));
  console.log("PASS JavaScript-disabled search locale 400/406 recovery to ko/en uses 303 to the safe search path, drops query filters and permits a fresh native search without a loop");
} finally { await browser.close(); }
