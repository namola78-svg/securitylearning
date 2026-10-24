import assert from "node:assert/strict";
import { fileURLToPath } from "node:url";
import { mkdir, readFile } from "node:fs/promises";
import { chromium } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const base = process.env.BASE_URL ?? "http://localhost:3000";
const root = "/api/demo/assessments/attempts";
const browser = await chromium.launch({ headless: true, args: ["--no-zygote", "--disable-gpu"], ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}) });
console.log(`BROWSER_VERSION ${browser.version()}`);
const context = await browser.newContext({ locale: "ko-KR", viewport: { width: 320, height: 812 } });
const page = await context.newPage();
const pageErrors = [];
page.on("pageerror", error => pageErrors.push(error.message));
const fixture = await readFile(new URL("../lib/server/demo-assessment-fixture.ts", import.meta.url), "utf8");
const explanations = [...fixture.matchAll(/explanation: "([^"]+)"/g)].map(match => match[1]);
assert.equal(explanations.length, 5);
function publicOnly(text) {
  assert.doesNotMatch(text, /"(?:correctChoice|explanation|selectedChoice)"\s*:/, "unsubmitted transport exposed grading fields");
  for (const explanation of explanations) assert.ok(!text.includes(explanation), "private explanation exposed before submission");
}
async function request(path, data, ctx = context, headers = { origin: base }) {
  return ctx.request.post(`${base}${path}`, { headers, data });
}
async function checkLayout() {
  const size = await page.evaluate(() => ({ width: innerWidth, document: document.documentElement.scrollWidth }));
  assert.ok(size.document <= size.width, `result overflows: ${JSON.stringify(size)}`);
}
try {
  for (const path of ["/quiz", "/exams"]) {
    const response = await page.goto(`${base}${path}`);
    publicOnly(await response.text());
    for (const src of await page.locator("script[src]").evaluateAll(nodes => nodes.map(node => node.src))) {
      const script = await context.request.get(src); assert.equal(script.status(), 200); publicOnly(await script.text());
    }
  }
  console.log("PASS no private explanations/keys in initial quiz/exam HTML or loaded client scripts");

  await page.evaluate(() => localStorage.setItem("security-learning-state", JSON.stringify({ completed: [], wrong: ["control-purpose"], reviewed: ["identity-authentication", "input-validation", "control-purpose"] })));
  await page.getByRole("button", { name: /보안 기초 점검/ }).click();
  const startResponse = page.waitForResponse(response => response.url() === `${base}${root}` && response.request().method() === "POST");
  await page.getByRole("button", { name: "데모 시작" }).click();
  const created = await startResponse; assert.equal(created.status(), 201);
  const attempt = await created.json(); publicOnly(JSON.stringify(attempt));
  await page.getByText("문제 1 / 5").waitFor();
  const session = (await context.cookies()).find(cookie => cookie.name === "securitylearning-demo-session");
  assert.ok(session?.httpOnly); assert.equal(session.sameSite, "Strict");
  if (process.env.BROWSER_MODE === "production") assert.ok(session.secure);
  await page.getByRole("radio").nth(1).check();
  await page.getByRole("button", { name: "2번 문제로 이동" }).click(); await page.getByRole("radio").nth(0).check();
  await page.getByRole("button", { name: "4번 문제로 이동" }).click(); await page.getByRole("radio").nth(0).check();
  await page.getByRole("button", { name: "5번 문제로 이동" }).click(); await page.getByRole("radio").nth(0).check();
  await page.reload(); await page.getByText("문제 5 / 5").waitFor(); assert.ok(await page.getByRole("radio").nth(0).isChecked());
  await page.getByRole("button", { name: "1번 문제로 이동" }).click(); assert.ok(await page.getByRole("radio").nth(1).isChecked());
  await page.getByRole("button", { name: "2번 문제로 이동" }).click(); assert.ok(await page.getByRole("radio").nth(0).isChecked());
  await page.getByRole("button", { name: "3번 문제로 이동" }).click(); assert.equal(await page.locator('input[type="radio"]:checked').count(), 0);
  const resumed = await context.request.get(`${base}${root}/${attempt.attemptId}`); publicOnly(await resumed.text());
  console.log("PASS owned attempt cookie, refresh recovery and per-attempt answer draft");

  const early = await context.newPage();
  await early.goto(`${base}/exams/results/${attempt.attemptId}`);
  await early.getByRole("alert").filter({ hasText: "아직 제출하지 않은" }).waitFor();
  publicOnly(await early.locator("body").innerText());
  assert.equal(await early.getByText("합성 문항 해설").count(), 0);
  await early.close();
  assert.equal(await page.evaluate(() => JSON.parse(localStorage.getItem("security-learning-state")).demoHistory?.length ?? 0), 0);
  console.log("PASS result screen refuses pre-submission review and does not change learning state");

  const stranger = await browser.newContext({ locale: "ko-KR" });
  assert.equal((await stranger.request.get(`${base}${root}/${attempt.attemptId}`)).status(), 404);
  const body = { assessmentId: attempt.assessmentId, answers: attempt.items.map(item => ({ itemId: item.itemId, choice: null })) };
  assert.equal((await request(`${root}/${attempt.attemptId}/submit`, body, stranger)).status(), 404);
  for (const headers of [{ origin: "null" }, { origin: "https://attacker.example", referer: `${base}/exams` }, {}]) {
    assert.equal((await request(root, { assessmentId: "demo-foundations" }, context, headers)).status(), 403);
  }
  assert.equal((await request(`${root}/${attempt.attemptId}/submit`, { ...body, correct: 5 })).status(), 400);
  assert.equal((await context.request.get(`${base}${root}/${attempt.attemptId}`)).headers()["cache-control"], "private, no-store");
  await stranger.close();
  console.log("PASS live HTTP rejects foreign/opaque/missing source, another browser and forged grading fields");

  const submittedResponse = page.waitForResponse(response => response.url().endsWith(`/${attempt.attemptId}/submit`));
  await page.getByRole("button", { name: "시험 제출" }).click(); await page.getByRole("button", { name: "제출하고 결과 보기", exact: true }).click();
  const submitted = await submittedResponse; assert.equal(submitted.status(), 200);
  const result = await submitted.json(); assert.equal(result.correct, 3); assert.equal(result.total, 5);
  assert.deepEqual(result.items.map(item => item.outcome), ["correct", "incorrect", "unanswered", "correct", "correct"]);
  await page.waitForURL(`**/exams/results/${attempt.attemptId}`); await page.getByRole("heading", { name: "연습을 마쳤어요" }).waitFor();
  await page.getByText("5문항 중 3개 정답", { exact: false }).waitFor();
  const saved = await page.evaluate(() => JSON.parse(localStorage.getItem("security-learning-state")));
  assert.deepEqual(saved.wrong.sort(), ["identity-authentication", "input-validation"]);
  assert.deepEqual(saved.reviewed, ["control-purpose"]); assert.equal(saved.completed.length, 5); assert.equal(saved.demoHistory.length, 1);
  await page.getByRole("button", { name: "3번 문항 검토 · 미응답" }).focus(); await page.keyboard.press("Enter");
  await page.getByText("선택한 답: 미응답", { exact: true }).waitFor();
  assert.match(await page.locator(".feedback").innerText(), /입력값은 형식과 범위/);
  assert.equal(await page.getByRole("link", { name: "관련 개념 보기" }).getAttribute("href"), "/concepts/input-validation");
  const screenshots = new URL(`../test-results/assessment-browser/${process.env.BROWSER_MODE ?? "production"}/`, import.meta.url);
  await mkdir(screenshots, { recursive: true });
  for (const width of [320, 375, 1440]) {
    await page.setViewportSize({ width, height: 900 }); await checkLayout();
    await page.screenshot({ path: fileURLToPath(new URL(`result-${width}.png`, screenshots)), fullPage: true });
  }
  const axe = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
  assert.deepEqual(axe.violations.map(item => ({ id: item.id, impact: item.impact, nodes: item.nodes.map(node => node.target) })), []);
  console.log("PASS server result, correct/wrong/unanswered review, keyboard navigation, concept link, responsive layout and Axe");

  await page.reload(); await page.getByRole("heading", { name: "연습을 마쳤어요" }).waitFor();
  assert.equal(await page.evaluate(() => JSON.parse(localStorage.getItem("security-learning-state")).demoHistory.length), 1);
  const same = { assessmentId: attempt.assessmentId, answers: result.items.map(item => ({ itemId: item.itemId, choice: item.selectedChoice })).reverse() };
  assert.deepEqual(await (await request(`${root}/${attempt.attemptId}/submit`, same)).json(), result);
  same.answers[0].choice = 1; assert.equal((await request(`${root}/${attempt.attemptId}/submit`, same)).status(), 409);
  console.log("PASS stable result refresh, history deduplication and immutable idempotent submission");

  await page.getByRole("link", { name: "새 데모 시작" }).click();
  await page.getByRole("button", { name: /접근 통제 미니 모의고사/ }).click();
  await page.getByRole("button", { name: "데모 시작" }).click(); await page.getByText("문제 1 / 8").waitFor();
  assert.equal(await page.locator('input[type="radio"]:checked').count(), 0);
  const newId = await page.evaluate(() => sessionStorage.getItem("securitylearning-demo-active-v1")); assert.notEqual(newId, attempt.attemptId);
  await page.getByRole("button", { name: "8번 문제로 이동" }).click(); await page.getByText("문제 8 / 8").waitFor(); await checkLayout();
  await page.getByRole("button", { name: "이 시도 나가기" }).click();
  await page.getByRole("button", { name: "답안 지우고 나가기", exact: true }).click();
  console.log("PASS retry creates a fresh eight-item attempt with empty answers and preserves prior history");

  await page.goto(`${base}/quiz`); await page.getByRole("radio").nth(0).check(); await page.getByRole("button", { name: "답안 제출" }).click();
  await page.getByRole("status").filter({ hasText: "다시 살펴볼까요" }).waitFor();
  await page.goto(`${base}/wrong-answers`); await page.getByRole("heading", { name: "최소 권한 원칙" }).waitFor();
  await page.goto(`${base}/review`); await page.getByText("오답 개념").first().waitFor();
  console.log("PASS quick quiz uses server grading and updates wrong-answer/review flows");

  // The last concept is ninth in the catalogue. Real server grading must promote it ahead of unreviewed concepts.
  const reviewStart = await request(root, { assessmentId: "demo-foundations" });
  assert.equal(reviewStart.status(), 201);
  const reviewAttempt = await reviewStart.json();
  const reviewSubmission = await request(`${root}/${reviewAttempt.attemptId}/submit`, {
    assessmentId: reviewAttempt.assessmentId,
    answers: reviewAttempt.items.map((item, index) => ({ itemId: item.itemId, choice: [1, 1, 0, 0, 1][index] })),
  });
  assert.equal(reviewSubmission.status(), 200);
  const reviewResult = await reviewSubmission.json();
  assert.equal(reviewResult.correct, 4);
  assert.equal(reviewResult.items[4].conceptId, "relational-data-model");
  assert.equal(reviewResult.items[4].outcome, "incorrect");
  await page.goto(`${base}/exams/results/${reviewAttempt.attemptId}`);
  await page.getByRole("heading", { name: "연습을 마쳤어요" }).waitFor();
  assert.deepEqual(await page.evaluate(() => JSON.parse(localStorage.getItem("security-learning-state")).wrong), ["relational-data-model"]);
  await page.goto(`${base}/review`);
  const firstReview = page.locator(".review-concept").first();
  await firstReview.getByRole("heading", { name: "관계형 데이터 모델" }).waitFor();
  assert.equal(await page.locator(".review-concept").count(), 5);
  assert.match(await firstReview.innerText(), /오답 개념/);
  assert.equal(await firstReview.getByRole("link", { name: /복습하기/ }).getAttribute("href"), "/concepts/relational-data-model");
  assert.equal(await page.locator(".review-concept").nth(1).getByRole("heading").innerText(), "최소 권한 원칙");
  await page.reload();
  await page.locator(".review-concept").first().getByRole("heading", { name: "관계형 데이터 모델" }).waitFor();
  await page.setViewportSize({ width: 375, height: 900 });
  await page.screenshot({ path: fileURLToPath(new URL("review-priority-375.png", screenshots)), fullPage: true });
  console.log("PASS server-graded late-catalogue wrong concept precedes unreviewed concepts within the five-item review queue after reload");

  await page.goto(`${base}/`);
  const dashboardWrong = page.locator(".stat-card").filter({ has: page.getByText("오답 개념", { exact: true }) });
  const dashboardReviewed = page.locator(".stat-card").filter({ has: page.getByText("복습 완료 개념", { exact: true }) });
  await dashboardWrong.locator("strong").filter({ hasText: /^1\s*개$/ }).waitFor();
  assert.match(await dashboardReviewed.locator("strong").innerText(), /^1\s*개$/);
  assert.equal(await page.locator(".review-row").count(), 1);
  assert.equal(await page.locator(".review-row").getAttribute("href"), "/concepts/relational-data-model");
  assert.equal(await page.getByText("이번 주 학습", { exact: true }).count(), 0);
  await page.screenshot({ path: fileURLToPath(new URL("dashboard-wrong-375.png", screenshots)), fullPage: true });

  await page.goto(`${base}/wrong-answers`);
  const wrongCard = page.locator(".wrong-card").filter({ has: page.getByRole("heading", { name: "관계형 데이터 모델" }) });
  const retryLink = wrongCard.getByRole("link", { name: "다시 풀기" });
  assert.equal(await retryLink.getAttribute("href"), "/quiz?question=q-5");
  await retryLink.click();
  await page.waitForURL(url => url.pathname === "/quiz" && url.searchParams.get("question") === "q-5");
  await page.getByText("문제 5 / 5", { exact: true }).waitFor();
  assert.equal(await page.locator('input[type="radio"]:checked').count(), 0);
  assert.equal(await page.getByRole("status").count(), 0);
  await page.getByRole("radio").nth(0).check();
  const retriedResponse = page.waitForResponse(response => response.url().endsWith("/submit") && response.request().method() === "POST");
  await page.getByRole("button", { name: "답안 제출" }).click();
  const retried = await (await retriedResponse).json();
  assert.equal(retried.assessmentId, "quiz-q-5");
  assert.equal(retried.correct, 1); assert.notEqual(retried.attemptId, reviewAttempt.attemptId);
  await page.getByRole("status").filter({ hasText: "정답이에요" }).waitFor();
  assert.deepEqual(await page.evaluate(() => JSON.parse(localStorage.getItem("security-learning-state")).wrong), []);
  assert.deepEqual(await (await context.request.get(`${base}${root}/${reviewAttempt.attemptId}`)).json(), reviewResult);
  await page.screenshot({ path: fileURLToPath(new URL("targeted-retry-375.png", screenshots)), fullPage: true });
  // A client-side navigation to the default quiz clears the targeted question's result and selection.
  await page.locator('.mobile-nav a[href="/quiz"]').click();
  await page.getByText("문제 1 / 5", { exact: true }).waitFor();
  assert.equal(await page.getByRole("status").count(), 0);
  assert.equal(await page.locator('input[type="radio"]:checked').count(), 0);
  await page.goto(`${base}/wrong-answers`);
  await page.getByText("저장된 오답이 없습니다", { exact: true }).waitFor();
  console.log("PASS wrong-note targeted retry opens the matching question, server-grades a fresh attempt, clears the miss and preserves the earlier result");

  await page.goto(`${base}/`);
  const clearedWrong = page.locator(".stat-card").filter({ has: page.getByText("오답 개념", { exact: true }) });
  await clearedWrong.locator("strong").filter({ hasText: /^0\s*개$/ }).waitFor();
  assert.equal(await page.locator(".review-row").count(), 0);
  await page.getByText("아직 오답 개념이 없어요", { exact: true }).waitFor();
  await page.reload();
  await page.locator(".stat-card").filter({ has: page.getByText("오답 개념", { exact: true }) }).locator("strong").filter({ hasText: /^0\s*개$/ }).waitFor();
  const retainedReviewed = page.locator(".stat-card").filter({ has: page.getByText("복습 완료 개념", { exact: true }) }).locator("strong");
  await retainedReviewed.filter({ hasText: /^1\s*개$/ }).waitFor();
  assert.match(await retainedReviewed.innerText(), /^1\s*개$/);
  assert.match(await page.locator(".stat-card").filter({ has: page.getByText("제공 과정", { exact: true }) }).locator("strong").innerText(), /^7\s*개 과정$/);
  await page.screenshot({ path: fileURLToPath(new URL("dashboard-cleared-375.png", screenshots)), fullPage: true });
  console.log("PASS dashboard canonical local counts follow server results and correct retry, retain review flags and stay consistent after reload");


  for (const query of ["question=missing", "question=", "question=q-1&question=q-5", "question=%3Cscript%3E"]) {
    const response = await page.goto(`${base}/quiz?${query}`);
    assert.equal(response.status(), 200);
    await page.getByRole("alert").filter({ hasText: "요청한 합성 문항을 선택할 수 없습니다" }).waitFor();
    assert.equal(await page.getByRole("radio").count(), 0);
    assert.equal(await page.getByRole("button", { name: "답안 제출" }).count(), 0);
    assert.equal(await page.getByRole("link", { name: "처음 문항으로 이동" }).getAttribute("href"), "/quiz");
  }
  console.log("PASS unknown, empty, repeated and markup question selectors show a controlled recovery state without rendering a quiz");

  await page.goto(`${base}/exams/results/b93b2235-14b1-411e-bd72-ef4ec7106d09`); await page.getByRole("alert").filter({ hasText: "찾을 수 없습니다" }).waitFor();
  assert.equal(await page.getByRole("heading", { name: "연습을 마쳤어요" }).count(), 0);
  assert.deepEqual(pageErrors, []);
  console.log("PASS unavailable attempt fails explicitly with no fabricated result or browser errors");
} finally { await browser.close(); }
