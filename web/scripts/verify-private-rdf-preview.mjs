/** Offline-only browser audit for the locally generated PRIVATE_CANDIDATE HTML. */
import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { lstat, readFile, realpath } from "node:fs/promises";
import { extname, isAbsolute, relative, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const repoRoot = resolve(fileURLToPath(new URL("../../", import.meta.url)));
const widths = [320, 375, 768, 1440];

function within(parent, path) {
  const rel = relative(parent, path);
  return rel === "" || (rel !== ".." && !rel.startsWith(".." + sep) && !isAbsolute(rel));
}

async function readPrivateHtml(argv) {
  assert.equal(argv.length, 2, "Usage: node scripts/verify-private-rdf-preview.mjs --input ABSOLUTE_PRIVATE_HTML_PATH");
  assert.equal(argv[0], "--input", "Only --input is accepted");
  const path = argv[1];
  assert.ok(isAbsolute(path) && extname(path).toLowerCase() === ".html", "Absolute .html path required");
  assert.ok(!(await lstat(path)).isSymbolicLink(), "Symlink HTML input rejected");
  const resolved = await realpath(path);
  assert.ok(!within(repoRoot, resolved), "Private preview must remain outside the repository");
  const html = await readFile(resolved, "utf8");
  assert.ok(html.length > 0 && html.length <= 5_000_000, "Empty or oversized private HTML");
  return html;
}

function inspect() {
  const errors = [];
  const forbidden = new Set(["SCRIPT", "IFRAME", "OBJECT", "EMBED", "IMG", "AUDIO",
                             "VIDEO", "FORM", "LINK", "BASE"]);
  for (const element of document.querySelectorAll("*")) {
    if (forbidden.has(element.tagName)) errors.push("FORBIDDEN_TAG");
    for (const attr of element.attributes) {
      if (/^on[a-z]+$/i.test(attr.name) ||
          ["src", "srcset", "poster", "action", "formaction"].includes(attr.name))
        errors.push("EXECUTABLE_OR_FETCH_ATTRIBUTE");
      if (attr.name === "href" && (!attr.value.startsWith("#") || attr.value.length < 2))
        errors.push("NONLOCAL_LINK");
      if (attr.name === "style" && /url\s*\(|@import/i.test(attr.value))
        errors.push("CSS_EXTERNAL_RESOURCE");
    }
  }
  for (const style of document.querySelectorAll("style")) {
    if (/url\s*\(|@import/i.test(style.textContent ?? "")) errors.push("CSS_EXTERNAL_RESOURCE");
  }
  const csp = document.querySelector('meta[http-equiv="Content-Security-Policy"]')?.content ?? "";
  if (!/default-src\s+'none'/i.test(csp) || !/object-src\s+'none'/i.test(csp))
    errors.push("CSP_MISSING");
  const robots = document.querySelector('meta[name="robots"]')?.content ?? "";
  if (!/noindex/i.test(robots) || !/nofollow/i.test(robots)) errors.push("ROBOTS_MISSING");
  if (document.documentElement.lang !== "ko") errors.push("LANG_MISMATCH");
  if (document.querySelectorAll("h1").length !== 1 || document.querySelectorAll("main").length !== 1)
    errors.push("LANDMARKS");
  const ids = [...document.querySelectorAll("[id]")].map(element => element.id);
  if (new Set(ids).size !== ids.length) errors.push("DUPLICATE_IDS");
  const links = [...document.querySelectorAll('a[href^="#"]')];
  for (const link of links) if (!document.getElementById(link.getAttribute("href").slice(1)))
    errors.push("DANGLING_ANCHOR");
  for (const section of ["concepts", "objectives", "questions", "materials"]) {
    if (!document.querySelector("main section#" + section)) errors.push("MISSING_SECTION");
  }
  if (!document.querySelector(".notice")?.textContent?.includes("PUBLICATION HOLD"))
    errors.push("HOLD_BANNER_MISSING");
  if (!document.querySelector('nav[aria-label="문서 내 이동"]')) errors.push("NAV_MISSING");
  return { errors: [...new Set(errors)], articles: document.querySelectorAll("article[id]").length,
           summaries: document.querySelectorAll("article details summary").length,
           links: links.length, innerWidth: window.innerWidth,
           documentWidth: document.documentElement.scrollWidth };
}

async function main() {
  const html = await readPrivateHtml(process.argv.slice(2));
  const chrome = process.env.CHROME_PATH ?? [
    "C:/Program Files/Google/Chrome/Application/chrome.exe",
    "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
  ].find(existsSync);
  const browser = await chromium.launch({
    headless: true, ...(chrome ? { executablePath: chrome } : {}),
  });
  const externalRequests = [];
  const watch = request => { if (/^https?:/i.test(request.url())) externalRequests.push("ATTEMPT"); };
  try {
    const context = await browser.newContext({
      locale: "ko-KR", offline: true, javaScriptEnabled: false,
    });
    await context.route(/https?:\/\//, route => route.abort());
    const page = await context.newPage();
    page.on("request", watch);
    const responsive = [];
    for (const width of widths) {
      await page.setViewportSize({ width, height: 900 });
      // No file:// navigation, HTTP server, screenshot, or exported HTML.
      await page.setContent(html, { waitUntil: "load" });
      const state = await page.evaluate(inspect);
      assert.deepEqual(state.errors, [], "Structure/security: " + state.errors.join(","));
      assert.ok(state.articles > 0 && state.articles === state.summaries, "Missing native disclosures");
      assert.ok(state.documentWidth <= state.innerWidth + 1, "Horizontal overflow at " + width);
      await page.locator("article details").evaluateAll(elements => {
        for (const element of elements) element.open = true;
      });
      const expanded = await page.evaluate(() => document.documentElement.scrollWidth);
      assert.ok(expanded <= width + 1, "Expanded disclosures overflow at " + width);
      responsive.push({ width, articles: state.articles, links: state.links, overflow: false });
    }
    assert.equal(externalRequests.length, 0, "HTML attempted an external request");

    await page.setViewportSize({ width: 375, height: 900 });
    await page.setContent(html, { waitUntil: "load" });
    const first = page.locator("article details").first();
    const summary = first.locator("summary");
    await summary.focus();
    await page.keyboard.press("Enter");
    assert.equal(await first.getAttribute("open"), "", "Keyboard Enter must expand details");
    await page.keyboard.press("Enter");
    assert.equal(await first.getAttribute("open"), null, "Keyboard Enter must collapse details");
    await summary.focus();
    await page.keyboard.press("Enter");
    const articleLink = first.locator('a[href^="#n-"]').first();
    if (await articleLink.count()) {
      const href = await articleLink.getAttribute("href");
      await articleLink.click();
      assert.equal(await page.evaluate(() => window.location.hash),
                   href, "Internal link must navigate to its local node");
    }
    assert.equal(externalRequests.length, 0, "Keyboard navigation requested external network");
    await context.close();

    // Axe requires JS, so audit the checked static markup separately in memory.
    // The source HTML is never published; the isolated context remains offline.
    const axeContext = await browser.newContext({
      locale: "ko-KR", offline: true, bypassCSP: true,
    });
    await axeContext.route(/https?:\/\//, route => route.abort());
    const axePage = await axeContext.newPage();
    axePage.on("request", watch);
    await axePage.setViewportSize({ width: 375, height: 900 });
    await axePage.setContent(html, { waitUntil: "load" });
    await axePage.locator("details").evaluateAll(elements => {
      for (const element of elements) element.open = true;
    });
    const result = await new AxeBuilder({ page: axePage })
      .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
    const rules = result.violations.map(violation => violation.id);
    assert.deepEqual(rules, [], "Axe WCAG rule violations: " + rules.join(","));
    assert.equal(externalRequests.length, 0, "Accessibility inspection requested external network");
    await axeContext.close();

    console.log(JSON.stringify({
      status: "PASS_SCOPED_LOCAL_BROWSER", browserVersion: browser.version(),
      responsive, keyboardDisclosure: "PASS", internalAnchors: "PASS",
      attemptedExternalRequests: 0, axeWcagViolations: 0,
      source: "USER_SUPPLIED_LOCAL_HTML", mode: "MEMORY_ONLY_NO_HTTP_NO_OUTPUT_FILES",
      rightsStatus: "UNKNOWN", publicationDecision: "HOLD",
    }, null, 2));
  } finally {
    await browser.close();
  }
}

try {
  await main();
} catch (error) {
  // Only limited diagnostic codes, never HTML/labels/screenshots/private JSON.
  console.error("PRIVATE_BROWSER_AUDIT_FAIL:", String(error?.message ?? "Unknown").slice(0, 250));
  process.exitCode = 1;
}
