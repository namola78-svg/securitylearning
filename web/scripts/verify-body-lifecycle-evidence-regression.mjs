import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import { mkdtempSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { collectBodyLifecycleSource } from "./body-lifecycle-source.mjs";
import { verifyBodyLifecycleEvidence } from "./verify-body-lifecycle-evidence.mjs";

const files = ["after-wire.json", "cli-production-wire.json", "cli-development-wire.json"];
function fixture(t) {
  const root = mkdtempSync(join(tmpdir(), "body evidence ")), web = join(root, "web");
  t.after(() => rmSync(root, { recursive: true, force: true })); mkdirSync(web);
  const git = (...args) => execFileSync("git", ["-c", "core.autocrlf=false", "-c", "user.name=Fixture", "-c", "user.email=fixture@invalid.local", ...args], { cwd: root, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] }).trim();
  git("init", "-q");
  writeFileSync(join(web, "binary source with space.bin"), Buffer.from([0, 255, 13, 10, 32]));
  writeFileSync(join(root, "outside-web.txt"), "outside the stated scope\n");
  const commit = () => { git("add", "."); git("commit", "-qm", "fixture"); };
  commit();
  const env = { SOURCE_HEAD: "a".repeat(40), GITHUB_ACTIONS: "true", GITHUB_SHA: git("rev-parse", "HEAD"), GITHUB_RUN_ID: "123", GITHUB_RUN_ATTEMPT: "2" };
  const dir = join(web, "test-results/lifecycle-review"); mkdirSync(dir, { recursive: true });
  const path = file => join(dir, file);
  async function reports() {
    const source = await collectBodyLifecycleSource(web, env);
    for (const file of files) writeFileSync(path(file), JSON.stringify({ ...source, entry: file === files[0] ? "custom" : "next-cli", mode: file === files[2] ? "development" : "production", baseline: false, status: "PASS" }) + "\n");
  }
  function change(edit, file = files[0]) {
    const report = JSON.parse(readFileSync(path(file), "utf8")); edit(report); writeFileSync(path(file), JSON.stringify(report) + "\n");
  }
  return { root, web, git, commit, env, path, reports, change };
}

test("independently validates the producer against committed binary/CRLF bytes and a distinct requested HEAD", async t => {
  const f = fixture(t); await f.reports();
  writeFileSync(join(f.web, "untracked-output.json"), "excluded");
  const result = await verifyBodyLifecycleEvidence(f.web, f.env);
  assert.equal(result.status, "PASS"); assert.equal(result.matchedHashClaims, 3);
  assert.equal(result.expected.checkoutHead, f.env.GITHUB_SHA);
  assert.notEqual(result.expected.checkoutHead, result.expected.sourceHead);
  assert.equal(result.expected.sourceFileCount, 1);
  assert.ok(result.reports.every(r => r.status === "PASS" && /^[a-f0-9]{64}$/.test(r.reportSha256)));
});

const corruptions = [
  ["wrong requested HEAD", r => { r.sourceHead = "b".repeat(40); }],
  ["wrong checkout HEAD", r => { r.checkoutHead = "b".repeat(40); }],
  ["wrong checkout tree", r => { r.checkoutTree = "b".repeat(40); }],
  ["wrong run ID", r => { r.runId = "456"; }],
  ["wrong run attempt", r => { r.runAttempt = "1"; }],
  ["numeric run ID", r => { r.runId = 123; }],
  ["missing identity", r => { delete r.checkoutTree; }],
  ["missing local run field", r => { delete r.runAttempt; }],
  ["wrong manifest scope", r => { r.manifestScope = "all files"; }],
  ["reported dirty worktree", r => { r.trackedWebChanges = " M source"; }],
  ["failed producer", r => { r.status = "FAIL"; }],
  ["wrong probe entry", r => { r.entry = "next-cli"; }],
  ["wrong probe mode", r => { r.mode = "development"; }],
  ["pre-patch baseline", r => { r.baseline = true; }],
  ["missing baseline flag", r => { delete r.baseline; }],
  ["missing source map", r => { delete r.sourceSha256; }],
  ["empty source map", r => { r.sourceSha256 = {}; }],
  ["null source map", r => { r.sourceSha256 = null; }],
  ["array source map", r => { r.sourceSha256 = []; }],
  ["extra source path", r => { r.sourceSha256["unexpected.ts"] = "a".repeat(64); }],
  ["path traversal claim", r => { r.sourceSha256["../outside-web.txt"] = "a".repeat(64); }],
  ["wrong digest", r => { r.sourceSha256["binary source with space.bin"] = "0".repeat(64); }],
  ["uppercase digest", r => { r.sourceSha256["binary source with space.bin"] = r.sourceSha256["binary source with space.bin"].toUpperCase(); }],
  ["non-string digest", r => { r.sourceSha256["binary source with space.bin"] = 123; }],
];
for (const [name, edit] of corruptions) test(`rejects ${name} without changing raw reports`, async t => {
  const f = fixture(t); await f.reports(); f.change(edit);
  const before = files.map(file => readFileSync(f.path(file)));
  const result = await verifyBodyLifecycleEvidence(f.web, f.env);
  assert.equal(result.status, "FAIL"); assert.equal(result.reports[0].status, "FAIL");
  assert.equal(result.reports[1].status, "PASS"); assert.equal(result.reports[2].status, "PASS");
  assert.equal(result.matchedHashClaims, 2);
  files.forEach((file, i) => assert.deepEqual(readFileSync(f.path(file)), before[i]));
});

for (const file of files) test(`rejects missing ${file}`, async t => {
  const f = fixture(t); await f.reports(); rmSync(f.path(file));
  const r = await verifyBodyLifecycleEvidence(f.web, f.env);
  assert.equal(r.status, "FAIL"); assert.equal(r.reports.find(x => x.file === file).status, "FAIL");
});

test("rejects partial coverage even when the source map remains nonempty", async t => {
  const f = fixture(t); writeFileSync(join(f.web, "second.ts"), "export {};\n"); f.commit();
  f.env.GITHUB_SHA = f.git("rev-parse", "HEAD"); await f.reports();
  f.change(r => { delete r.sourceSha256["second.ts"]; });
  const r = await verifyBodyLifecycleEvidence(f.web, f.env);
  assert.equal(r.status, "FAIL"); assert.match(r.reports[0].error, /cover exactly/);
});

for (const raw of ["{", "[]", "null"]) test(`rejects invalid report ${raw}`, async t => {
  const f = fixture(t); await f.reports(); writeFileSync(f.path(files[0]), raw);
  const r = await verifyBodyLifecycleEvidence(f.web, f.env);
  assert.equal(r.status, "FAIL"); assert.equal(r.reports[0].status, "FAIL");
});

for (const staged of [false, true]) test(`rejects altered tracked bytes even with self-consistent forged reports (staged=${staged})`, async t => {
  const f = fixture(t); writeFileSync(join(f.web, "binary source with space.bin"), "changed\r\n");
  if (staged) f.git("add", "web");
  await f.reports(); for (const file of files) f.change(r => { r.trackedWebChanges = ""; }, file);
  const r = await verifyBodyLifecycleEvidence(f.web, f.env);
  assert.equal(r.status, "FAIL"); assert.equal(r.expected, null); assert.match(r.errors[0], /must be clean/);
});

test("rejects stat-hidden tracked modifications by comparing actual bytes with Git blobs", async t => {
  const f = fixture(t); f.git("update-index", "--assume-unchanged", "web/binary source with space.bin");
  writeFileSync(join(f.web, "binary source with space.bin"), "hidden change"); await f.reports();
  const r = await verifyBodyLifecycleEvidence(f.web, f.env);
  assert.equal(r.status, "FAIL"); assert.match(r.errors[0], /differ from the committed Git blob/);
});

test("rejects unavailable Git metadata", async t => {
  const f = fixture(t); await f.reports(); rmSync(join(f.root, ".git"), { recursive: true });
  assert.equal((await verifyBodyLifecycleEvidence(f.web, f.env)).status, "FAIL");
});

test("rejects an empty committed web source set", async t => {
  const f = fixture(t); f.git("rm", "web/binary source with space.bin"); f.git("commit", "-qm", "remove sources");
  f.env.GITHUB_SHA = f.git("rev-parse", "HEAD"); mkdirSync(f.web, { recursive: true });
  const r = await verifyBodyLifecycleEvidence(f.web, f.env);
  assert.equal(r.status, "FAIL"); assert.match(r.errors[0], /must not be empty/);
});

for (const key of ["SOURCE_HEAD", "GITHUB_SHA", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT"]) test(`Actions requires ${key}`, async t => {
  const f = fixture(t); await f.reports(); delete f.env[key];
  assert.equal((await verifyBodyLifecycleEvidence(f.web, f.env)).status, "FAIL");
});

for (const change of [{ GITHUB_SHA: "b".repeat(40) }, { SOURCE_HEAD: "bad-head" }, { GITHUB_RUN_ID: "0" }, { GITHUB_RUN_ATTEMPT: "-1" }]) test(`rejects invalid expected context ${JSON.stringify(change)}`, async t => {
  const f = fixture(t); await f.reports();
  assert.equal((await verifyBodyLifecycleEvidence(f.web, { ...f.env, ...change })).status, "FAIL");
});

test("local verification permits explicit null run identities but still requires the requested HEAD", async t => {
  const f = fixture(t);
  const local = { SOURCE_HEAD: "a".repeat(40) };
  const source = await collectBodyLifecycleSource(f.web, local);
  for (const [i, file] of files.entries()) writeFileSync(f.path(file), JSON.stringify({ ...source, entry: i ? "next-cli" : "custom", mode: i === 2 ? "development" : "production", baseline: false, status: "PASS" }));
  const r = await verifyBodyLifecycleEvidence(f.web, local);
  assert.equal(r.status, "PASS"); assert.equal(r.expected.runId, null); assert.equal(r.expected.runAttempt, null);
});

for (const missing of [false, true]) test(`real CLI writes an auditable summary and exit status (missing report=${missing})`, async t => {
  const f = fixture(t), scripts = join(f.web, "scripts"); mkdirSync(scripts);
  writeFileSync(join(scripts, "verify-body-lifecycle-evidence.mjs"), readFileSync(new URL("./verify-body-lifecycle-evidence.mjs", import.meta.url)));
  f.commit(); f.env.GITHUB_SHA = f.git("rev-parse", "HEAD"); await f.reports();
  if (missing) rmSync(f.path(files[2]));
  const r = spawnSync(process.execPath, [join(scripts, "verify-body-lifecycle-evidence.mjs")], { cwd: f.web, env: { ...process.env, ...f.env }, encoding: "utf8", timeout: 10_000 });
  assert.equal(r.error, undefined); assert.equal(r.status, missing ? 1 : 0, r.stdout + r.stderr);
  const summary = JSON.parse(readFileSync(f.path("source-verification.json"), "utf8"));
  assert.equal(summary.status, missing ? "FAIL" : "PASS"); assert.equal(summary.reports.length, 3);
  assert.equal(summary.expected.sourceFileCount, 2);
});

test("real CLI preserves a FAIL summary when Git identity is unavailable", async t => {
  const f = fixture(t), scripts = join(f.web, "scripts"); mkdirSync(scripts);
  writeFileSync(join(scripts, "verify-body-lifecycle-evidence.mjs"), readFileSync(new URL("./verify-body-lifecycle-evidence.mjs", import.meta.url)));
  f.commit(); f.env.GITHUB_SHA = f.git("rev-parse", "HEAD"); await f.reports();
  const before = files.map(file => readFileSync(f.path(file)));
  rmSync(join(f.root, ".git"), { recursive: true });
  const r = spawnSync(process.execPath, [join(scripts, "verify-body-lifecycle-evidence.mjs")], { cwd: f.web, env: { ...process.env, ...f.env }, encoding: "utf8", timeout: 10_000 });
  assert.equal(r.error, undefined); assert.equal(r.status, 1, r.stdout + r.stderr);
  const summary = JSON.parse(readFileSync(f.path("source-verification.json"), "utf8"));
  assert.equal(summary.status, "FAIL"); assert.equal(summary.expected, null); assert.equal(summary.errors.length, 1);
  files.forEach((file, i) => assert.deepEqual(readFileSync(f.path(file)), before[i]));
});
