import assert from "node:assert/strict";
import { createServer } from "node:http";
import { readFile, mkdir, writeFile } from "node:fs/promises";
import { resolve, extname, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { chromium, expect } from "@playwright/test";

const root = resolve(fileURLToPath(new URL("../mobile/dist/", import.meta.url)));
const output = new URL("../mobile/test-results/browser.json", import.meta.url);
const server = createServer(async (req, res) => {
  try {
    const path = decodeURIComponent(new URL(req.url, "http://localhost").pathname);
    let file = resolve(root, "." + path);
    if (file !== root && !file.startsWith(root + sep)) { res.writeHead(400).end(); return; }
    if (path === "/" || !extname(path)) file = resolve(root, "index.html");
    const bytes = await readFile(file);
    const type = { ".html": "text/html", ".js": "application/javascript", ".json": "application/json",
      ".png": "image/png", ".svg": "image/svg+xml", ".ttf": "font/ttf", ".css": "text/css" }[extname(file)] ?? "application/octet-stream";
    res.writeHead(200, { "Content-Type": type, "Cache-Control": "no-store" }); res.end(bytes);
  } catch { res.writeHead(404).end(); }
});
await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
const base = "http://127.0.0.1:" + server.address().port;
const report = { passed: false, browser: null, checks: [], pageErrors: [], externalRequests: [], apiRequests: [] };
let browser;
let activePage;
try {
  browser = await chromium.launch({
    executablePath: process.env.MOBILE_BROWSER_EXECUTABLE || undefined,
    args: ["--no-sandbox", "--disable-dev-shm-usage"],
  });
  report.browser = browser.version();
  async function context(init) {
    const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
    if (init) await ctx.addInitScript(init);
    await ctx.route("**/*", route => {
      const url = route.request().url();
      if (url.startsWith("http") && !url.startsWith(base + "/")) {
        report.externalRequests.push(url); return route.abort();
      }
      if (url.includes("/api/")) report.apiRequests.push(url);
      return route.continue();
    });
    const page = await ctx.newPage();
    activePage = page;
    page.on("pageerror", e => report.pageErrors.push(e.message));
    return { ctx, page };
  }
  const { ctx, page } = await context();
  assert.equal((await page.goto(base)).status(), 200, "owned static export server must serve the entry page");
  await expect(page.getByRole("heading", { name: "7개 학습 과정" })).toBeVisible();
  await expect(page.getByRole("button", { name: /살펴보기$/ })).toHaveCount(7);
  await expect(page.getByText("교육 프로그램", { exact: true })).toHaveCount(1);
  report.checks.push("7 programmes preserve credential/program distinction");
  await page.getByRole("button", { name: "과정·개념 검색", exact: true }).click();
  await page.getByRole("textbox", { name: "과정과 개념 검색어" }).fill("최소 권한");
  await page.getByRole("button", { name: "최소 권한 원칙 상세 보기", exact: true }).click();
  await expect(page.getByRole("heading", { name: "개념 이해" })).toBeVisible();
  await page.getByRole("button", { name: "검색 조건을 유지하고 돌아가기" }).click();
  await expect(page.getByRole("textbox", { name: "과정과 개념 검색어" })).toHaveValue("최소 권한");
  await page.reload();
  await expect(page.getByRole("textbox", { name: "과정과 개념 검색어" })).toHaveValue("최소 권한");
  report.checks.push("search → concept → search preserves query across reload");
  await page.goto(base + "/courses/sw-weakness");
  await expect(page.getByRole("heading", { name: "SW보안약점진단원", exact: true })).toBeVisible();
  await page.getByRole("button", { name: "이 과정의 카드 보기" }).click();
  await expect(page.getByRole("heading", { name: "입력값 검증에서 확인할 요소를 두 가지 말해보세요." })).toBeVisible();
  await page.getByRole("button", { name: "해설 확인", exact: true }).click();
  await expect(page.getByText("입력 형식과 허용 범위입니다. 상황에 따라 길이, 문맥, 인코딩도 확인합니다.", { exact: true })).toBeVisible();
  report.checks.push("programme → flashcard → explanation");
  await page.getByRole("button", { name: "카드 필터 초기화" }).click();
  await page.getByRole("button", { name: "다음 카드", exact: true }).click();
  await expect(page.getByRole("heading", { name: "식별과 인증의 차이는 무엇인가요?" })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: "식별과 인증의 차이는 무엇인가요?" })).toBeVisible();
  await expect(page.getByRole("button", { name: "해설 확인", exact: true })).toBeVisible();
  report.checks.push("card position restores; explanation starts hidden");
  if (process.env.MOBILE_QA_SCREENSHOT) await page.screenshot({ path: process.env.MOBILE_QA_SCREENSHOT, fullPage: true });
  await page.goto(base + "/search?q=a&q=b");
  await expect(page.getByRole("alert")).toContainText("각각 하나만");
  await expect(page.getByRole("button", { name: /상세 보기$/ })).toHaveCount(0);
  await page.goto(base + "/flashcards?course=cppg&card=fc-1");
  await expect(page.getByRole("alert")).toContainText("올바르지 않습니다");
  await expect(page.getByRole("button", { name: "해설 확인", exact: true })).toHaveCount(0);
  report.checks.push("duplicate search and outside-filter card IDs fail closed");
  for (const path of ["/courses/unknown", "/concepts/unknown"]) {
    await page.goto(base + path);
    await expect(page.getByRole("heading", { name: /찾을 수 없습니다/ })).toBeVisible();
  }
  report.checks.push("unknown course/concept show unavailable screen");
  await ctx.close();
  const failed = await context(() => { Storage.prototype.setItem = () => { throw new Error("Storage unavailable"); }; });
  await failed.page.goto(base + "/search");
  await failed.page.getByRole("textbox", { name: "과정과 개념 검색어" }).fill("최소 권한");
  await expect(failed.page.getByRole("alert")).toContainText("이번 실행");
  await expect(failed.page.getByRole("button", { name: "최소 권한 원칙 상세 보기", exact: true })).toBeVisible();
  report.checks.push("storage failure retains usable in-memory search");
  await failed.ctx.close();
  const corrupt = await context(() => localStorage.setItem("securitylearning-mobile-preferences-v1", "{broken"));
  await corrupt.page.goto(base);
  await expect(corrupt.page.getByRole("alert")).toContainText("기본값");
  await expect(corrupt.page.getByRole("heading", { name: "7개 학습 과정" })).toBeVisible();
  report.checks.push("corrupted saved preferences reset without blocking learning");
  await corrupt.ctx.close();
  assert.deepEqual(report.pageErrors, []);
  assert.deepEqual(report.externalRequests, []);
  assert.deepEqual(report.apiRequests, []);
  report.checks.push("no page errors, external fetches, or assessment API requests");
  report.passed = true;
} catch (error) {
  report.error = String(error?.stack ?? error);
  report.lastPage = await activePage?.locator("body").innerText().catch(() => null);
  if (process.env.MOBILE_QA_SCREENSHOT) await activePage?.screenshot({ path: process.env.MOBILE_QA_SCREENSHOT, fullPage: true }).catch(() => {});
  throw error;
} finally {
  await browser?.close();
  await new Promise(resolve => server.close(resolve));
  await mkdir(new URL("../mobile/test-results/", import.meta.url), { recursive: true });
  await writeFile(output, JSON.stringify(report, null, 2) + "\n");
  console.log(JSON.stringify(report));
}
