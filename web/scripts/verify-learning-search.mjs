import assert from "node:assert/strict";
import { fileURLToPath } from "node:url";
import { mkdir, writeFile } from "node:fs/promises";
import { chromium, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const base = process.env.BASE_URL ?? "http://localhost:3000";
const isDevelopment = process.env.BROWSER_MODE === "development";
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
    await page.goto(base, { timeout: process.env.BROWSER_MODE === "development" ? 60_000 : 30_000 });
    await page.getByRole("link", { name: "과정·개념 검색", exact: true }).focus(); await page.keyboard.press("Enter");
    await expect(page.getByRole("heading", { name: "과정·개념 검색", exact: true })).toBeVisible({ timeout: process.env.BROWSER_MODE === "development" ? 15_000 : 5_000 });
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
    await expect(page.getByRole("heading", { level: 1 })).toHaveText("식별과 인증", { timeout: isDevelopment ? 45_000 : 5_000 });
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
      if (width === 320 || width === 1440) await page.screenshot({ path: fileURLToPath(new URL(`catalogue-${width}.png`, output)), fullPage: true });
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
  const practice = await browser.newContext({ locale: "ko-KR", viewport: { width: 375, height: 900 } });
  try {
    const page = await practice.newPage(), errors = [], posts = [];
    page.on("pageerror", error => errors.push(error.message));
    page.on("request", request => { if (request.method() === "POST" && new URL(request.url()).pathname.startsWith("/api/demo/")) posts.push({ path: new URL(request.url()).pathname, body: request.postDataJSON() }); });
    await page.goto(`${base}/search?q=${encodeURIComponent("비밀번호")}&course=security-engineer`);
    await page.getByRole("link", { name: "식별과 인증", exact: true }).click();
    const quiz = page.getByRole("region", { name: "이 개념 퀴즈", exact: true });
    const start = quiz.getByRole("link", { name: "합성 퀴즈 풀기", exact: true });
    const returnTo = `/search?${new URLSearchParams({ q: "비밀번호", course: "security-engineer" })}`;
    const quizHref = new URL(await start.getAttribute("href"), base);
    assert.equal(quizHref.pathname, "/quiz"); assert.equal(quizHref.searchParams.get("question"), "q-2");
    assert.equal(quizHref.searchParams.get("search"), returnTo);
    await expect(page.getByRole("link", { name: "검색 결과로 돌아가기", exact: true })).toHaveAttribute("href", returnTo);
    await expect(start).toHaveAttribute("data-canonical-question", "question:demo.q-2");
    for (const width of [320, 375, 1440]) {
      await page.setViewportSize({ width, height: 900 });
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      assert.deepEqual((await new AxeBuilder({ page }).analyze()).violations, []);
      if (width === 375) await page.screenshot({ path: fileURLToPath(new URL("concept-quiz-375.png", output)), fullPage: true });
    }
    assert.equal(await page.evaluate(() => localStorage.getItem("security-learning-state")), null);
    await start.focus(); await page.keyboard.press("Enter");
    await expect(page.locator(".quiz-panel")).toHaveAttribute("data-canonical-question", "question:demo.q-2");
    await expect(page.getByRole("heading", { name: "사용자 ID를 입력하는 단계에 해당하는 것은 무엇인가요?", exact: true })).toBeVisible();
    assert.equal(new URL(page.url()).searchParams.get("question"), "q-2");
    await page.reload();
    await expect(page.locator(".quiz-panel")).toHaveAttribute("data-canonical-question", "question:demo.q-2");
    assert.equal(await page.getByRole("radio").evaluateAll(inputs => inputs.every(input => !input.checked)), true);
    assert.deepEqual(posts, []);
    await page.getByRole("radio", { name: /식별/ }).check();
    await page.getByRole("button", { name: "답안 제출", exact: true }).click();
    await expect(page.locator(".quiz-panel").getByRole("status")).toContainText("정답이에요", { timeout: isDevelopment ? 15_000 : 5_000 });
    await expect(page.getByRole("link", { name: "검색 결과로 돌아가기", exact: true })).toHaveAttribute("href", returnTo);
    await page.setViewportSize({ width: 375, height: 900 });
    assert.deepEqual((await new AxeBuilder({ page }).analyze()).violations, []);
    await page.screenshot({ path: fileURLToPath(new URL("quiz-search-return-375.png", output)), fullPage: true });
    assert.equal(posts.length, 2); assert.equal(posts[0].body.assessmentId, "quiz-q-2");
    assert.ok(posts[1].path.endsWith("/submit"));
    await page.getByRole("link", { name: "관련 개념 보기", exact: true }).click();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText("식별과 인증");
    await page.reload();
    const backToSearch = page.getByRole("link", { name: "검색 결과로 돌아가기", exact: true });
    await expect(backToSearch).toHaveAttribute("href", returnTo);
    await backToSearch.focus(); await page.keyboard.press("Enter");
    await expect(page.getByRole("searchbox", { name: "검색어" })).toHaveValue("비밀번호");
    await expect(page.getByLabel("과정", { exact: true })).toHaveValue("security-engineer");
    await expect(page.getByRole("status")).toHaveText("검색 결과 1개 · 과정 0개 · 개념 1개");
    await page.getByRole("link", { name: "식별과 인증", exact: true }).click();
    await page.getByRole("link", { name: "합성 퀴즈 풀기", exact: true }).click();
    await expect(page.locator(".quiz-panel")).toHaveAttribute("data-canonical-question", "question:demo.q-2");
    await page.getByRole("link", { name: "검색 결과로 돌아가기", exact: true }).click();
    await expect(page.getByRole("searchbox", { name: "검색어" })).toHaveValue("비밀번호");
    await expect(page.getByLabel("과정", { exact: true })).toHaveValue("security-engineer");
    await page.goto(`${base}/search?q=${encodeURIComponent("역할 기반 접근 통제")}&course=security-engineer`);
    await page.getByRole("link", { name: "역할 기반 접근 통제", exact: true }).click();
    await expect(quiz.getByText("이 개념에 연결된 합성 퀴즈가 아직 없습니다.", { exact: true })).toBeVisible();
    await expect(quiz.getByRole("link")).toHaveCount(0);
    assert.equal(posts.length, 2); assert.deepEqual(errors, []);
    console.log("PASS searched concept opens only its validated quiz with keyboard/responsive/Axe support, no automatic attempt, stable selection on reload, real server grading, concept return and explicit search return with restored filters; absent questions have no fallback link");
  } finally { await practice.close(); }
  const isolated = await browser.newContext({ locale: "ko-KR" });
  try {
    const first = await isolated.newPage(), second = await isolated.newPage(), posts = [];
    isolated.on("request", request => { if (request.method() === "POST") posts.push(request.url()); });
    const one = `/search?${new URLSearchParams({ q: "비밀번호", course: "security-engineer" })}`;
    const two = `/search?${new URLSearchParams({ q: "입력값 검증", course: "sw-weakness" })}`;
    await first.goto(`${base}/concepts/identity-authentication?${new URLSearchParams({ search: one })}`);
    await second.goto(`${base}/concepts/input-validation?${new URLSearchParams({ search: two })}`);
    await expect(first.getByRole("link", { name: "검색 결과로 돌아가기", exact: true })).toHaveAttribute("href", one);
    await expect(second.getByRole("link", { name: "검색 결과로 돌아가기", exact: true })).toHaveAttribute("href", two);
    await first.getByRole("link", { name: "검색 결과로 돌아가기", exact: true }).click();
    await expect(first.getByRole("searchbox", { name: "검색어" })).toHaveValue("비밀번호");
    await first.getByRole("searchbox", { name: "검색어" }).fill("unsubmitted change");
    await first.getByRole("link", { name: "검색 초기화", exact: true }).click();
    await expect(first.getByRole("searchbox", { name: "검색어" })).toHaveValue("");
    await expect(first.getByLabel("과정", { exact: true })).toHaveValue("");
    await first.getByRole("link", { name: "식별과 인증", exact: true }).click();
    await expect(first.getByRole("link", { name: "검색 결과로 돌아가기", exact: true })).toHaveAttribute("href", "/search");
    await second.getByRole("link", { name: "합성 퀴즈 풀기", exact: true }).click();
    await expect(second.locator(".quiz-panel")).toHaveAttribute("data-canonical-question", "question:demo.q-3");
    assert.equal(new URL(second.url()).pathname, "/quiz");
    await second.reload();
    await expect(second.getByRole("link", { name: "검색 결과로 돌아가기", exact: true })).toHaveAttribute("href", two);
    await expect(second.locator(".quiz-panel")).toHaveAttribute("data-canonical-question", "question:demo.q-3");
    for (const [route, heading] of [
      [`/concepts/input-validation?${new URLSearchParams({ search: "https://attacker.invalid/search" })}`, "입력값 검증"],
      [`/quiz?question=q-3&${new URLSearchParams({ search: "/search?q=x&q=y" })}`, "쪽지시험"],
      [`/courses/sw-weakness?${new URLSearchParams({ search: "/search?course=unknown" })}`, "SW보안약점진단원"],
      ["/concepts/input-validation?search=%2Fsearch&search=%2Fsearch", "입력값 검증"],
      ["/concepts/input-validation", "입력값 검증"],
      ["/quiz?question=q-3", "쪽지시험"],
    ]) {
      assert.equal((await first.goto(base + route)).status(), 200);
      assert.equal(new URL(first.url()).origin, base);
      await expect(first.getByRole("heading", { level: 1 })).toHaveText(heading);
      await expect(first.getByRole("link", { name: "검색 결과로 돌아가기", exact: true })).toHaveCount(0);
    }
    await expect(first.getByRole("link", { name: "관련 개념 보기", exact: true })).toHaveAttribute("href", "/concepts/input-validation");
    assert.deepEqual(posts, []);
    assert.equal(await first.evaluate(() => localStorage.getItem("security-learning-state")), null);
    console.log("PASS URL search contexts stay isolated across tabs and reset, survive quiz reload, reject forged/repeated filters and leave direct entries without a claimed search origin or mutation");
  } finally { await isolated.close(); }
  const combined = await browser.newContext({ locale: "ko-KR", viewport: { width: 375, height: 900 } });
  try {
    const page = await combined.newPage(), posts = [], errors = [];
    const api = "/api/demo/assessments/attempts";
    page.on("pageerror", error => errors.push(error.message));
    page.on("request", request => {
      if (request.method() === "POST" && request.url().includes(api)) posts.push({ path: new URL(request.url()).pathname, body: request.postDataJSON() });
    });
    const returnTo = `/search?${new URLSearchParams({ q: "비밀번호", course: "security-engineer" })}`;
    await page.goto(base + returnTo);
    await page.getByRole("link", { name: "식별과 인증", exact: true }).click();
    await page.getByRole("link", { name: "합성 퀴즈 풀기", exact: true }).click();
    await expect(page.locator(".quiz-panel")).toHaveAttribute("data-canonical-question", "question:demo.q-2");
    await page.getByRole("navigation", { name: "모바일 주요 메뉴" }).getByRole("link", { name: "모의고사", exact: true }).click();
    await page.getByRole("button", { name: /보안 기초 점검/ }).click();
    const creating = page.waitForResponse(response => response.url() === base + api && response.request().method() === "POST");
    await page.getByRole("button", { name: "데모 시작", exact: true }).click();
    const creation = await creating; assert.equal(creation.status(), 201); const attempt = await creation.json();
    await page.getByRole("radio").nth(0).check();
    await page.getByRole("button", { name: "나중에 검토", exact: true }).click();
    await page.getByRole("button", { name: "3번 문제로 이동", exact: true }).click();
    const saved = await page.evaluate(id => ({ draft: sessionStorage.getItem(`securitylearning-demo-answers-v1:${id}`), marks: sessionStorage.getItem(`securitylearning-demo-marks-v1:${id}`), position: sessionStorage.getItem(`securitylearning-demo-position-v1:${id}`) }), attempt.attemptId);
    const trigger = page.getByRole("button", { name: "시험 제출", exact: true });
    await trigger.click();
    const notice = page.getByRole("region", { name: "현재 답안을 제출할까요?" });
    await expect(notice.getByText("응답 1개 · 미응답 4개 · 검토 표시 1개", { exact: true })).toBeVisible();
    await notice.getByRole("button", { name: "답안 다시 확인", exact: true }).click();
    await expect(trigger).toBeFocused(); assert.equal(posts.length, 1);
    await page.goBack();
    await expect(page.locator(".quiz-panel")).toHaveAttribute("data-canonical-question", "question:demo.q-2");
    await expect(page.getByRole("link", { name: "검색 결과로 돌아가기", exact: true })).toHaveAttribute("href", returnTo);
    await page.getByRole("radio").nth(1).check();
    await page.getByRole("button", { name: "답안 제출", exact: true }).click();
    await expect(page.locator(".feedback")).toBeVisible();
    assert.equal(posts.length, 3, "exam creation plus quiz creation/submission; cancelling exam did not submit");
    await page.getByRole("link", { name: "검색 결과로 돌아가기", exact: true }).click();
    await expect(page.getByRole("searchbox", { name: "검색어" })).toHaveValue("비밀번호");
    await expect(page.getByLabel("과정", { exact: true })).toHaveValue("security-engineer");
    await page.getByRole("navigation", { name: "모바일 주요 메뉴" }).getByRole("link", { name: "모의고사", exact: true }).click();
    await page.getByText("문제 3 / 5", { exact: true }).waitFor();
    assert.deepEqual(await page.evaluate(id => ({ draft: sessionStorage.getItem(`securitylearning-demo-answers-v1:${id}`), marks: sessionStorage.getItem(`securitylearning-demo-marks-v1:${id}`), position: sessionStorage.getItem(`securitylearning-demo-position-v1:${id}`) }), attempt.attemptId), saved);
    await trigger.click();
    const submitting = page.waitForResponse(response => response.url().endsWith(`/${attempt.attemptId}/submit`));
    await notice.getByRole("button", { name: "제출하고 결과 보기", exact: true }).click();
    const submitted = await submitting; assert.equal(submitted.status(), 200);
    assert.deepEqual((await submitted.json()).items.map(item => item.selectedChoice), [0, null, null, null, null]);
    await page.waitForURL(`**/exams/results/${attempt.attemptId}`);
    await page.getByRole("heading", { name: "연습을 마쳤어요" }).waitFor();
    assert.equal(posts.filter(post => post.path === `${api}/${attempt.attemptId}/submit`).length, 1);
    assert.equal(await page.evaluate(() => JSON.parse(localStorage.getItem("security-learning-state")).demoHistory.length), 2);
    assert.deepEqual(errors, []);
    console.log("PASS same-tab search to quiz to exam confirmation cancellation preserves search return, draft/marks/position and focus; quiz grading leaves the owned exam intact and explicit exam confirmation submits once");
  } finally { await combined.close(); }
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
    await page.screenshot({ path: fileURLToPath(new URL("native-search-375.png", output)), fullPage: true });
    await page.getByRole("link", { name: "입력값 검증", exact: true }).click();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText("입력값 검증");
    const returnTo = `/search?${new URLSearchParams({ q: "입력값 검증", course: "sw-weakness" })}`;
    const nativeQuiz = new URL(await page.getByRole("region", { name: "이 개념 퀴즈", exact: true }).getByRole("link", { name: "합성 퀴즈 풀기", exact: true }).getAttribute("href"), base);
    assert.equal(nativeQuiz.searchParams.get("question"), "q-3");
    assert.equal(nativeQuiz.searchParams.get("search"), returnTo);
    await expect(page.getByRole("link", { name: "검색 결과로 돌아가기", exact: true })).toHaveAttribute("href", returnTo);
    await page.locator(".breadcrumbs").getByRole("link", { name: "SW보안약점진단원", exact: true }).click();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText("SW보안약점진단원");
    await expect(page.getByRole("link", { name: "검색 결과로 돌아가기", exact: true })).toHaveAttribute("href", returnTo);
    await page.getByRole("link", { name: /^Open concept/ }).click();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText("입력값 검증");
    await page.getByRole("link", { name: "검색 결과로 돌아가기", exact: true }).click();
    await expect(page.getByRole("searchbox", { name: "검색어" })).toHaveValue("입력값 검증");
    await expect(page.getByLabel("과정", { exact: true })).toHaveValue("sw-weakness");
    console.log("PASS JavaScript-disabled native GET search and concept/course navigation retain the exact search filters on explicit return");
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
