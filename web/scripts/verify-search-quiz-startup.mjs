import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdtempSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';

function fixture(t, mode, failStartup = false) {
  const root = mkdtempSync(join(tmpdir(), 'search recovery startup '));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  const web = join(root, 'web'), scripts = join(web, 'scripts');
  mkdirSync(scripts, { recursive: true });
  for (const name of ['verify-search-quiz-recovery.mjs', 'body-lifecycle-source.mjs', 'next-cli-readiness.mjs', 'next-cli-ready-bridge.mjs']) {
    writeFileSync(join(scripts, name), readFileSync(new URL(name, import.meta.url)));
  }
  writeFileSync(join(web, 'package.json'), JSON.stringify({ private: true }));
  const git = (...args) => execFileSync('git', ['-c', 'user.name=Fixture', '-c', 'user.email=fixture@invalid.local', ...args], { cwd: root, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] }).trim();
  git('init', '-q'); git('add', '.'); git('commit', '-qm', 'fixture');
  const marker = join(root, 'initialized');
  const next = join(web, 'node_modules/next');
  mkdirSync(join(next, 'dist/bin'), { recursive: true });
  mkdirSync(join(next, 'dist/server/lib'), { recursive: true });
  writeFileSync(join(next, 'package.json'), JSON.stringify({ exports: { './dist/bin/next': './dist/bin/next.cjs' } }));
  const worker = join(next, 'dist/server/lib/start-server.js');
  writeFileSync(worker, `setTimeout(()=>{require('node:fs').writeFileSync(${JSON.stringify(marker)},'initialized');process.send({nextServerReady:true,port:process.env.SECURITYLEARNING_NEXT_READY_PORT,distDir:'.next/dev'});},200);setInterval(()=>{},1000);`);
  const body = failStartup
    ? `console.log('Ready in 1ms');setTimeout(()=>process.exit(2),50);`
    : mode === 'development'
      ? `console.log('Ready in 1ms');const worker=require('node:child_process').fork(${JSON.stringify(worker)});process.on('SIGTERM',()=>{worker.kill();process.exit(0);});setInterval(()=>{},1000);`
      : `require('node:fs').writeFileSync(${JSON.stringify(marker)},'initialized');console.log('Ready in 1ms');setInterval(()=>{},1000);`;
  writeFileSync(join(next, 'dist/bin/next.cjs'), body);
  const playwright = join(web, 'node_modules/@playwright/test');
  mkdirSync(playwright, { recursive: true });
  writeFileSync(join(playwright, 'package.json'), JSON.stringify({ main: './index.cjs' }));
  // Stop at the browser boundary; no browser assertion or product response is faked.
  writeFileSync(join(playwright, 'index.cjs'), `exports.chromium={launch:async()=>{if(!require('node:fs').existsSync(${JSON.stringify(marker)}))throw new Error('EARLY_BROWSER_START');throw new Error('SYNTHETIC_BROWSER_STOP');}};`);
  return { root, web, git, marker };
}

function run(f, mode) {
  const env = { ...process.env, BROWSER_MODE: mode, SOURCE_HEAD: 'a'.repeat(40), GITHUB_RUN_ID: '123', GITHUB_RUN_ATTEMPT: '2' };
  delete env.WEB_DIR;
  const execution = spawnSync(process.execPath, [join(f.web, 'scripts/verify-search-quiz-recovery.mjs')], { cwd: f.web, env, encoding: 'utf8', timeout: 10_000 });
  assert.equal(execution.error, undefined);
  assert.equal(execution.status, 1, execution.stdout + execution.stderr);
  return { report: JSON.parse(readFileSync(join(f.web, 'test-results/search-quiz-recovery-browser', mode, 'results.json'), 'utf8')), log: readFileSync(join(f.web, 'test-results/search-quiz-recovery-browser', mode, 'server.log'), 'utf8') };
}

function provenance(f, report) {
  assert.equal(report.passed, false);
  assert.deepEqual(report.checks, []);
  assert.equal(report.sourceHead, 'a'.repeat(40));
  assert.equal(report.checkedOutCommit, f.git('rev-parse', 'HEAD'));
  assert.equal(report.checkoutHead, report.checkedOutCommit);
  assert.equal(report.checkoutTree, f.git('rev-parse', 'HEAD^{tree}'));
  assert.equal(report.runId, '123'); assert.equal(report.runAttempt, '2');
  assert.equal(report.trackedWebChanges, '');
  assert.equal(Object.keys(report.sourceSha256).length, 5);
  for (const [path, digest] of Object.entries(report.sourceSha256)) {
    assert.equal(digest, createHash('sha256').update(readFileSync(join(f.web, path))).digest('hex'));
  }
}

for (const mode of ['production', 'development']) {
  test(`standalone search ${mode}: browser boundary follows readiness and retains source on failure`, t => {
    const f = fixture(t, mode);
    const { report, log } = run(f, mode);
    provenance(f, report);
    assert.match(log, /Ready in 1ms/);
    assert.match(report.error, /SYNTHETIC_BROWSER_STOP/);
    assert.doesNotMatch(report.error, /EARLY_BROWSER_START/);
    assert.equal(report.phase, 'browser-checks');
    if (mode === 'development') {
      assert.equal(report.startupReadiness.channel, 'owned-cli-ipc');
      assert.equal(report.startupReadiness.distDir, '.next/dev');
      assert.ok(report.startupReadiness.cliPid > 0 && report.startupReadiness.workerPid > 0);
      assert.ok(report.startupReadiness.port > 0);
    } else assert.equal(report.startupReadiness, null);
  });
}

test('standalone Development early banner then CLI exit fails before launching a browser', t => {
  const f = fixture(t, 'development', true);
  const { report, log } = run(f, 'development');
  provenance(f, report);
  assert.match(log, /Ready in 1ms/);
  assert.equal(report.phase, 'server-startup');
  assert.equal(report.startupReadiness, undefined);
  assert.doesNotMatch(report.error, /SYNTHETIC_BROWSER_STOP|EARLY_BROWSER_START/);
});
