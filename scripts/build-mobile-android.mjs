import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { join } from "node:path";

const root = fileURLToPath(new URL("../", import.meta.url));
const mobile = join(root, "mobile");
const output = join(mobile, "test-results/android");
const run = (cmd, args, cwd = root) => execFileSync(cmd, args, { cwd, stdio: "inherit" });
const git = (...args) => execFileSync("git", args, { cwd: root, encoding: "utf8" }).trim();
const hash = async path => createHash("sha256").update(await readFile(join(root, path))).digest("hex");
await mkdir(output, { recursive: true });
const changed = git("status", "--porcelain=v1", "--untracked-files=no");
if (process.env.CI === "true") assert.equal(changed, "", "Build requires clean tracked source");
const sourceFiles = git("ls-files", "-z").split("\0").filter(Boolean).sort();
const report = {
  requestedHead: process.env.SOURCE_HEAD ?? null,
  checkoutHead: git("rev-parse", "HEAD"), checkoutTree: git("rev-parse", "HEAD^{tree}"),
  trackedChanges: changed, runId: process.env.GITHUB_RUN_ID ?? null,
  runAttempt: process.env.GITHUB_RUN_ATTEMPT ?? null, node: process.version,
  package: "com.securitylearning.demo", signing: "Expo template public debug key; internal testing only",
  variant: "release, embedded Hermes bundle, no Metro, minification disabled",
  architectures: ["arm64-v8a", "x86_64"],
  sourceSha256: Object.fromEntries(await Promise.all(sourceFiles.map(async path => [path, await hash(path)]))),
};
await writeFile(join(output, "source.json"), JSON.stringify(report, null, 2) + "\n");
run("npx", ["expo", "prebuild", "--platform", "android", "--no-install"], mobile);
// Fail closed if a future template changes our internal-test signing/bundling assumptions.
const gradle = await readFile(join(mobile, "android/app/build.gradle"), "utf8");
assert.match(gradle, /release\s*\{[^}]*signingConfig signingConfigs\.debug/);
assert.match(gradle, /bundleCommand = "export:embed"/);
assert.match(gradle, /applicationId 'com\.securitylearning\.demo'/);
const generated = ["app/build.gradle", "build.gradle", "gradle.properties", "settings.gradle", "gradle/wrapper/gradle-wrapper.properties", "app/src/main/AndroidManifest.xml"];
await writeFile(join(output, "native-inputs.json"), JSON.stringify({
  generatedSha256: Object.fromEntries(await Promise.all(generated.map(async path => [`mobile/android/${path}`, await hash(`mobile/android/${path}`)]))),
  java: spawnSync("java", ["-version"], { encoding: "utf8" }).stderr.trim(),
}, null, 2) + "\n");
run("./gradlew", ["app:assembleRelease", "--no-daemon", "--max-workers=2", "-PreactNativeArchitectures=arm64-v8a,x86_64", "-Pandroid.enableMinifyInReleaseBuilds=false"], join(mobile, "android"));
