import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdir, readFile, readdir, writeFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { join, relative } from "node:path";
const root = fileURLToPath(new URL("../", import.meta.url));
const git = (...args) => execFileSync("git", args, { cwd: root, encoding: "utf8" }).trim();
const files = git("ls-files", "-z").split("\0").filter(Boolean).sort();
const trackedChanges = git("status", "--porcelain=v1", "--untracked-files=no");
if (process.env.CI === "true") assert.equal(trackedChanges, "", "CI provenance requires clean tracked source");
const digest = async path => createHash("sha256").update(await readFile(join(root, path))).digest("hex");
const sourceSha256 = Object.fromEntries(await Promise.all(files.map(async path => [path, await digest(path)])));
async function walk(directory) {
  const entries = await readdir(directory, { withFileTypes: true });
  return (await Promise.all(entries.map(e => e.isDirectory() ? walk(join(directory, e.name)) : [join(directory, e.name)]))).flat();
}
const artifactFiles = (await walk(join(root, "mobile/dist"))).sort();
const artifactSha256 = Object.fromEntries(await Promise.all(artifactFiles.map(async file => {
  const path = relative(root, file); return [path, await digest(path)];
})));
const report = {
  requestedHead: process.env.SOURCE_HEAD ?? null, checkoutHead: git("rev-parse", "HEAD"),
  checkoutTree: git("rev-parse", "HEAD^{tree}"), trackedChanges,
  runId: process.env.GITHUB_RUN_ID ?? null, runAttempt: process.env.GITHUB_RUN_ATTEMPT ?? null,
  scope: "all git-tracked repository files including packages and mobile",
  node: process.version, sourceSha256, artifactSha256,
};
await mkdir(join(root, "mobile/test-results"), { recursive: true });
await writeFile(join(root, "mobile/test-results/provenance.json"), JSON.stringify(report, null, 2) + "\n");
console.log(JSON.stringify({ sourceFiles: files.length, exportedFiles: artifactFiles.length, trackedChanges }));
