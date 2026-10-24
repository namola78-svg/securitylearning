// Actual Playwright + owned Next runner. Inject only a route.fetch exception,
// never a passing product response or an alternative application assertion.
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdtemp, mkdir, readFile, writeFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { setTimeout as delay } from 'node:timers/promises';
import { collectBodyLifecycleSource } from './body-lifecycle-source.mjs';

const web = fileURLToPath(new URL('../', import.meta.url));
const mode = process.env.BROWSER_MODE ?? 'production';
assert.ok(['production', 'development'].includes(mode));
assert.equal(process.argv.length, 2, 'no reduced or alternate fault selections');
const output = new URL(`../test-results/search-quiz-route-failure-browser/${mode}/`, import.meta.url);
const normal = new URL(`../test-results/search-quiz-recovery-browser/${mode}/`, import.meta.url);
await mkdir(output, { recursive: true });
const report = { mode, passed: false, phase: 'source', scope: 'real loopback browser; injected route.fetch rejection', source: null };
const digest = raw => createHash('sha256').update(raw).digest('hex');
async function normalDigests() {
  const result = {};
  for (const name of ['results.json', 'server.log']) {
    try { result[name] = digest(await readFile(new URL(name, normal))); }
    catch (error) { if (error.code !== 'ENOENT') throw error; result[name] = null; }
  }
  return result;
}
let directory, child, timer, stdout = '', stderr = '', markers = [], before;
const alive = pid => { try { process.kill(pid, 0); return true; } catch (error) { if (error.code === 'ESRCH') return false; throw error; } };
try {
  report.source = await collectBodyLifecycleSource(web);
  before = await normalDigests();
  directory = await mkdtemp(join(tmpdir(), 'search-route-failure-'));
  const marker = join(directory, 'events.jsonl'), preload = join(directory, 'inject.mjs');
  await writeFile(preload, `
import {createRequire,syncBuiltinESMExports} from 'node:module';
import {appendFileSync} from 'node:fs';
const require=createRequire(${JSON.stringify(join(web, 'package.json'))});
const record=value=>appendFileSync(${JSON.stringify(marker)},JSON.stringify(value)+'\\n');
const cp=require('node:child_process'),spawn=cp.spawn;
cp.spawn=function(command,args,options){const child=spawn.call(this,command,args,options);if(args?.[0]?.includes('/next/dist/bin/next'))record({event:'cli',pid:child.pid,port:Number(args[args.indexOf('--port')+1])});return child;};
syncBuiltinESMExports();
const {chromium}=require('@playwright/test'),launch=chromium.launch.bind(chromium);let serial=0,injected=false;
chromium.launch=async(...args)=>{const browser=await launch(...args),id=++serial;record({event:'launch',id});const close=browser.close.bind(browser);browser.close=async(...a)=>{const value=await close(...a);record({event:'close',id});return value;};const context=browser.newContext.bind(browser);browser.newContext=async(...a)=>{const c=await context(...a),newPage=c.newPage.bind(c);c.newPage=async(...b)=>{const page=await newPage(...b),route=page.route.bind(page);page.route=(pattern,handler,...rest)=>route(pattern,(r,request)=>handler(new Proxy(r,{get(target,key){if(key==='fetch')return async(...params)=>{if(!injected){injected=true;record({event:'injected'});throw Object.assign(new Error('SYNTHETIC_ROUTE_FETCH_PRIVATE_SENTINEL'),{code:'ECONNRESET'});}return target.fetch(...params);};const value=Reflect.get(target,key,target);return typeof value==='function'?value.bind(target):value;}}),request),...rest);return page;};return c;};return browser;};
`, 'utf8');
  report.phase = 'runner';
  child = spawn(process.execPath, ['--import', preload, join(web, 'scripts/verify-search-quiz-recovery.mjs')], {
    cwd: web, env: { ...process.env, BROWSER_MODE: mode, SEARCH_RECOVERY_FAULT_EVIDENCE: '1' }, stdio: ['ignore', 'pipe', 'pipe'],
  });
  child.stdout.on('data', data => { stdout += data; }); child.stderr.on('data', data => { stderr += data; });
  timer = setTimeout(() => { report.timedOut = true; child.kill('SIGKILL'); }, 180_000);
  const exit = await new Promise((resolve, reject) => { child.once('error', reject); child.once('close', (code, signal) => resolve({ code, signal })); });
  clearTimeout(timer); report.childExit = exit;
  markers = (await readFile(marker, 'utf8')).trim().split('\n').filter(Boolean).map(line => JSON.parse(line));
  report.phase = 'verification';
  assert.equal(exit.code, 1); assert.equal(exit.signal, null); assert.equal(report.timedOut, undefined);
  const failed = JSON.parse(await readFile(new URL('runner/results.json', output), 'utf8'));
  assert.equal(failed.passed, false); assert.equal(failed.phase, 'browser-checks');
  assert.deepEqual(failed.routeFailure, { errorName: 'Error', code: 'ECONNRESET' });
  assert.match(failed.error, /SearchRecoveryRouteError/); assert.doesNotMatch(failed.error, /PRIVATE_SENTINEL|cookie:/);
  assert.doesNotMatch(stdout + stderr, /PRIVATE_SENTINEL|cookie:/, 'raw route exception details must not leak');
  assert.equal(failed.checks.length, 1, 'only the preceding real capacity group completed');
  assert.equal(failed.sourceHead, report.source.sourceHead); assert.equal(failed.checkoutHead, report.source.checkoutHead);
  assert.equal(failed.checkoutTree, report.source.checkoutTree); assert.equal(failed.runId, report.source.runId); assert.equal(failed.runAttempt, report.source.runAttempt);
  assert.deepEqual(failed.sourceSha256, report.source.sourceSha256); assert.equal(failed.trackedWebChanges, '');
  assert.ok((await readFile(new URL('runner/server.log', output), 'utf8')).length > 0);
  assert.equal(markers.filter(x => x.event === 'injected').length, 1);
  const launched = markers.filter(x => x.event === 'launch').map(x => x.id).sort();
  const closed = markers.filter(x => x.event === 'close').map(x => x.id).sort();
  assert.equal(launched.length, 2); assert.deepEqual(closed, launched, 'both owned browsers closed');
  const cli = markers.find(x => x.event === 'cli'); assert.ok(cli?.pid > 0);
  assert.deepEqual(failed.ownedServer, { cliPid: cli.pid, port: cli.port }, 'report must belong to this invocation, not a stale artifact');
  assert.equal(alive(cli.pid), false, 'owned CLI stopped before report verification');
  if (mode === 'development') assert.equal(failed.startupReadiness.channel, 'owned-cli-ipc');
  assert.deepEqual(await normalDigests(), before, 'normal success/failure artifacts remain untouched');
  report.observedFailure = failed.routeFailure; report.completedGroups = failed.checks.length;
  report.browserVersion = failed.browserVersion; report.ownedBrowsersClosed = closed.length; report.ownedCLIStopped = true;
  report.normalArtifactsUnchanged = true; report.passed = true; report.phase = 'complete';
} catch (error) {
  report.error = error.stack; process.exitCode = 1;
} finally {
  clearTimeout(timer);
  if (directory) {
    try { markers = (await readFile(join(directory, 'events.jsonl'), 'utf8')).trim().split('\n').filter(Boolean).map(line => JSON.parse(line)); } catch { /* Retain the primary failure. */ }
    for (const entry of markers.filter(x => x.event === 'cli')) {
      if (alive(entry.pid)) {
        report.controllerFallbackCleanup = true; report.passed = false; process.exitCode = 1; process.kill(entry.pid, 'SIGTERM');
        const deadline = Date.now() + 10_000; while (alive(entry.pid) && Date.now() < deadline) await delay(50);
        if (alive(entry.pid)) process.kill(entry.pid, 'SIGKILL');
      }
    }
    await rm(directory, { recursive: true, force: true });
  }
  await writeFile(new URL('child.stdout.log', output), stdout);
  await writeFile(new URL('child.stderr.log', output), stderr);
  await writeFile(new URL('results.json', output), JSON.stringify(report, null, 2) + '\n');
  console.log(JSON.stringify(report, null, 2));
}
