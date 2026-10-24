import assert from "node:assert/strict";
import { fileURLToPath } from "node:url";
import { existsSync } from "node:fs";
import { mkdir, writeFile } from "node:fs/promises";
import { chromium, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const executablePath = process.env.CHROME_PATH ?? [
  "C:/Program Files/Google/Chrome/Application/chrome.exe",
  "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
].find(existsSync);
const browser = await chromium.launch({ headless: true, args: ["--no-zygote", "--disable-gpu"], ...(executablePath ? { executablePath } : {}) });
console.log(`BROWSER_VERSION ${browser.version()}`);
// The existing UI assertions use Korean labels and localized 404 copy.
const context = await browser.newContext({ locale: "ko-KR" });
const page = await context.newPage();
const base = process.env.BASE_URL ?? "http://127.0.0.1:3000";
const courseRoutes = ["isms-p", "cppg", "security-engineer", "security-industrial", "sw-weakness", "information-engineer", "information-industrial"].map((id) => `/courses/${id}`);
const conceptRoutes = ["least-privilege", "role-access", "access-review", "separation-duties", "identity-authentication", "input-validation", "control-purpose", "secure-design", "relational-data-model"].map((id) => `/concepts/${id}`);
const routes = ["/", ...courseRoutes, ...conceptRoutes, "/flashcards", "/quiz", "/exams", "/review", "/wrong-answers", "/ontology"];

// WCAG relative luminance of browser-computed opaque sRGB colors.
function rgb(color) {
  assert.match(color, /^rgba?\(/, `unsupported computed color: ${color}`);
  const channels = color.match(/[\d.]+/g).map(Number);
  assert.ok(channels.length === 3 || (channels.length === 4 && channels[3] === 1), "contrast check requires opaque colors");
  return channels.slice(0, 3).map(value => value / 255);
}
function luminance(channels) {
  const linear = channels.map(value => value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4);
  return linear[0] * 0.2126 + linear[1] * 0.7152 + linear[2] * 0.0722;
}
function contrast(foreground, background) {
  const a = luminance(foreground), b = luminance(background);
  return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
}

try {
  const output = new URL(`../test-results/ui-browser/${process.env.BROWSER_MODE ?? "production"}/`, import.meta.url);
  await mkdir(output, { recursive: true });
  const heroChecks = [];
  for (const width of [320, 375, 768, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    assert.equal((await page.goto(`${base}/`)).status(), 200);
    const colors = await page.evaluate(() => {
      const card = document.querySelector(".hero-card");
      return {
        background: getComputedStyle(card).backgroundColor,
        gradient: getComputedStyle(card, "::after").backgroundImage,
        text: [".hero-copy>p", ".hero-actions>span"].map(selector => {
          const element = document.querySelector(selector);
          return { selector, color: getComputedStyle(element).color, fontSize: getComputedStyle(element).fontSize };
        }),
      };
    });
    const background = rgb(colors.background);
    const whiteStops = [...colors.gradient.matchAll(/rgba\(255,\s*255,\s*255,\s*([\d.]+)\)/g)].map(match => Number(match[1]));
    assert.ok(whiteStops.length && whiteStops.every(alpha => alpha >= 0 && alpha <= 1), "expected a bounded white hero-gradient overlay");
    const overlayAlpha = Math.max(0, ...whiteStops);
    const tinted = background.map(channel => channel + (1 - channel) * overlayAlpha);
    for (const text of colors.text) {
      heroChecks.push({ width, ...text, background: colors.background, gradient: colors.gradient, overlayAlpha,
        solidRatio: contrast(rgb(text.color), background), gradientEndpointRatio: contrast(rgb(text.color), tinted) });
    }
    if (width === 320 || width === 1440) await page.locator(".hero-card").screenshot({ path: fileURLToPath(new URL(`hero-${width}.png`, output)) });
  }
  await writeFile(new URL("hero-contrast.json", output), JSON.stringify({ threshold: 4.5, scope: "computed opaque text against declared hero surface and white-gradient endpoint; decorative illustration assessed visually", checks: heroChecks }, null, 2));
  for (const check of heroChecks) assert.ok(Math.min(check.solidRatio, check.gradientEndpointRatio) >= 4.5,
    `${check.selector} contrast at ${check.width}px is ${check.solidRatio.toFixed(3)}:1 (gradient endpoint ${check.gradientEndpointRatio.toFixed(3)}:1), below 4.5:1`);
  console.log("PASS hero description and duration contrast at 320/375/768/1440px");

  for (const viewport of [{ width: 320, height: 760 }, { width: 375, height: 812 }, { width: 1440, height: 1000 }]) {
    await page.setViewportSize(viewport);
    for (const route of routes) {
      const response = await page.goto(`${base}${route}`);
      assert.equal(response?.status(), 200, `${route} should load at ${viewport.width}px`);
      const dimensions = await page.evaluate(() => ({ viewport: window.innerWidth, document: document.documentElement.scrollWidth }));
      assert.ok(dimensions.document <= dimensions.viewport, `${route} overflows at ${viewport.width}px: ${JSON.stringify(dimensions)}`);
    }
    console.log(`PASS responsive route sweep ${viewport.width}px`);
  }

  for (const width of [768, 928, 1024]) {
    await page.setViewportSize({ width, height: 900 });
    const response = await page.goto(`${base}/ontology`);
    assert.equal(response?.status(), 200, `ontology should load at ${width}px`);
    const dimensions = await page.evaluate(() => ({ viewport: window.innerWidth, document: document.documentElement.scrollWidth }));
    assert.ok(dimensions.document <= dimensions.viewport, `ontology overflows at ${width}px: ${JSON.stringify(dimensions)}`);
    console.log(`PASS ontology responsive ${width}px`);
  }

  await page.setViewportSize({ width: 928, height: 900 });
  await page.goto(`${base}/ontology`);
  const relatedNode = page.locator(".graph-node-related").first();
  await relatedNode.focus();
  const selectedConceptId = await relatedNode.getAttribute("data-concept-id");
  await page.keyboard.press("Enter");
  assert.equal(await page.locator(".graph-node-center").getAttribute("data-concept-id"), selectedConceptId, "Enter should select the focused graph node");
  const graphTitle = await page.locator(".graph-heading h2").innerText();
  assert.equal(await page.locator(".selected-concept-title").innerText(), graphTitle, "graph and detail panel should show the same selected concept");
  const conceptLink = page.locator('.ontology-detail a[href^="/concepts/"]').first();
  const conceptHref = await conceptLink.getAttribute("href");
  assert.ok(conceptHref);
  await conceptLink.click();
  await page.waitForURL(`**${conceptHref}`);
  await expect(page.locator("h1").first(), "detail route should preserve the selected concept").toHaveText(graphTitle);
  console.log("PASS ontology Enter selection, title synchronization, and detail navigation");

  await page.goto(`${base}/ontology`);
  const relationAudit = await page.locator(".relation-edge").evaluateAll((edges) => edges.map((edge) => {
    const line = edge.querySelector("line");
    return {
      direction: edge.getAttribute("data-direction"),
      subject: edge.getAttribute("data-subject-id"),
      object: edge.getAttribute("data-object-id"),
      x1: Number(line?.getAttribute("x1")),
      x2: Number(line?.getAttribute("x2")),
      arrow: line?.getAttribute("marker-end"),
      label: edge.querySelector("text")?.textContent?.trim(),
    };
  }));
  assert.ok(relationAudit.length > 0, "ontology should render synthetic relation hints");
  for (const edge of relationAudit) {
    assert.ok(edge.subject && edge.object && edge.arrow && edge.label, "each relation should expose endpoints, arrow, and label");
    if (edge.direction === "OUTGOING") assert.equal(edge.x1, 400, "outgoing line should start at the selected subject");
    else assert.equal(edge.x2, 400, "incoming line should end at the selected object");
  }
  console.log(`PASS ontology relation arrows, direction, and labels (${relationAudit.length} edges)`);

  await page.setViewportSize({ width: 320, height: 760 });
  await page.goto(`${base}/`);
  assert.equal(await page.getByRole("navigation", { name: "모바일 주요 메뉴" }).getByRole("link").count(), 7, "mobile navigation should expose all seven destinations");
  await page.getByRole("link", { name: "지식지도" }).scrollIntoViewIfNeeded();
  console.log("PASS mobile navigation reaches all seven destinations");

  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.goto(`${base}/`);
  await page.keyboard.press("Tab");
  const firstFocus = await page.evaluate(() => ({ text: document.activeElement?.textContent?.trim(), href: document.activeElement?.getAttribute("href") }));
  assert.equal(firstFocus.href, "#main-content", "first keyboard stop should be skip navigation");
  await page.keyboard.press("Enter");
  assert.equal(await page.evaluate(() => document.activeElement?.id), "main-content", "skip link should focus the main landmark");
  console.log("PASS keyboard skip navigation");

  await page.goto(`${base}/exams`);
  await page.getByRole("button", { name: /보안 기초 점검/ }).click();
  await page.getByRole("button", { name: "데모 시작" }).click();
  await page.getByText("문제 1 / 5").waitFor();
  assert.equal(await page.getByText("문제 1 / 5").count(), 1, "selected exam should open with the chosen question count");
  await page.getByRole("button", { name: "2번 문제로 이동" }).click();
  assert.equal(await page.getByText("문제 2 / 5").count(), 1, "question navigation should change the active question");
  await page.goto(`${base}/exams`);
  await page.getByRole("button", { name: "이 시도 나가기" }).click();
  await page.getByRole("button", { name: "답안 지우고 나가기", exact: true }).click();
  await page.getByRole("button", { name: /접근 통제 미니 모의고사/ }).click();
  await page.getByRole("button", { name: "데모 시작" }).click();
  await page.getByText("문제 1 / 8").waitFor();
  assert.equal(await page.getByText("문제 1 / 8").count(), 1, "the second exam choice should use its own question count");
  console.log("PASS exam choice and question navigation");

  await page.goto(`${base}/quiz`);
  await page.getByLabel(/모든 사용자에게 동일한 관리자 권한/).check();
  await page.getByRole("button", { name: "답안 제출" }).click();
  assert.match(await page.getByRole("status").innerText(), /다시 살펴볼까요/);
  const savedWrong = await page.evaluate(() => JSON.parse(localStorage.getItem("security-learning-state") ?? "{}").wrong ?? []);
  assert.ok(savedWrong.includes("least-privilege"), "the wrong quiz concept should be persisted before navigation");
  await page.goto(`${base}/wrong-answers`);
  await page.getByRole("heading", { name: "최소 권한 원칙" }).waitFor({ state: "visible" });
  assert.equal(await page.getByRole("heading", { name: "최소 권한 원칙" }).count(), 1, "a wrong quiz concept should be available in the notes");
  await page.goto(`${base}/review`);
  await page.getByText("오답 개념").first().waitFor({ state: "visible" });
  assert.match(await page.locator("body").innerText(), /오답 개념/);
  console.log("PASS quiz state persists into review and wrong-answer routes");

  const missing = await page.goto(`${base}/courses/unknown-course`);
  assert.equal(missing?.status(), 404, "unknown courses should fail closed with a not-found response");
  assert.equal(await page.getByRole("heading", { name: "학습 자료를 찾을 수 없어요" }).count(), 1);
  console.log("PASS unknown course not-found state");

  for (const route of ["/", "/courses/isms-p", "/ontology", "/quiz", "/flashcards", "/exams"]) {
    await page.goto(`${base}${route}`);
    const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
    const violations = results.violations.map(({ id, impact, description, nodes }) => ({ id, impact, description, elements: nodes.map((node) => node.target) }));
    assert.equal(violations.length, 0, `${route} accessibility violations: ${JSON.stringify(violations, null, 2)}`);
    console.log(`PASS axe WCAG 2.1 AA ${route}`);
  }
} finally {
  await browser.close();
}
