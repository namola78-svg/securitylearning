import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { chromium } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const executablePath = process.env.CHROME_PATH ?? [
  "C:/Program Files/Google/Chrome/Application/chrome.exe",
  "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
].find(existsSync);
const browser = await chromium.launch({ headless: true, ...(executablePath ? { executablePath } : {}) });
const context = await browser.newContext();
const page = await context.newPage();
const base = process.env.BASE_URL ?? "http://127.0.0.1:3000";
const courseRoutes = ["isms-p", "cppg", "security-engineer", "security-industrial", "sw-weakness", "information-engineer", "information-industrial"].map((id) => `/courses/${id}`);
const conceptRoutes = ["least-privilege", "role-access", "access-review", "separation-duties", "identity-authentication", "input-validation", "control-purpose", "secure-design", "relational-data-model"].map((id) => `/concepts/${id}`);
const routes = ["/", "/programmes", ...courseRoutes, ...conceptRoutes, "/flashcards", "/quiz", "/exams", "/review", "/wrong-answers", "/ontology"];

try {
  await page.setExtraHTTPHeaders({ "Accept-Language": "en-US,en;q=0.9,ko;q=0.8" });
  await page.goto(`${base}/ontology`);
  assert.equal(await page.locator("html").getAttribute("lang"), "en", "Lookup should negotiate en-US to supported locale en");
  assert.equal(await page.locator('.graph-heading [lang="ko"]').count(), 1, "the Korean synthetic label should retain its actual language under English UI locale");
  await context.addCookies([{ name: "securitylearning-locale", value: "ko-KR", url: base }]);
  await page.reload();
  assert.equal(await page.locator("html").getAttribute("lang"), "ko", "explicit user locale should take priority over Accept-Language");
  await context.clearCookies();
  await page.setExtraHTTPHeaders({ "Accept-Language": "en" });
  await page.goto(`${base}/ontology`);
  await page.locator("#ui-locale").selectOption("ko");
  let localePreferenceResponse;
  const captureLocalePreference = (response) => {
    if (response.request().method() === "POST" && new URL(response.url()).pathname === "/locale") {
      localePreferenceResponse = response;
    }
  };
  page.on("response", captureLocalePreference);
  await page.getByRole("button", { name: "Save" }).click();
  page.off("response", captureLocalePreference);
  assert.equal(localePreferenceResponse?.status(), 303, "valid locale preference POST should redirect with 303");
  assert.match(await localePreferenceResponse.headerValue("set-cookie") ?? "", /securitylearning-locale=ko/, "locale preference POST should set the selected locale cookie");
  assert.equal(await page.locator("html").getAttribute("lang"), "ko", "the explicit locale control should persist the selected preference");
  await context.clearCookies();
  await page.setExtraHTTPHeaders({ "Accept-Language": "en-US,en;q=0.9,ko;q=0.8" });
  await context.addCookies([{ name: "securitylearning-locale", value: "fr", url: base }]);
  await page.reload();
  assert.equal(await page.locator("html").getAttribute("lang"), "ko", "a valid unsupported explicit locale should use the default without consulting the header");
  await context.clearCookies();
  await context.addCookies([{ name: "securitylearning-locale", value: "en_US", url: base }]);
  await page.reload();
  assert.equal(await page.locator("html").getAttribute("lang"), "en", "a malformed explicit value should fall through to Accept-Language");
  await context.clearCookies();
  await page.setExtraHTTPHeaders({ "Accept-Language": "en;q=0,ko;q=0.8" });
  await page.goto(`${base}/ontology`);
  assert.equal(await page.locator("html").getAttribute("lang"), "ko", "q=0 should exclude English when Korean is acceptable");
  await page.setExtraHTTPHeaders({ "Accept-Language": "*" });
  await page.goto(`${base}/ontology`);
  assert.equal(await page.locator("html").getAttribute("lang"), "ko", "a terminal wildcard should use the product default");
  await page.setExtraHTTPHeaders({ "Accept-Language": "ko" });
  console.log("PASS locale preference precedence, Lookup, q=0 exclusion, wildcard, and label language metadata");

  for (const viewport of [{ width: 320, height: 760 }, { width: 375, height: 812 }, { width: 390, height: 844 }, { width: 1440, height: 1000 }]) {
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
  await page.waitForFunction((expectedId) => document.querySelector(".graph-node-center")?.getAttribute("data-concept-id") === expectedId, selectedConceptId);
  assert.equal(await page.locator(".graph-node-center").getAttribute("data-concept-id"), selectedConceptId, "Enter should select the focused graph node");
  const graphTitle = await page.locator(".graph-heading h2").innerText();
  assert.equal(await page.locator(".selected-concept-title").innerText(), graphTitle, "graph and detail panel should show the same selected concept");
  const conceptLink = page.locator('.ontology-detail a[href^="/concepts/"]').first();
  const conceptHref = await conceptLink.getAttribute("href");
  assert.ok(conceptHref);
  await conceptLink.click();
  await page.waitForURL(`**${conceptHref}`);
  assert.equal(await page.locator("h1").first().innerText(), graphTitle, "detail route should preserve the selected concept");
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

  await page.goto(`${base}/programmes`);
  assert.equal(await page.locator(".catalogue-card").count(), 7, "catalogue should show all seven programme cards");
  const programmeHrefs = (await page.locator(".catalogue-link").evaluateAll((links) => links.map((link) => link.getAttribute("href")))).sort();
  assert.deepEqual(programmeHrefs, ["/courses/cppg", "/courses/information-engineer", "/courses/information-industrial", "/courses/isms-p", "/courses/security-engineer", "/courses/security-industrial", "/courses/sw-weakness"].sort(), "every programme card should link to its existing course route");
  assert.equal(await page.getByRole("link", { name: "SW보안약점진단원 데모 과정 보기" }).getAttribute("href"), "/courses/sw-weakness");
  await page.getByRole("searchbox", { name: "이름으로 검색" }).fill("정보보안");
  assert.equal(await page.locator(".catalogue-card").count(), 2, "name search should filter the catalogue");
  assert.equal(await page.locator(".catalogue-result-count").innerText(), "2개 트랙 표시");
  await page.getByRole("combobox", { name: "트랙 유형" }).selectOption("program");
  assert.equal(await page.locator(".catalogue-card").count(), 0, "type and search filters should combine");
  assert.equal(await page.getByRole("heading", { name: "검색 결과가 없습니다" }).count(), 1);
  await page.getByRole("searchbox", { name: "이름으로 검색" }).fill("");
  assert.equal(await page.locator(".catalogue-card").count(), 1, "program filter should retain the program track");
  assert.equal(await page.locator(".catalogue-card").getAttribute("data-programme-kind"), "program");
  console.log("PASS seven-programme catalogue, combined search/filter, empty state, and course route");

  await page.setViewportSize({ width: 320, height: 760 });
  await page.goto(`${base}/flashcards`);
  const flashcardStateBeforeBrowse = await page.evaluate(() => localStorage.getItem("security-learning-state"));
  await page.getByLabel("자격과정").selectOption("isms-p");
  await page.getByRole("button", { name: "필터 적용" }).click();
  await page.waitForURL((url) => url.searchParams.get("course") === "isms-p", { waitUntil: "load" });
  assert.equal(new URL(page.url()).searchParams.get("course"), "isms-p", "submitted programme should be present in the URL");
  const availableUnits = await page.getByLabel("영역").locator("option").evaluateAll((options) => options.map((option) => option.value).filter(Boolean));
  assert.deepEqual(availableUnits, ["접근 통제"], "unit options should be scoped to the selected programme after submission");
  await page.getByRole("link", { name: "필터 초기화" }).click();
  await page.waitForURL((url) => url.pathname === "/flashcards" && !url.searchParams.has("q"), { waitUntil: "load" });
  assert.equal(await page.getByRole("searchbox", { name: "질문 및 개념 제목 검색" }).inputValue(), "", "reset should clear the search field");
  await page.getByLabel("자격과정").selectOption("");
  await page.getByLabel("영역").selectOption("");
  await page.getByRole("searchbox", { name: "질문 및 개념 제목 검색" }).fill("이란 무엇인가요");
  assert.equal(await page.getByRole("searchbox", { name: "질문 및 개념 제목 검색" }).inputValue(), "이란 무엇인가요", "search input should retain typed question text");
  await page.getByRole("button", { name: "필터 적용" }).click();
  await page.waitForURL((url) => url.searchParams.get("q") === "이란 무엇인가요", { waitUntil: "load" });
  assert.equal(new URL(page.url()).searchParams.get("q"), "이란 무엇인가요", "GET submission should include the question search");
  assert.equal(await page.locator("#flashcard-position").innerText(), "카드 1 / 1", "question front search should return the matching card");
  await page.getByRole("searchbox", { name: "질문 및 개념 제목 검색" }).fill("보안 통제의 목적");
  assert.equal(await page.getByRole("searchbox", { name: "질문 및 개념 제목 검색" }).inputValue(), "보안 통제의 목적");
  await page.getByRole("button", { name: "필터 적용" }).click();
  await page.waitForURL((url) => url.searchParams.get("q") === "보안 통제의 목적", { waitUntil: "load" });
  assert.equal(new URL(page.url()).searchParams.get("q"), "보안 통제의 목적");
  assert.equal(await page.locator("#flashcard-position").innerText(), "카드 1 / 1", "concept title search should return the matching card");
  await page.getByLabel("자격과정").selectOption("security-industrial");
  await page.getByRole("button", { name: "필터 적용" }).click();
  await page.waitForURL((url) => url.searchParams.get("course") === "security-industrial" && url.searchParams.get("q") === "보안 통제의 목적", { waitUntil: "load" });
  assert.equal(await page.locator("input[name=\"q\"]").inputValue(), "보안 통제의 목적", "course change should preserve the applied search");
  assert.equal(await page.locator("#flashcard-position").innerText(), "카드 1 / 1");
  await page.getByRole("link", { name: "필터 초기화" }).click();
  await page.waitForURL((url) => url.pathname === "/flashcards" && !url.searchParams.has("q"), { waitUntil: "load" });
  assert.equal(await page.getByRole("searchbox", { name: "질문 및 개념 제목 검색" }).inputValue(), "", "reset should return to an empty search");
  assert.equal(await page.evaluate(() => localStorage.getItem("security-learning-state")), flashcardStateBeforeBrowse, "catalogue filters and selection must not write learning state");
  await page.goto(`${base}/flashcards?card=fc-1`);
  assert.equal(await page.getByRole("button", { name: "이전 카드" }).isDisabled(), true, "first flashcard should disable previous navigation");
  const flashcard = page.getByRole("button", { name: "플래시카드 뒤집기" });
  await flashcard.click();
  assert.equal(await flashcard.getAttribute("aria-pressed"), "true", "flipped state should be exposed accessibly");
  await page.getByRole("button", { name: "다음 카드" }).click();
  assert.equal(await page.getByText("카드 2 / 5").count(), 1);
  assert.equal(await page.getByRole("button", { name: "플래시카드 뒤집기" }).getAttribute("aria-pressed"), "false", "moving cards should reset the flip");
  await page.getByRole("button", { name: "이전 카드" }).click();
  for (let i = 0; i < 4; i += 1) await page.getByRole("button", { name: "다음 카드" }).click();
  assert.equal(await page.getByText("카드 5 / 5").count(), 1);
  assert.equal(await page.getByRole("button", { name: "다음 카드" }).isDisabled(), true, "last flashcard should disable next navigation");
  const flashcardWidth = await page.evaluate(() => ({ viewport: window.innerWidth, document: document.documentElement.scrollWidth }));
  assert.ok(flashcardWidth.document <= flashcardWidth.viewport, `flashcards overflow at 320px: ${JSON.stringify(flashcardWidth)}`);
  console.log("PASS flashcard flip state, bidirectional navigation, boundaries, and 320px layout");

  const historyContext = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const seededLearningState = { completed: ["q-1"], wrong: ["least-privilege"], reviewed: ["access-review"] };
  await historyContext.addInitScript((state) => localStorage.setItem("security-learning-state", JSON.stringify(state)), seededLearningState);
  const historyPage = await historyContext.newPage();
  const historyUrl = new URL(`${base}/flashcards`);
  historyUrl.searchParams.set("q", "무엇");
  historyUrl.searchParams.set("card", "fc-1");
  await historyPage.goto(historyUrl.toString());
  assert.equal(await historyPage.locator("#flashcard-position").innerText(), "카드 1 / 4", "history fixture should expose four matching cards");
  const historyStateBefore = await historyPage.evaluate(() => JSON.parse(localStorage.getItem("security-learning-state") ?? "{}"));
  const assertHistoryCard = async (expectedId) => {
    await historyPage.waitForFunction((id) => {
      const urlId = new URL(location.href).searchParams.get("card");
      const current = document.querySelector("nav[aria-label=\"검색된 플래시카드\"] a[aria-current=\"page\"]");
      return urlId === id && current && new URL(current.href).searchParams.get("card") === id
        && document.querySelector(".flashcard-copy")?.textContent?.trim() === current.querySelector("span")?.textContent?.trim();
    }, expectedId);
    const url = new URL(historyPage.url());
    assert.equal(url.searchParams.get("card"), expectedId, "URL card id should match the visible card");
    assert.equal(url.searchParams.get("q"), "무엇", "search filter should survive card history navigation");
    assert.deepEqual(await historyPage.evaluate(() => JSON.parse(localStorage.getItem("security-learning-state") ?? "{}")), historyStateBefore, "history navigation must not change completed/wrong/reviewed state");
  };
  await assertHistoryCard("fc-1");
  await historyPage.getByRole("button", { name: "다음 카드" }).click();
  await assertHistoryCard("fc-2");
  await historyPage.getByRole("button", { name: "이전 카드" }).click();
  await assertHistoryCard("fc-1");
  await historyPage.getByRole("button", { name: "다음 카드" }).click();
  await assertHistoryCard("fc-2");
  await historyPage.goBack();
  await assertHistoryCard("fc-1");
  await historyPage.goForward();
  await assertHistoryCard("fc-2");
  for (const invalidUrl of [
    `${base}/flashcards?card=unknown-card`,
    `${base}/flashcards?card=fc-1&card=fc-2`,
    `${base}/flashcards?course=isms-p&card=fc-2`,
  ]) {
    const invalidResponse = await historyPage.goto(invalidUrl);
    assert.equal(invalidResponse?.status(), 200, "invalid selection should render a safe page");
    assert.equal(await historyPage.locator("button.flashcard").count(), 0, "invalid, duplicate, and out-of-filter card ids must not select a card");
    assert.equal(await historyPage.locator("nav[aria-label=\"검색된 플래시카드\"] a[aria-current=\"page\"]").count(), 0, "invalid card ids must not mark any card current");
    assert.equal(await historyPage.getByRole("status").count(), 1, "invalid selection should expose a status message");
    assert.deepEqual(await historyPage.evaluate(() => JSON.parse(localStorage.getItem("security-learning-state") ?? "{}")), historyStateBefore, "invalid history routes must not change learning state");
  }
  await historyPage.goto(`${base}/flashcards`);
  await historyPage.getByRole("searchbox", { name: "질문 및 개념 제목 검색" }).fill("이란 무엇인가요");
  await historyPage.getByLabel("자격과정").selectOption("isms-p");
  await historyPage.getByLabel("영역").selectOption("접근 통제");
  await historyPage.getByRole("button", { name: "필터 적용" }).click();
  await historyPage.waitForURL((url) => url.searchParams.get("course") === "isms-p" && url.searchParams.get("unit") === "접근 통제" && url.searchParams.get("q") === "이란 무엇인가요");
  await historyPage.goBack();
  await historyPage.waitForURL((url) => url.pathname === "/flashcards" && !url.searchParams.has("course"));
  await historyPage.goForward();
  await historyPage.waitForURL((url) => url.searchParams.get("course") === "isms-p" && url.searchParams.get("unit") === "접근 통제" && url.searchParams.get("q") === "이란 무엇인가요");
  assert.equal(await historyPage.getByLabel("자격과정").inputValue(), "isms-p", "browser forward should restore course filter");
  assert.equal(await historyPage.getByLabel("영역").inputValue(), "접근 통제", "browser forward should restore unit filter");
  assert.equal(await historyPage.getByRole("searchbox", { name: "질문 및 개념 제목 검색" }).inputValue(), "이란 무엇인가요", "browser forward should restore search query");
  assert.deepEqual(await historyPage.evaluate(() => JSON.parse(localStorage.getItem("security-learning-state") ?? "{}")), historyStateBefore, "filter history must not change learning state");
  await historyContext.close();
  console.log("PASS flashcard URL, Previous/Next, Browser Back/Forward, filters, fail-closed IDs, and learning-state invariance");

  const noJsContext = await browser.newContext({ javaScriptEnabled: false, viewport: { width: 390, height: 844 } });
  const noJsPage = await noJsContext.newPage();
  const noJsResponse = await noJsPage.goto(`${base}/flashcards?card=fc-1`);
  assert.equal(noJsResponse?.status(), 200, "no-JS flashcards should server-render");
  const answerDisclosure = noJsPage.locator("noscript details");
  assert.equal(await answerDisclosure.count(), 1, "no-JS page should render a native answer disclosure");
  await answerDisclosure.locator("summary").click();
  assert.equal(await answerDisclosure.locator("p").isVisible(), true, "native details should reveal the answer without JavaScript");
  await noJsPage.getByLabel("자격과정").selectOption("isms-p");
  await noJsPage.getByRole("button", { name: "필터 적용" }).click();
  await noJsPage.waitForURL(/course=isms-p/);
  assert.equal(await noJsPage.locator("#flashcard-position").innerText(), "카드 1 / 1", "native filter form should work without JavaScript");
  await noJsPage.getByRole("searchbox", { name: "질문 및 개념 제목 검색" }).fill("이란 무엇인가요");
  await noJsPage.getByRole("button", { name: "필터 적용" }).click();
  await noJsPage.waitForURL((url) => url.searchParams.get("q") === "이란 무엇인가요");
  assert.equal(new URL(noJsPage.url()).searchParams.get("q"), "이란 무엇인가요", "no-JS GET form should submit the search query");
  assert.equal(await noJsPage.locator("#flashcard-position").innerText(), "카드 1 / 1", "no-JS question search should render the matching card");
  await noJsContext.close();
  console.log("PASS no-JS SSR, native answer disclosure, and programme filter");

  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.evaluate(() => localStorage.clear());
  await page.goto(`${base}/quiz`);
  await page.getByLabel(/모든 사용자에게 동일한 관리자 권한/).check();
  await page.getByRole("button", { name: "2번 문제, 이번 세션 미제출" }).click();
  await page.getByRole("button", { name: "1번 문제, 이번 세션 미제출" }).click();
  assert.equal(await page.getByLabel(/모든 사용자에게 동일한 관리자 권한/).isChecked(), true, "question selection should persist across navigation");
  await page.getByRole("button", { name: "답안 제출" }).click();
  await page.getByRole("button", { name: "2번 문제, 이번 세션 미제출" }).click();
  await page.getByRole("button", { name: "1번 문제, 이번 세션 제출 완료" }).click();
  assert.match(await page.locator(".feedback").innerText(), /다시 살펴볼까요/);
  const quizState = await page.evaluate(() => JSON.parse(localStorage.getItem("security-learning-state") ?? "{}"));
  assert.equal(quizState.completed.filter((id) => id === "q-1").length, 1, "question navigation should not duplicate completion records");
  assert.equal(quizState.wrong.filter((id) => id === "least-privilege").length, 1, "question navigation should not duplicate wrong-concept records");
  await page.reload();
  assert.equal(await page.getByLabel(/모든 사용자에게 동일한 관리자 권한/).isChecked(), false, "refresh should clear current quiz selection");
  assert.equal(await page.getByRole("button", { name: "1번 문제, 이번 세션 미제출" }).count(), 1, "refresh should clear current quiz submission state");
  assert.deepEqual(await page.evaluate(() => JSON.parse(localStorage.getItem("security-learning-state") ?? "{}")), quizState, "refresh should retain accumulated quiz learning history");
  console.log("PASS quiz navigation preserves choices and feedback with single learning records");

  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.goto(`${base}/review`);
  await page.locator(".side-nav a[href='/review'] .nav-count").waitFor({ state: "visible" });
  assert.equal(await page.locator(".side-nav a[href='/review'] .nav-count").innerText(), "9", "sidebar should show the actual unreviewed canonical concept count");
  assert.match(await page.locator(".review-summary").innerText(), /전체 9개 · 복습 필요 9개 · 복습 완료 0개/);
  assert.equal(await page.locator(".review-concept[data-review-state='due']").count(), 9, "review queue should show all due items, beyond the former five-item limit");
  assert.equal(await page.getByRole("button", { name: "복습 필요 개념 필터" }).getAttribute("aria-pressed"), "true");
  await page.getByRole("button", { name: "전체 개념 필터" }).focus();
  await page.keyboard.press("Enter");
  assert.equal(await page.getByRole("button", { name: "전체 개념 필터" }).getAttribute("aria-pressed"), "true", "filter controls should be keyboard operable and expose the selected state");
  assert.equal(await page.locator(".review-concept").count(), 9, "all filter should show the entire canonical set");
  await page.getByRole("button", { name: "복습 완료 개념 필터" }).click();
  assert.equal(await page.getByText("아직 복습 완료한 개념이 없습니다").count(), 1);
  await page.getByRole("button", { name: "복습 필요 개념 필터" }).click();
  await page.getByRole("button", { name: "최소 권한 원칙 복습 완료로 표시" }).focus();
  await page.keyboard.press("Enter");
  assert.match(await page.locator(".sr-only[role='status']").innerText(), /최소 권한 원칙 개념을 복습 완료로 표시했습니다/);
  assert.equal(await page.locator(".side-nav a[href='/review'] .nav-count").innerText(), "8", "sidebar count should update after the saved review transition");
  const stateAfterReview = await page.evaluate(() => JSON.parse(localStorage.getItem("security-learning-state") ?? "{}"));
  assert.deepEqual(stateAfterReview.wrong, quizState.wrong, "marking review complete must retain stored wrong concepts");
  await page.goto(`${base}/wrong-answers`);
  await page.locator(".wrong-card").first().waitFor({ state: "visible" });
  assert.equal(await page.locator(".wrong-card").count(), 1, "wrong answer should remain listed after review completion");
  assert.equal(await page.locator(".wrong-card").getAttribute("data-review-state"), "completed", "wrong record and current review status should remain distinct");
  await page.setViewportSize({ width: 320, height: 760 });
  const reviewWidth = await page.evaluate(() => ({ viewport: window.innerWidth, document: document.documentElement.scrollWidth }));
  assert.ok(reviewWidth.document <= reviewWidth.viewport, `wrong-answer view overflows at 320px: ${JSON.stringify(reviewWidth)}`);
  console.log("PASS full review queue, filters, review state transition, sidebar count, and wrong-answer retention");

  const learningStateBeforeExam = await page.evaluate(() => localStorage.getItem("security-learning-state"));
  await page.goto(`${base}/exams`);
  assert.match(await page.locator(".exam-choice").nth(0).innerText(), /종합 데모 모의고사[\s\S]*검증된 합성 문항 5개[\s\S]*10분/);
  assert.match(await page.locator(".exam-choice").nth(1).innerText(), /5문항 반복 연습[\s\S]*검증된 합성 문항 5개[\s\S]*15분/);
  assert.match(await page.locator(".exam-picker").innerText(), /두 선택지는 동일한 검증된 합성 문항 5개를 사용합니다\. 제한 시간만 다르며/);
  await page.getByRole("button", { name: /종합 데모 모의고사/ }).click();
  await page.getByRole("button", { name: "데모 모의고사 시작" }).click();
  assert.equal(await page.getByText("문제 1 / 5").count(), 1, "selected exam should open with the chosen question count");
  const examQuestionIds = await page.locator(".question-jump button").evaluateAll((buttons) => buttons.map((button) => button.getAttribute("aria-label")));
  assert.equal(examQuestionIds.length, 5, "exam navigation should expose only the available canonical question count");
  assert.equal(new Set(examQuestionIds).size, 5, "exam navigation should not duplicate question IDs");
  await page.getByRole("button", { name: "2번 문제, 미응답" }).click();
  assert.equal(await page.getByText("문제 2 / 5").count(), 1, "question navigation should change the active question");
  const timer = page.getByRole("timer");
  assert.ok(await timer.getAttribute("aria-label"), "timer should expose its remaining time");
  assert.equal(await timer.getAttribute("aria-live"), null, "timer should not announce every second");
  await page.getByRole("button", { name: "이전 문제" }).click();
  await page.getByRole("button", { name: "다음 문제" }).click();
  assert.equal(await page.getByText("문제 2 / 5").count(), 1, "exam navigation should retain its boundary and active position");
  await page.getByRole("button", { name: "데모 모의고사 제출" }).click();
  assert.match(await page.locator(".result-panel").innerText(), /DEMO RESULT · SYNTHETIC ANSWER KEY/);
  assert.match(await page.locator(".result-panel").innerText(), /공식 시험 점수나 합격 예측이 아니며 학습 기록에 저장되지 않았습니다/);
  assert.equal(await page.evaluate(() => localStorage.getItem("security-learning-state")), learningStateBeforeExam, "mock exam must not update accumulated learning records");
  await page.goto(`${base}/exams`);
  await page.getByRole("button", { name: /5문항 반복 연습/ }).click();
  assert.equal(await page.getByRole("heading", { name: "5문항 반복 연습" }).count(), 1, "the second option should keep its neutral label on the start screen");
  await page.getByRole("button", { name: "데모 모의고사 시작" }).click();
  assert.equal(await page.getByText("문제 1 / 5").count(), 1, "every exam choice should use the available canonical question count");
  await page.setViewportSize({ width: 320, height: 760 });
  const examWidth = await page.evaluate(() => ({ viewport: window.innerWidth, document: document.documentElement.scrollWidth }));
  assert.ok(examWidth.document <= examWidth.viewport, `exam overflows at 320px: ${JSON.stringify(examWidth)}`);
  console.log("PASS exam question integrity, synthetic scoring disclosure, timer accessibility, and 320px layout");

  await page.goto(`${base}/quiz`);
  await page.getByLabel(/모든 사용자에게 동일한 관리자 권한/).check();
  await page.getByRole("button", { name: "답안 제출" }).click();
  assert.match(await page.locator(".feedback").innerText(), /다시 살펴볼까요/);
  const savedWrong = await page.evaluate(() => JSON.parse(localStorage.getItem("security-learning-state") ?? "{}").wrong ?? []);
  assert.ok(savedWrong.includes("least-privilege"), "the wrong quiz concept should be persisted before navigation");
  await page.goto(`${base}/wrong-answers`);
  await page.getByRole("heading", { name: "최소 권한 원칙" }).waitFor({ state: "visible" });
  assert.equal(await page.getByRole("heading", { name: "최소 권한 원칙" }).count(), 1, "a wrong quiz concept should be available in the notes");
  await page.goto(`${base}/review`);
  await page.getByRole("button", { name: "전체 개념 필터" }).click();
  assert.match(await page.locator(".review-concept").filter({ hasText: "최소 권한 원칙" }).innerText(), /저장된 오답[\s\S]*복습 완료/);
  console.log("PASS quiz state persists into review and wrong-answer routes");

  const missing = await page.goto(`${base}/courses/unknown-course`);
  assert.equal(missing?.status(), 404, "unknown courses should fail closed with a not-found response");
  assert.equal(await page.getByRole("heading", { name: "학습 자료를 찾을 수 없어요" }).count(), 1);
  console.log("PASS unknown course not-found state");

  for (const route of ["/", "/programmes", "/courses/isms-p", "/ontology", "/quiz", "/flashcards", "/exams", "/review", "/wrong-answers"]) {
    await page.goto(`${base}${route}`);
    const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
    const violations = results.violations.map(({ id, impact, description, nodes }) => ({ id, impact, description, elements: nodes.map((node) => node.target) }));
    assert.equal(violations.length, 0, `${route} accessibility violations: ${JSON.stringify(violations, null, 2)}`);
    console.log(`PASS axe WCAG 2.1 AA ${route}`);
  }

  await page.goto(`${base}/exams`);
  await page.getByRole("button", { name: /종합 데모 모의고사/ }).click();
  await page.getByRole("button", { name: "데모 모의고사 시작" }).click();
  await page.getByRole("radio").first().focus();
  await page.keyboard.press("ArrowRight");
  assert.equal(await page.getByRole("radio", { name: /업무 수행에 필요한 최소 수준의 권한만 부여/ }).isChecked(), true, "native radio options should support keyboard selection");
  await page.getByRole("button", { name: "데모 모의고사 제출" }).click();
  const resultAxe = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
  assert.equal(resultAxe.violations.length, 0, `exam result accessibility violations: ${JSON.stringify(resultAxe.violations.map(({ id, impact, nodes }) => ({ id, impact, elements: nodes.map((node) => node.target) })), null, 2)}`);
  console.log("PASS axe WCAG 2.1 AA exam result state");
} finally {
  await browser.close();
}
