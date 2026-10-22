import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { lstat, mkdir, readFile, writeFile } from "node:fs/promises";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const contracts = [
  { file: "after-wire.json", entry: "custom", mode: "production" },
  { file: "cli-production-wire.json", entry: "next-cli", mode: "production" },
  { file: "cli-development-wire.json", entry: "next-cli", mode: "development" },
];
const sha256 = data => createHash("sha256").update(data).digest("hex");
const commitPattern = /^[a-f0-9]{40}$/;
const positiveInteger = /^[1-9][0-9]*$/;

// Independently read the committed Git blobs, not the producer's collector or
// report paths. Bind both current tracked bytes and reports to that snapshot.
export async function readExpectedBodySource(webDir, env = process.env) {
  assert.match(env.SOURCE_HEAD ?? "", commitPattern, "SOURCE_HEAD must name the requested PR commit");
  const actions = env.GITHUB_ACTIONS === "true";
  const runId = env.GITHUB_RUN_ID ?? null, runAttempt = env.GITHUB_RUN_ATTEMPT ?? null;
  if (actions || runId !== null || runAttempt !== null) {
    assert.match(runId ?? "", positiveInteger, "GITHUB_RUN_ID must be present and positive");
    assert.match(runAttempt ?? "", positiveInteger, "GITHUB_RUN_ATTEMPT must be present and positive");
  }
  const git = (cwd, ...args) => execFileSync("git", args, { cwd, maxBuffer: 64 * 1024 * 1024, stdio: ["ignore", "pipe", "pipe"] });
  const text = (...args) => git(webDir, ...args).toString("utf8").trim();
  const checkoutHead = text("rev-parse", "HEAD"), checkoutTree = text("rev-parse", `${checkoutHead}^{tree}`);
  assert.match(checkoutHead, commitPattern); assert.match(checkoutTree, commitPattern);
  if (actions) {
    assert.match(env.GITHUB_SHA ?? "", commitPattern, "GITHUB_SHA must name the Actions checkout");
    assert.equal(checkoutHead, env.GITHUB_SHA, "actual checkout must equal GITHUB_SHA");
  }
  assert.equal(text("status", "--porcelain=v1", "--untracked-files=no", "--", "."), "", "tracked web worktree/index must be clean");
  const root = text("rev-parse", "--show-toplevel");
  const prefix = text("rev-parse", "--show-prefix");
  assert.ok(prefix.endsWith("/"), "verification must target the tracked web subdirectory");
  const entries = git(root, "ls-tree", "-r", "-z", "--full-tree", checkoutHead, "--", prefix).toString("utf8").split("\0").filter(Boolean);
  assert.ok(entries.length, "committed web source must not be empty");
  const hashes = [];
  for (const entry of entries) {
    const match = entry.match(/^(\d+) (\w+) ([a-f0-9]{40})\t([\s\S]+)$/);
    assert.ok(match, "invalid committed tree entry");
    const [, mode, type, blob, path] = match;
    assert.ok(type === "blob" && ["100644", "100755"].includes(mode), "tracked web source must be regular Git files");
    assert.ok(path.startsWith(prefix), "Git source path must stay in web scope");
    const relativePath = path.slice(prefix.length), localPath = join(webDir, relativePath);
    assert.ok((await lstat(localPath)).isFile(), `tracked source must be a regular file: ${relativePath}`);
    const committed = git(root, "cat-file", "blob", blob), actual = await readFile(localPath);
    assert.ok(actual.equals(committed), `tracked bytes differ from the committed Git blob: ${relativePath}`);
    hashes.push([relativePath, sha256(committed)]);
  }
  const sourceSha256 = Object.fromEntries(hashes.sort(([a], [b]) => a < b ? -1 : a > b ? 1 : 0));
  assert.equal(text("rev-parse", "HEAD"), checkoutHead, "checkout must not change during verification");
  return { sourceHead: env.SOURCE_HEAD, checkoutHead, checkoutTree, runId, runAttempt,
    manifestScope: "git-tracked web files", trackedWebChanges: "", sourceSha256 };
}

export async function verifyBodyLifecycleEvidence(webDir, env = process.env) {
  const result = { schemaVersion: 1, status: "FAIL", verifiedAt: new Date().toISOString(),
    scope: "three request body reports; committed git-tracked web bytes", expected: null,
    reports: [], matchedHashClaims: 0, errors: [] };
  let expected;
  try {
    expected = await readExpectedBodySource(webDir, env);
    const { sourceSha256, ...identity } = expected;
    result.expected = { ...identity, sourceFileCount: Object.keys(sourceSha256).length,
      sourceManifestSha256: sha256(JSON.stringify(sourceSha256)) };
  } catch (error) {
    result.errors.push(`source snapshot: ${error.message}`);
    return result;
  }
  const paths = Object.keys(expected.sourceSha256).sort();
  for (const contract of contracts) {
    const item = { file: contract.file, status: "FAIL", reportSha256: null, matchedHashClaims: 0 };
    try {
      const raw = await readFile(join(webDir, "test-results/lifecycle-review", contract.file));
      item.reportSha256 = sha256(raw);
      const report = JSON.parse(raw.toString("utf8"));
      assert.ok(report && typeof report === "object" && !Array.isArray(report), "report must be a JSON object");
      for (const key of ["sourceHead", "checkoutHead", "checkoutTree", "runId", "runAttempt", "manifestScope", "trackedWebChanges"]) {
        assert.equal(report[key], expected[key], `${key} must match the independent source/CI context`);
      }
      assert.equal(report.entry, contract.entry, "report entry must match its file contract");
      assert.equal(report.mode, contract.mode, "report mode must match its file contract");
      assert.equal(report.baseline, false, "a pre-patch baseline is not current evidence");
      assert.equal(report.status, "PASS", "the producer must report a successful probe");
      assert.ok(report.sourceSha256 && typeof report.sourceSha256 === "object" && !Array.isArray(report.sourceSha256), "sourceSha256 must be a nonempty object");
      assert.deepEqual(Object.keys(report.sourceSha256).sort(), paths, "source hash paths must cover exactly the committed web set");
      for (const path of paths) {
        const digest = report.sourceSha256[path];
        assert.ok(typeof digest === "string" && /^[a-f0-9]{64}$/.test(digest), `invalid SHA-256: ${path}`);
        assert.equal(digest, expected.sourceSha256[path], `source SHA-256 mismatch: ${path}`);
      }
      item.status = "PASS"; item.matchedHashClaims = paths.length;
      result.matchedHashClaims += paths.length;
    } catch (error) {
      item.error = error.message;
      result.errors.push(`${contract.file}: ${error.message}`);
    }
    result.reports.push(item);
  }
  result.status = result.errors.length ? "FAIL" : "PASS";
  return result;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const webDir = fileURLToPath(new URL("../", import.meta.url));
  const result = await verifyBodyLifecycleEvidence(webDir);
  const output = join(webDir, "test-results/lifecycle-review/source-verification.json");
  await mkdir(dirname(output), { recursive: true });
  await writeFile(output, JSON.stringify(result, null, 2) + "\n");
  console.log(JSON.stringify(result, null, 2));
  if (result.status !== "PASS") process.exitCode = 1;
}
