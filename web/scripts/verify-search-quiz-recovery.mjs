// Standalone loopback audit. Uses installed dependencies; never installs, publishes or changes a DB.
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { createRequire } from 'node:module';
import { createServer } from 'node:net';
import { once } from 'node:events';
import { mkdir, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { collectBodyLifecycleSource } from './body-lifecycle-source.mjs';
import { developmentCliEnvironment, observeNextCliReadiness } from './next-cli-readiness.mjs';
import { createRouteFailureGuard } from './search-recovery-route-guard.mjs';
import { withRequestScenario } from '../../diagnostics/http-transport.mjs';
const web = process.env.WEB_DIR ?? fileURLToPath(new URL('../', import.meta.url));
if (process.env.CI) assert.equal(process.env.WEB_DIR, undefined, 'CI checks its own checkout');
const require = createRequire(`${web}/package.json`);
const { chromium, expect } = require('@playwright/test');
const mode = process.env.BROWSER_MODE ?? 'production';
assert.ok(['production', 'development'].includes(mode));
assert.ok([undefined, '1'].includes(process.env.SEARCH_RECOVERY_FAULT_EVIDENCE), 'unknown fault evidence selection');
const output = new URL(process.env.SEARCH_RECOVERY_FAULT_EVIDENCE === '1'
  ? `../test-results/search-quiz-route-failure-browser/${mode}/runner/`
  : `../test-results/search-quiz-recovery-browser/${mode}/`, import.meta.url);
await mkdir(output, { recursive: true });
const report = { checkedOutCommit: null, sourceHead: process.env.SOURCE_HEAD ?? null, baselinePr10: '3a6fe75542157f4c41c56ebcf0bbac2fec3dd550', recoveryPr8: '1109bc403b31d40f973248de233f59b31d032497', mode, scope: 'isolated synthetic loopback; fault interception labelled per check', passed: false, phase: 'source', checks: [] };
const root = '/api/demo/assessments/attempts';
const search = `/search?${new URLSearchParams({ q: '비밀번호', course: 'security-engineer' })}`;
let log = '', browser, child, base, serverError;
const routeGuard = createRouteFailureGuard();
async function freshBrowser() {
  if(browser) await browser.close();
  const args = ['--no-zygote','--disable-gpu'];
  if (process.env.LOCAL_CHROMIUM_SINGLE_PROCESS === '1') {
    assert.ok(!process.env.CI, 'single-process fallback is local only');
    args.push('--single-process','--use-gl=angle','--use-angle=swiftshader','--ignore-gpu-blocklist');
  }
  browser=await chromium.launch({headless:true,args,...(process.env.CHROME_PATH ? { executablePath:process.env.CHROME_PATH } : {})});
}
async function form(page) {
  await expect(page.getByRole('searchbox', {name:'검색어'})).toHaveValue('비밀번호');
  await expect(page.getByLabel('과정', {exact:true})).toHaveValue('security-engineer');
}
async function returnLink(page) {
  await expect(page.getByRole('link', {name:'검색 결과로 돌아가기',exact:true})).toHaveAttribute('href',search);
}
async function gotoQuiz(page) {
  await page.goto(base+search);
  await page.getByRole('link',{name:'식별과 인증',exact:true}).click();
  await page.getByRole('link',{name:'합성 퀴즈 풀기',exact:true}).click();
  await expect(page.locator('.quiz-panel')).toHaveAttribute('data-canonical-question','question:demo.q-2');
}
async function post(context,path,body,scenario=null) {
  const send=()=>context.request.post(base+root+path,{data:body,headers:{origin:base}});
  return scenario ? withRequestScenario(scenario,send) : send();
}
try {
  Object.assign(report, await collectBodyLifecycleSource(web));
  report.checkedOutCommit = report.checkoutHead; // Preserve the existing report field.
  if (process.env.CI) assert.ok(/^[a-f0-9]{40}$/.test(process.env.SOURCE_HEAD ?? ''), 'CI source identity required');
  report.phase = 'server-startup';
  const probe = createServer(); probe.listen(0, '127.0.0.1'); await once(probe, 'listening'); const port = probe.address().port;
  await new Promise(resolve => probe.close(resolve));
  base = `http://localhost:${port}`;
  const nextBin = require.resolve('next/dist/bin/next');
  const baseEnv = { ...process.env, NODE_ENV:mode, NEXT_TELEMETRY_DISABLED:'1' };
  child = spawn(process.execPath, [nextBin, ...(mode === 'development' ? ['dev','--webpack'] : ['start']), '--hostname','127.0.0.1','--port',String(port)], {
    cwd: web, env: mode === 'development' ? developmentCliEnvironment(nextBin, port, baseEnv) : baseEnv,
    stdio:['ignore','pipe','pipe', ...(mode === 'development' ? ['ipc'] : [])],
  });
  report.ownedServer = { cliPid: child.pid, port };
  const readiness = observeNextCliReadiness(child, mode, port);
  child.on('error', error=>{ serverError=error; });
  child.stdout.on('data', x=>{ log+=x; }); child.stderr.on('data', x=>{ log+=x; });
  const deadline=Date.now()+90000;
  while(!readiness.isReady(log)) { if(serverError) throw serverError; assert.equal(child.exitCode,null,log); assert.equal(child.signalCode,null,log); assert.ok(Date.now()<deadline,'startup deadline'); await new Promise(r=>setTimeout(r,100)); }
  report.startupReadiness = readiness.snapshot();
  report.phase = 'browser-checks';
  await routeGuard.run(async () => {
  await freshBrowser();
  report.browserVersion=browser.version();
  const errors=[];
  // Real group exhaustion: browser-owned API cookies, sixteen stored attempts, actual 503.
  {
    const context=await browser.newContext({locale:'ko-KR',viewport:{width:375,height:900}}), page=await context.newPage();
    page.on('pageerror', e=>errors.push(e.message)); let creates=0,submits=0;
    page.on('request',r=>{ if(r.method()==='POST'&&r.url()===base+root) creates++; if(r.method()==='POST'&&r.url().endsWith('/submit')) submits++; });
    let first;
    for(let i=0;i<16;i++){const r=await post(context,'',{assessmentId:'quiz-q-2'},'capacity-fill');assert.equal(r.status(),201); const a=await r.json();if(!first)first=a;}
    await gotoQuiz(page);assert.equal(creates,0);assert.equal(submits,0);
    const radio=page.getByRole('radio',{name:/식별/});await radio.check();
    const response=page.waitForResponse(r=>r.url()===base+root&&r.request().method()==='POST');
    await page.getByRole('button',{name:'답안 제출',exact:true}).click();const rejected=await response;
    assert.equal(rejected.status(),503);
    // The client deliberately aborts unread error bodies; inspect an independent API response instead.
    const overflow=await post(context,'',{assessmentId:'quiz-q-2'},'capacity-overflow');assert.equal(overflow.status(),503);assert.equal((await overflow.json()).error,'DEMO_CAPACITY_REACHED');
    await expect(page.locator('p[role="alert"]')).toBeVisible();await expect(radio).toBeChecked();await returnLink(page);
    assert.equal(creates,1);assert.equal(submits,0);assert.equal(await page.evaluate(()=>localStorage.getItem('security-learning-state')),null);
    const unchanged=await context.request.get(`${base}${root}/${first.attemptId}`);assert.equal(unchanged.status(),200);assert.deepEqual(await unchanged.json(),first);
    await page.getByRole('link',{name:'검색 결과로 돌아가기',exact:true}).click();await form(page);
    report.checks.push({name:'real per-group capacity failure and search recovery',passed:true,capacity:16,status:503,quizCreates:creates,quizSubmits:submits,existingAttemptUnchanged:true});/* Close all isolated contexts with the owned browser in finally (single-process Chromium). */
  }
  // Real server conflict: intercept seeds a competing immutable result, then original POST gets 409.
  {
    await freshBrowser();
    const context=await browser.newContext({locale:'ko-KR'}),page=await context.newPage();page.on('pageerror',e=>errors.push(e.message));
    let posts=0,gets=0;
    page.on('request',r=>{if(r.url().includes(root)){if(r.method()==='POST')posts++;else gets++;}});
    await page.route(`**${root}/*/submit`,routeGuard.wrap(async route=>{const body=route.request().postDataJSON();body.answers[0].choice=2;const seed=await route.fetch({postData:JSON.stringify(body)});assert.equal(seed.status(),200);await route.continue();}));
    await gotoQuiz(page);await page.getByRole('radio',{name:/식별/}).check();await page.getByRole('button',{name:'답안 제출',exact:true}).click();
    await expect(page.locator('p[role="alert"]')).toContainText('이미 제출');assert.equal(posts,2);assert.equal(gets,0);
    const recovery=page.getByRole('link',{name:'제출 결과 다시 확인'});const target=new URL(await recovery.getAttribute('href'),base);assert.equal(target.searchParams.get('search'),search);
    await recovery.click();await expect(page.getByRole('heading',{name:'연습을 마쳤어요'})).toBeVisible();await returnLink(page);
    await expect(page.getByText(/선택한 답/).first()).toContainText('선택한 답');
    await page.getByRole('link',{name:'관련 개념 보기',exact:true}).click();await returnLink(page);
    await page.getByRole('link',{name:'검색 결과로 돌아가기',exact:true}).click();await form(page);
    report.checks.push({name:'real 409 competing submission; explicit owned result recovery',passed:true,pagePostCountBeforeRecovery:posts,automaticGetBeforeRecovery:0});/* Close all isolated contexts with the owned browser in finally (single-process Chromium). */
  }
  // Fault-injected lost response after real commit. One owned GET recovers; no mutation retry.
  {
    await freshBrowser();
    const context=await browser.newContext({locale:'ko-KR'}),page=await context.newPage();page.on('pageerror',e=>errors.push(e.message));let posts=0,gets=0;
    page.on('request',r=>{if(r.url().includes(root)){if(r.method()==='POST')posts++;else gets++;}});
    await page.route(`**${root}/*/submit`,routeGuard.wrap(async route=>{const committed=await route.fetch();assert.equal(committed.status(),200);await route.fulfill({status:503,json:{error:'AUDIT_LOST_COMMIT_RESPONSE'}});}));
    await gotoQuiz(page);await page.getByRole('radio',{name:/식별/}).check();await page.getByRole('button',{name:'답안 제출',exact:true}).click();
    await expect(page.locator('.quiz-panel').getByRole('status')).toContainText('정답이에요');assert.equal(posts,2);assert.equal(gets,1);await returnLink(page);
    assert.equal(await page.evaluate(()=>JSON.parse(localStorage.getItem('security-learning-state')).demoHistory.length),1);
    await page.getByRole('link',{name:'제출 결과 보기'}).click();await expect(page.getByRole('heading',{name:'연습을 마쳤어요'})).toBeVisible();await page.reload();await expect(page.getByRole('heading',{name:'연습을 마쳤어요'})).toBeVisible();await returnLink(page);
    const url=page.url();let held,release;let intercept=true;
    await page.route(`**${root}/*`,routeGuard.wrap(async route=>{if(route.request().method()!=='GET')return route.continue();if(intercept){return route.fulfill({status:503,json:{error:'AUDIT_READ_FAILURE'}});}held=route;await new Promise(r=>{release=r;});await route.continue();}));
    await page.goto(url);await expect(page.locator('p[role="alert"]')).toBeVisible();await returnLink(page);
    intercept=false;await page.getByRole('button',{name:'다시 조회'}).click();await expect(page.getByRole('status')).toContainText('서버의 제출 결과');await returnLink(page);
    const end=Date.now()+5000;while(!held){assert.ok(Date.now()<end);await new Promise(r=>setTimeout(r,10));}release();
    await expect(page.getByRole('heading',{name:'연습을 마쳤어요'})).toBeVisible();await returnLink(page);assert.equal(posts,2);
    await page.getByRole('link',{name:'새 시도로 다시 풀기'}).click();assert.equal(new URL(page.url()).searchParams.get('search'),search);await returnLink(page);
    await page.getByRole('link',{name:'검색 결과로 돌아가기',exact:true}).click();await form(page);
    report.checks.push({name:'injected lost response after real commit plus failed/pending result GET recovery',passed:true,pagePostCount:posts,automaticRecoveryGet:1,searchSurvivesReloadAndRetry:true});/* Close all isolated contexts with the owned browser in finally (single-process Chromium). */
  }
  // Real new capacity notice -> history -> owned result -> same search filters.
  {
    await freshBrowser();
    const context=await browser.newContext({locale:'ko-KR',viewport:{width:375,height:900}}),page=await context.newPage();page.on('pageerror',e=>errors.push(e.message));let posts=0;
    page.on('request',r=>{if(r.method()==='POST'&&r.url().includes(root))posts++;});
    await gotoQuiz(page);await page.getByRole('radio',{name:/식별/}).check();await page.getByRole('button',{name:'답안 제출',exact:true}).click();
    await expect(page.locator('.quiz-panel').getByRole('status')).toContainText('정답이에요');
    const resultLink=new URL(await page.getByRole('link',{name:'제출 결과 보기'}).getAttribute('href'),base);
    const attemptId=resultLink.pathname.split('/').at(-1);
    const beforeResponse=await context.request.get(`${base}${root}/${attemptId}`);assert.equal(beforeResponse.status(),200);const before=await beforeResponse.json();
    for(let i=0;i<15;i++){const r=await post(context,'',{assessmentId:'quiz-q-2'},'capacity-fill');assert.equal(r.status(),201);}
    await gotoQuiz(page);await page.getByRole('radio',{name:/식별/}).check();await page.getByRole('button',{name:'답안 제출',exact:true}).click();
    await expect(page.locator('p[role="alert"]')).toContainText('한도에 도달');
    const recent=page.getByRole('link',{name:'최근 제출 기록 보기',exact:true});
    const href=new URL(await recent.getAttribute('href'),base);assert.equal(href.pathname,'/exams');assert.equal(href.searchParams.get('search'),search);assert.equal(href.hash,'#demo-history-title');
    await recent.focus();await page.keyboard.press('Enter');await returnLink(page);
    await expect(page.getByRole('heading',{name:'최근 제출 기록',exact:true})).toBeFocused();
    await page.getByRole('link',{name:/서버 결과 다시 확인/}).click();
    await expect(page.getByRole('heading',{name:'연습을 마쳤어요'})).toBeVisible();await returnLink(page);
    await page.getByRole('link',{name:'새 데모 시작',exact:true}).click();await returnLink(page);
    const afterResponse=await context.request.get(`${base}${root}/${attemptId}`);assert.equal(afterResponse.status(),200);assert.deepEqual(await afterResponse.json(),before);
    assert.equal(posts,3);assert.equal(await page.evaluate(()=>JSON.parse(localStorage.getItem('security-learning-state')).demoHistory.length),1);
    await page.getByRole('link',{name:'검색 결과로 돌아가기',exact:true}).click();await form(page);
    report.checks.push({name:'real capacity notice history recovery preserves search, keyboard focus and immutable owned result',passed:true,pagePosts:posts,historyEntries:1});
  }
  // Integrated PR10 exam confirmation/review with search return and actual immutable server submission.
  {
    await freshBrowser();
    const context=await browser.newContext({locale:'ko-KR'}),page=await context.newPage();
    page.on('pageerror',e=>errors.push(e.message));
    const mutations=[];
    page.on('request',r=>{if(r.method()==='POST'&&r.url().includes(root))mutations.push({url:r.url(),body:r.postDataJSON()});});
    await page.goto(`${base}/exams?search=${encodeURIComponent(search)}`);await returnLink(page);
    await page.getByRole('button',{name:/보안 기초 점검/}).click();
    await page.getByRole('button',{name:'데모 시작',exact:true}).click();
    await expect(page.getByText('문제 1 / 5',{exact:true})).toBeVisible();
    await page.getByRole('radio').first().check();
    await page.getByRole('button',{name:'나중에 검토',exact:true}).click();
    const draft=await page.evaluate(()=>({id:sessionStorage.getItem('securitylearning-demo-active-v1'),answers:Object.fromEntries(Object.entries(sessionStorage).filter(([k])=>k.includes('answers-v1')||k.includes('marks-v1')))}));
    await page.getByRole('button',{name:'시험 제출',exact:true}).click();
    await page.getByRole('button',{name:'미응답 문항 확인',exact:true}).click();
    await expect(page.getByText('문제 2 / 5',{exact:true})).toBeVisible();
    await expect(page.locator('.question-title')).toBeFocused();
    await page.getByRole('button',{name:'시험 제출',exact:true}).click();
    await page.getByRole('button',{name:'검토 표시 문항 확인',exact:true}).click();
    await expect(page.getByText('문제 1 / 5',{exact:true})).toBeVisible();
    assert.deepEqual(await page.evaluate(()=>Object.fromEntries(Object.entries(sessionStorage).filter(([k])=>k.includes('answers-v1')||k.includes('marks-v1')))),draft.answers);
    assert.equal(mutations.length,1); // Creating the attempt is the only mutation before confirmation.
    await page.getByRole('button',{name:'시험 제출',exact:true}).click();
    await page.getByRole('button',{name:'제출하고 결과 보기',exact:true}).click();
    await expect(page.getByRole('heading',{name:'연습을 마쳤어요'})).toBeVisible();await returnLink(page);
    assert.equal(new URL(page.url()).searchParams.get('search'),search);
    assert.equal(mutations.length,2);
    assert.deepEqual(mutations[1].body.answers.map(x=>x.choice),[0,null,null,null,null]);
    const submitted=await context.request.get(`${base}${root}/${draft.id}`);assert.equal(submitted.status(),200);const result=await submitted.json();
    assert.equal(result.status,'submitted');assert.equal(result.total,5);
    await page.reload();await expect(page.getByRole('heading',{name:'연습을 마쳤어요'})).toBeVisible();await returnLink(page);
    await page.getByRole('link',{name:'관련 개념 보기',exact:true}).click();
    await page.waitForURL(url=>url.pathname.startsWith('/concepts/'));await returnLink(page);
    await page.goBack();await expect(page.getByRole('heading',{name:'연습을 마쳤어요'})).toBeVisible();await returnLink(page);
    await page.goForward();await page.waitForURL(url=>url.pathname.startsWith('/concepts/'));await returnLink(page);
    await page.getByRole('link',{name:'검색 결과로 돌아가기',exact:true}).click();await form(page);
    await page.goBack();await returnLink(page);await page.goForward();await form(page);
    assert.equal(mutations.length,2);
    assert.deepEqual(await (await context.request.get(`${base}${root}/${draft.id}`)).json(),result);
    report.checks.push({name:'PR10 exam confirmation review, exact manual submission, result reload and browser Back/Forward preserve search',passed:true,posts:2,immutableResult:true});
  }
  // PR10 URL-backed card navigation remains usable alongside search/exam recovery.
  {
    await freshBrowser();
    const context=await browser.newContext({locale:'ko-KR',viewport:{width:320,height:900}}),page=await context.newPage();
    page.on('pageerror',e=>errors.push(e.message));let posts=0;
    page.on('request',r=>{if(r.method()==='POST'&&r.url().includes(root))posts++;});
    await page.goto(`${base}/flashcards?q=${encodeURIComponent('무엇')}&card=fc-1`);
    await expect(page.locator('#flashcard-position')).toHaveText('카드 1 / 4');
    await page.getByRole('button',{name:'플래시카드 뒤집기',exact:true}).click();
    await expect(page.getByRole('button',{name:'플래시카드 뒤집기',exact:true})).toHaveAttribute('aria-pressed','true');
    await page.getByRole('button',{name:'다음 카드',exact:true}).click();
    await expect(page.locator('#flashcard-position')).toHaveText('카드 2 / 4');
    await expect(page.getByRole('button',{name:'플래시카드 뒤집기',exact:true})).toHaveAttribute('aria-pressed','false');
    await page.goBack();await expect(page.locator('#flashcard-position')).toHaveText('카드 1 / 4');
    await page.goForward();await expect(page.locator('#flashcard-position')).toHaveText('카드 2 / 4');
    await page.reload();await expect(page.locator('#flashcard-position')).toHaveText('카드 2 / 4');
    assert.equal(new URL(page.url()).searchParams.get('q'),'무엇');
    assert.equal(new URL(page.url()).searchParams.get('card'),'fc-2');
    assert.equal(posts,0);assert.equal(await page.evaluate(()=>localStorage.getItem('security-learning-state')),null);
    report.checks.push({name:'PR10 flashcard flip, next, Back/Forward and reload retain card/search without assessment or learning-state mutations',passed:true,posts:0});
  }
  routeGuard.throwIfFailed();
  assert.deepEqual(errors,[]);report.pageErrors=errors;report.passed=true;report.phase='complete';
  });
} catch(error){report.error=error.stack;process.exitCode=1;console.error(error.stack);}
finally {
  const failFinalization = (field, resource, error) => {
    report.passed = false; process.exitCode = 1;
    (report[field] ??= []).push({ resource, errorName: error?.name ?? 'Error', code: error?.code ?? null });
    report.error ??= `Search recovery ${resource} failed`;
    console.error(`Search recovery ${resource} failed`);
  };
  try { if(browser) await browser.close(); } catch(error) { failFinalization('cleanupErrors', 'browser', error); }
  try {
    if(child && child.exitCode===null && child.signalCode===null && !serverError){const stopped=once(child,'exit');child.kill('SIGTERM');const kill=setTimeout(()=>child.kill('SIGKILL'),10000);try{await stopped;}finally{clearTimeout(kill);}}
  } catch(error) { failFinalization('cleanupErrors', 'owned-cli', error); }
  report.routeFailure = routeGuard.snapshot();
  // A callback may reject while an otherwise successful run is closing.
  try { routeGuard.throwIfFailed(); } catch(error) { report.passed = false; process.exitCode = 1; report.error ??= error.stack; }
  // A failed log write must still allow JSON persistence and CLI cleanup.
  try { await writeFile(new URL('server.log',output),log); } catch(error) { failFinalization('persistenceErrors', 'server-log', error); }
  try { await writeFile(new URL('results.json',output),JSON.stringify(report,null,2)); } catch(error) { failFinalization('persistenceErrors', 'results-json', error); }
  console.log(JSON.stringify(report,null,2));
}
