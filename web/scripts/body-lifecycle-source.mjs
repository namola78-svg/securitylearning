import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { readFile } from "node:fs/promises";
import { join } from "node:path";

// Paths are relative to web/, matching the other browser evidence manifests.
// Fail before starting the probe if Git or any tracked source is unavailable.
export async function collectBodyLifecycleSource(webDir, env = process.env) {
  const git = (...args) => execFileSync("git", args, { cwd: webDir, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] });
  const checkoutHead = git("rev-parse", "HEAD").trim();
  const checkoutTree = git("rev-parse", "HEAD^{tree}").trim();
  const paths = git("ls-files", "-z").split("\0").filter(Boolean).sort();
  assert.ok(paths.length > 0, "body lifecycle evidence requires tracked web source files");
  const sourceSha256 = Object.fromEntries(await Promise.all(paths.map(async path =>
    [path, createHash("sha256").update(await readFile(join(webDir, path))).digest("hex")])));
  return {
    sourceHead: env.SOURCE_HEAD ?? null,
    checkoutHead,
    checkoutTree,
    runId: env.GITHUB_RUN_ID ?? null,
    runAttempt: env.GITHUB_RUN_ATTEMPT ?? null,
    manifestScope: "git-tracked web files",
    trackedWebChanges: git("status", "--porcelain=v1", "--untracked-files=no", "--", ".").trim(),
    sourceSha256,
  };
}
