import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdtempSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { collectBodyLifecycleSource } from "./body-lifecycle-source.mjs";

function fixture(t) {
  const root = mkdtempSync(join(tmpdir(), "body-source-"));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  const web = join(root, "web"); mkdirSync(web);
  const git = (...args) => execFileSync("git", ["-c", "core.autocrlf=false", "-c", "user.name=Fixture", "-c", "user.email=fixture@invalid.local", ...args], { cwd: root, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] }).trim();
  git("init", "-q");
  writeFileSync(join(root, "root-only.txt"), "outside web scope");
  writeFileSync(join(web, "source with space.bin"), Buffer.from([0, 255, 13, 10, 35, 37]));
  const commit = () => { git("add", "."); git("commit", "-qm", "fixture"); };
  commit();
  return { root, web, git, commit };
}

test("hashes exact tracked bytes with web-relative paths, Git identity and CI identity", async t => {
  const f = fixture(t);
  writeFileSync(join(f.web, "untracked-result.json"), "do not hash generated evidence");
  const env = { SOURCE_HEAD: "requested-pr-head", GITHUB_RUN_ID: "123", GITHUB_RUN_ATTEMPT: "2" };
  const r = await collectBodyLifecycleSource(f.web, env);
  assert.deepEqual(Object.keys(r.sourceSha256), ["source with space.bin"]);
  assert.equal(r.sourceSha256["source with space.bin"], createHash("sha256").update(Buffer.from([0, 255, 13, 10, 35, 37])).digest("hex"));
  assert.equal(r.checkoutHead, f.git("rev-parse", "HEAD"));
  assert.equal(r.checkoutTree, f.git("rev-parse", "HEAD^{tree}"));
  assert.equal(r.sourceHead, env.SOURCE_HEAD); assert.equal(r.runId, "123"); assert.equal(r.runAttempt, "2");
  assert.equal(r.manifestScope, "git-tracked web files"); assert.equal(r.trackedWebChanges, "");
});

test("records changed worktree bytes explicitly instead of claiming a clean checkout", async t => {
  const f = fixture(t); const before = await collectBodyLifecycleSource(f.web, {});
  writeFileSync(join(f.web, "source with space.bin"), "changed\r\n");
  const after = await collectBodyLifecycleSource(f.web, {});
  assert.notEqual(after.sourceSha256["source with space.bin"], before.sourceSha256["source with space.bin"]);
  assert.equal(after.checkoutTree, before.checkoutTree); assert.match(after.trackedWebChanges, /source with space/);
  assert.equal(after.runId, null); assert.equal(after.runAttempt, null); assert.equal(after.sourceHead, null);
});

test("rejects missing tracked source bytes", async t => {
  const f = fixture(t); rmSync(join(f.web, "source with space.bin"));
  await assert.rejects(collectBodyLifecycleSource(f.web, {}), { code: "ENOENT" });
});

test("rejects unavailable Git metadata", async t => {
  const f = fixture(t); rmSync(join(f.root, ".git"), { recursive: true });
  await assert.rejects(collectBodyLifecycleSource(f.web, {}));
});

test("rejects an empty tracked web source set", async t => {
  const f = fixture(t); f.git("rm", "web/source with space.bin"); f.git("commit", "-qm", "remove web sources"); mkdirSync(f.web, { recursive: true });
  await assert.rejects(collectBodyLifecycleSource(f.web, {}), /requires tracked web source/);
});

for (const [entry, mode, file] of [["custom", "production", "after-wire.json"], ["next-cli", "production", "cli-production-wire.json"], ["next-cli", "development", "cli-development-wire.json"]]) {
  test(`preserves provenance in the ${entry}/${mode} failure report`, t => {
    const f = fixture(t); const scripts = join(f.web, "scripts"); mkdirSync(scripts);
    for (const name of ["body-lifecycle-source.mjs", "verify-demo-body-lifecycle.mjs", "next-cli-readiness.mjs", "next-cli-ready-bridge.mjs"]) writeFileSync(join(scripts, name), readFileSync(new URL(name, import.meta.url)));
    f.commit();
    // A synthetic Next module fails at startup, exercising real report writing
    // without running the product or weakening any lifecycle assertion.
    const next = join(f.web, "node_modules/next"); mkdirSync(join(next, "dist/bin"), { recursive: true });
    writeFileSync(join(next, "package.json"), JSON.stringify({ type: "module", exports: { ".": "./index.js", "./dist/bin/next": "./dist/bin/next.js" } }));
    for (const name of ["index.js", "dist/bin/next.js"]) writeFileSync(join(next, name), 'throw new Error("synthetic startup failure");');
    const r = spawnSync(process.execPath, [join(scripts, "verify-demo-body-lifecycle.mjs"), ...(entry === "next-cli" ? ["--cli"] : [])], { cwd: f.web, env: { ...process.env, HTTP_MODE: mode, SOURCE_HEAD: "requested-pr-head", GITHUB_RUN_ID: "123", GITHUB_RUN_ATTEMPT: "2" }, encoding: "utf8", timeout: 10_000 });
    assert.equal(r.status, 1, r.stdout + r.stderr); assert.equal(r.error, undefined);
    const report = JSON.parse(readFileSync(join(f.web, "test-results/lifecycle-review", file), "utf8"));
    assert.equal(report.status, "FAIL"); assert.equal(report.entry, entry); assert.equal(report.mode, mode);
    assert.equal(report.sourceHead, "requested-pr-head"); assert.equal(report.runId, "123"); assert.equal(report.runAttempt, "2");
    assert.equal(report.checkoutHead, f.git("rev-parse", "HEAD")); assert.equal(report.checkoutTree, f.git("rev-parse", "HEAD^{tree}"));
    assert.equal(report.trackedWebChanges, "");
    for (const [path, hash] of Object.entries(report.sourceSha256)) assert.equal(hash, createHash("sha256").update(readFileSync(join(f.web, path))).digest("hex"));
    assert.equal(Object.keys(report.sourceSha256).length, 5); assert.match(report.serverLog, /synthetic startup failure/);
  });
}
