import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFile, writeFile } from "node:fs/promises";
import { courses, concepts, flashcards } from "../web/lib/data.ts";
import { canonicalCourseAliases } from "../packages/learning-core/src/catalog.ts";

// Only locally authored public demonstration views. Never import server fixture/keys.
const sources = ["web/lib/data.ts", "packages/learning-core/src/catalog.ts"];
const sourceSha256 = Object.fromEntries(await Promise.all(sources.map(async path =>
  [path, createHash("sha256").update(await readFile(new URL("../" + path, import.meta.url))).digest("hex")])));
const content = JSON.stringify({
  schemaVersion: 1, dataLane: "SYNTHETIC", publicationStatus: "HOLD",
  rightsStatus: "UNKNOWN", reviewState: "PROPOSED", sourceSha256,
  programmeIdentity: canonicalCourseAliases,
  courses, concepts, flashcards,
}, null, 2) + "\n";
const destination = new URL("../mobile/src/fixtures/learning-demo.json", import.meta.url);
if (process.argv.includes("--check")) {
  assert.equal(await readFile(destination, "utf8"), content, "Mobile fixture is stale: run node scripts/sync-mobile-fixture.mjs");
  console.log("MOBILE_FIXTURE_MATCH");
} else {
  await writeFile(destination, content);
  console.log("MOBILE_FIXTURE_UPDATED");
}
