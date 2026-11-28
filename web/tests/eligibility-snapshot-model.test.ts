// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { createEligibilitySnapshotModel, REQUIRED_MODEL_EVIDENCE, type EligibilityDecision, type EligibilityTarget } from "@/lib/server/eligibility-snapshot-model";

const NOW = 1_792_800_000_000;
const USER = "00000000-0000-4000-8000-0000000000a1";
const OTHER = "00000000-0000-4000-8000-0000000000b2";
const target: EligibilityTarget = Object.freeze({ contentId: "content:model", contentVersionId: "content-version:1", conceptId: "concept:model", programmeId: "credential:model", programmeVersionId: "standard:model-2026" });
function snapshot() {
  // Invented positive policy facts. These are not real publication approvals.
  return {
    schemaVersion: "ELIGIBILITY_MODEL_V1", provenance: "SYNTHETIC_TEST",
    snapshotId: "snapshot:invented", capturedAt: NOW - 1000, validUntil: NOW + 30_000,
    learnerId: USER, target: { ...target },
    content: { dataLane: "OPERATIONAL", reviewState: "PUBLISHABLE", publicationStatus: "PUBLISHABLE", rightsStatus: "AUTHORIZED" },
    evidence: REQUIRED_MODEL_EVIDENCE.map(kind => ({
      kind: kind as string, evidenceId: `assertion:${kind}`, sourceRef: `source:invented:${kind}`,
      authority: "SERVER_STUB", snapshotId: "snapshot:invented", learnerId: USER,
      target: { ...target }, checkedAt: NOW - 2000, validFrom: NOW - 5000, validUntil: NOW + 20_000,
      verdict: "ELIGIBLE" as string,
    })),
  };
}
type Dependencies = Parameters<typeof createEligibilitySnapshotModel>[0];
function evaluator(value: unknown = snapshot(), options: Partial<Dependencies> = {}) {
  return createEligibilitySnapshotModel({
    readPrincipal: async () => ({ userId: USER, expiresAt: NOW + 60_000 }),
    loadSnapshot: async () => value, now: () => NOW, maxSnapshotAgeMs: 5000, evaluationTimeoutMs: 1000, ...options,
  });
}
function noOperationalPermission(value: Awaited<ReturnType<ReturnType<typeof evaluator>>>) {
  expect(value).toMatchObject({ scope: "ISOLATED_SYNTHETIC_MODEL", operationalAllowed: false, writeAllowed: false, projectionAllowed: false });
}
const matrix: [EligibilityDecision, EligibilityDecision, EligibilityDecision, EligibilityDecision][] = [];
for (const a of ["ELIGIBLE", "HOLD", "REJECT"] as const) {
  for (const b of ["ELIGIBLE", "HOLD", "REJECT"] as const) {
    for (const c of ["ELIGIBLE", "HOLD", "REJECT"] as const) {
      const values = [a, b, c];
      matrix.push([a, b, c, values.includes("REJECT") ? "REJECT" : values.includes("HOLD") ? "HOLD" : "ELIGIBLE"]);
    }
  }
}

describe("isolated synthetic eligibility model", () => {
  it.each(["", " ", "content:\u0000forged", "x".repeat(201)])("refuses an empty, control-character or oversized identifier: %j", async contentId => {
    expect((await evaluator()({ ...target, contentId })).decision).toBe("REJECT");
  });
  it.each(matrix)("SOURCE %s / RIGHTS %s / REVIEW %s → %s, independent of order", async (a, b, c, expected) => {
    const value = snapshot();
    for (const [kind, verdict] of [["SOURCE", a], ["RIGHTS", b], ["REVIEW", c]]) value.evidence.find(e => e.kind === kind)!.verdict = verdict;
    const first = await evaluator(value)(target);
    value.evidence.reverse();
    const second = await evaluator(value)(target);
    expect(first.decision).toBe(expected); expect(second).toEqual(first); noOperationalPermission(first);
  });

  it.each(REQUIRED_MODEL_EVIDENCE)("requires the %s assertion even when every other gate is ELIGIBLE", async kind => {
    const value = snapshot(); value.evidence = value.evidence.filter(e => e.kind !== kind);
    const result = await evaluator(value)(target);
    expect(result.decision).toBe("HOLD"); expect(result.reasons).toContain(`${kind}:MISSING_OR_DUPLICATE`); noOperationalPermission(result);
  });
  it.each(REQUIRED_MODEL_EVIDENCE)("expires %s exactly at validUntil", async kind => {
    const value = snapshot(); value.evidence.find(e => e.kind === kind)!.validUntil = NOW;
    expect((await evaluator(value)(target)).decision).toBe("HOLD");
  });
  it.each(Object.keys(target) as (keyof typeof target)[])("rejects a snapshot for another %s scope", async key => {
    const value = snapshot(); value.target[key] += ":other";
    expect((await evaluator(value)(target)).decision).toBe("HOLD");
  });
  it.each(Object.keys(target) as (keyof typeof target)[])("cannot reuse an assertion across %s", async key => {
    const value = snapshot(); value.evidence[0].target[key] += ":other";
    expect((await evaluator(value)(target)).decision).toBe("HOLD");
  });
  it.each(["learnerId", "userId", "approved", "rightsStatus", "snapshot", "verdict", "now", "projectionAllowed"])("refuses client %s before loading identity/snapshot", async field => {
    const readPrincipal = vi.fn(async () => ({ userId: USER, expiresAt: NOW + 1000 }));
    const loadSnapshot = vi.fn(async () => snapshot());
    const result = await evaluator(undefined, { readPrincipal, loadSnapshot })({ ...target, [field]: "forged" });
    expect(result.decision).toBe("REJECT"); expect(readPrincipal).not.toHaveBeenCalled(); expect(loadSnapshot).not.toHaveBeenCalled(); noOperationalPermission(result);
  });
  it.each([null, {}, { userId: "forged", expiresAt: NOW + 1000 }, { userId: USER, expiresAt: NOW }, { userId: USER, expiresAt: Number.NaN }])("blocks missing, malformed or expired principal: %j", async principal => {
    const loadSnapshot = vi.fn(async () => snapshot());
    const result = await evaluator(undefined, { readPrincipal: async () => principal, loadSnapshot })(target);
    expect(result.decision).toBe("HOLD"); expect(loadSnapshot).not.toHaveBeenCalled();
  });

  it("known owner mismatch outranks missing rights evidence", async () => {
    const value = snapshot(); value.learnerId = OTHER; value.evidence = value.evidence.filter(e => e.kind !== "RIGHTS");
    const result = await evaluator(value)(target);
    expect(result.decision).toBe("REJECT"); expect(result.reasons).toContain("OWNER_MISMATCH"); expect(result.reasons).toContain("RIGHTS:MISSING_OR_DUPLICATE"); noOperationalPermission(result);
  });
  it("trusted permission REJECT outranks an unverifiable source assertion", async () => {
    const value = snapshot(); value.evidence.find(e => e.kind === "PERMISSION")!.verdict = "REJECT";
    value.evidence.find(e => e.kind === "SOURCE")!.authority = "CLIENT";
    const result = await evaluator(value)(target);
    expect(result.decision).toBe("REJECT"); expect(result.reasons).toContain("SOURCE:UNVERIFIED_OR_STALE");
  });
  it("a stale purported REJECT is unverified HOLD, not a trusted verdict", async () => {
    const value = snapshot(); value.evidence[0].verdict = "REJECT"; value.evidence[0].validUntil = NOW;
    expect((await evaluator(value)(target)).decision).toBe("HOLD");
  });
  it("rejects a future validity window and a check after snapshot capture", async () => {
    const value = snapshot(); value.evidence[0].validFrom = NOW + 1;
    expect((await evaluator(value)(target)).decision).toBe("HOLD");
    value.evidence[0].validFrom = NOW - 5000; value.evidence[0].checkedAt = NOW;
    expect((await evaluator(value)(target)).decision).toBe("HOLD");
  });
  it.each(["dataLane", "reviewState", "publicationStatus", "rightsStatus"] as const)("does not promote synthetic/unknown/proposed/held content: %s", async field => {
    const value = snapshot(); value.content[field] = ({ dataLane: "SYNTHETIC", reviewState: "PROPOSED", publicationStatus: "HOLD", rightsStatus: "UNKNOWN" })[field];
    const result = await evaluator(value)(target); expect(result.decision).toBe("HOLD"); noOperationalPermission(result);
  });
  it("uses the configured maximum snapshot age with an inclusive age boundary", async () => {
    const value = snapshot(); value.capturedAt = NOW - 5000; value.evidence.forEach(e => e.checkedAt = NOW - 5000);
    expect((await evaluator(value)(target)).decision).toBe("ELIGIBLE");
    value.capturedAt -= 1; expect((await evaluator(value)(target)).decision).toBe("HOLD");
  });
  it.each(["schema", "provenance", "future", "expired"])("does not trust a %s root snapshot", async scenario => {
    const value = snapshot();
    if (scenario === "schema") value.schemaVersion = "UNSUPPORTED";
    if (scenario === "provenance") value.provenance = "CLIENT_ASSERTION";
    if (scenario === "future") value.capturedAt = NOW + 1;
    if (scenario === "expired") value.validUntil = NOW;
    expect((await evaluator(value)(target)).decision).toBe("HOLD");
  });
  it.each(["missing source", "client authority", "wrong snapshot", "wrong learner", "unknown verdict", "non-finite time"])("blocks evidence with %s", async scenario => {
    const value = snapshot(); const evidence = value.evidence[0];
    if (scenario === "missing source") evidence.sourceRef = "";
    if (scenario === "client authority") evidence.authority = "CLIENT";
    if (scenario === "wrong snapshot") evidence.snapshotId = "snapshot:other";
    if (scenario === "wrong learner") evidence.learnerId = OTHER;
    if (scenario === "unknown verdict") evidence.verdict = "APPROVED";
    if (scenario === "non-finite time") evidence.checkedAt = Number.POSITIVE_INFINITY;
    expect((await evaluator(value)(target)).decision).toBe("HOLD");
  });
  it("blocks unknown assertion kinds, duplicate kinds and reused assertion IDs", async () => {
    const value = snapshot(); value.evidence.push({ ...value.evidence[0], kind: "CLIENT_APPROVAL", verdict: "ELIGIBLE" });
    expect((await evaluator(value)(target)).decision).toBe("HOLD");
    value.evidence.pop(); value.evidence.push({ ...value.evidence[0], evidenceId: "assertion:extra" });
    expect((await evaluator(value)(target)).decision).toBe("HOLD");
    value.evidence.pop(); value.evidence[0].evidenceId = value.evidence[1].evidenceId;
    expect((await evaluator(value)(target)).decision).toBe("HOLD");
  });
  it("never returns identity/content/source payloads, even for an ELIGIBLE model", async () => {
    const result = await evaluator()(target);
    expect(result.decision).toBe("ELIGIBLE"); noOperationalPermission(result);
    const serialized = JSON.stringify(result);
    for (const privateValue of [USER, target.contentId, target.conceptId, "snapshot:invented", "source:invented"]) expect(serialized).not.toContain(privateValue);
    expect(Object.isFrozen(result)).toBe(true); expect(Object.isFrozen(result.reasons)).toBe(true);
  });
  it("reloads current facts instead of caching an earlier approval", async () => {
    const value = snapshot(); const evaluate = evaluator(value);
    expect((await evaluate(target)).decision).toBe("ELIGIBLE");
    value.evidence.find(e => e.kind === "RIGHTS")!.verdict = "HOLD";
    expect((await evaluate(target)).decision).toBe("HOLD");
  });
  it("passes only frozen identifiers and a copied server principal to the loader", async () => {
    const principal = { userId: USER, expiresAt: NOW + 60_000, privateMetadata: "not forwarded" };
    const loadSnapshot = vi.fn(async (requested, identity) => {
      expect(Object.isFrozen(requested)).toBe(true); expect(Object.isFrozen(identity)).toBe(true);
      expect(requested).toEqual(target); expect(identity).toEqual({ userId: USER, expiresAt: principal.expiresAt });
      return snapshot();
    });
    expect((await evaluator(undefined, { readPrincipal: async () => principal, loadSnapshot })(target)).decision).toBe("ELIGIBLE");
  });
  it("checks identity expiration again after a slow snapshot read", async () => {
    let clock = NOW;
    const result = await evaluator(undefined, { now: () => clock, readPrincipal: async () => ({ userId: USER, expiresAt: NOW + 1 }), loadSnapshot: async () => { clock += 2; return snapshot(); } })(target);
    expect(result.decision).toBe("HOLD"); expect(result.reasons).toContain("IDENTITY_UNAVAILABLE");
  });
  it("checks snapshot expiry after a slow load and refuses a backward clock", async () => {
    let clock = NOW; const value = snapshot(); value.validUntil = NOW + 1;
    expect((await evaluator(value, { now: () => clock, loadSnapshot: async () => { clock += 2; return value; } })(target)).decision).toBe("HOLD");
    clock = NOW;
    expect((await evaluator(undefined, { now: () => clock, loadSnapshot: async () => { clock -= 1; return snapshot(); } })(target)).decision).toBe("HOLD");
  });
  it.each([null, undefined, [], "forged"])("fails closed on unavailable snapshot %j", async value => {
    expect((await evaluator(value === undefined ? null : value)(target)).decision).toBe("HOLD");
  });
  it.each(["identity", "snapshot", "clock"])("contains %s loader faults without exposing exception text", async port => {
    const fail = () => { throw new Error("secret exception payload"); };
    const result = await evaluator(undefined, port === "identity" ? { readPrincipal: fail } : port === "snapshot" ? { loadSnapshot: fail } : { now: fail })(target);
    expect(result.decision).toBe("HOLD"); expect(JSON.stringify(result)).not.toContain("secret exception payload"); noOperationalPermission(result);
  });
  it.each([0, -1, Number.NaN, Number.POSITIVE_INFINITY])("refuses invalid server freshness configuration %s", maxSnapshotAgeMs => {
    expect(() => evaluator(undefined, { maxSnapshotAgeMs })).toThrow("INVALID_MODEL_CONFIGURATION");
  });
});
