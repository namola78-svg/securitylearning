import "server-only";

// Isolated policy model only. No route, JWT verifier, canonical repository,
// database writer or projection worker is connected to this module.
export type EligibilityDecision = "ELIGIBLE" | "HOLD" | "REJECT";
export type EligibilityTarget = Readonly<{
  contentId: string;
  contentVersionId: string;
  conceptId: string;
  programmeId: string;
  programmeVersionId: string;
}>;
export const REQUIRED_MODEL_EVIDENCE = Object.freeze([
  "OWNERSHIP", "PERMISSION", "SOURCE", "RIGHTS", "REVIEW",
  "PROGRAMME_VERSION", "MAPPING", "ASSESSMENT",
] as const);
type EvidenceKind = typeof REQUIRED_MODEL_EVIDENCE[number];
type ModelPrincipal = Readonly<{ userId: string; expiresAt: number }>;
export type EligibilityModelResult = Readonly<{
  decision: EligibilityDecision;
  scope: "ISOLATED_SYNTHETIC_MODEL";
  operationalAllowed: false;
  writeAllowed: false;
  projectionAllowed: false;
  reasons: readonly string[];
}>;
type Dependencies = {
  // These are server-owned dependency ports, not values from a request body.
  // Current callers are synthetic tests; this does not authenticate a user.
  readPrincipal: (signal: AbortSignal) => Promise<unknown>;
  loadSnapshot: (target: EligibilityTarget, principal: ModelPrincipal, signal: AbortSignal) => Promise<unknown>;
  now: () => number;
  maxSnapshotAgeMs: number;
  // Server configuration for this isolated evaluation, not a publication TTL.
  evaluationTimeoutMs: number;
};
const targetKeys = ["contentId", "contentVersionId", "conceptId", "programmeId", "programmeVersionId"] as const;
const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
const rank = { ELIGIBLE: 0, HOLD: 1, REJECT: 2 } as const;
function record(value: unknown): value is Record<string, unknown> {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}
function text(value: unknown): value is string {
  return typeof value === "string" && value.trim().length > 0 && value.length <= 200 &&
    [...value].every(character => character.charCodeAt(0) > 31 && character.charCodeAt(0) !== 127);
}
function time(value: unknown): value is number {
  return typeof value === "number" && Number.isSafeInteger(value) && value >= 0;
}
function target(value: unknown): EligibilityTarget | undefined {
  if (!record(value) || Object.keys(value).sort().join(",") !== [...targetKeys].sort().join(",")) return;
  if (!targetKeys.every(key => text(value[key]))) return;
  return Object.freeze(Object.fromEntries(targetKeys.map(key => [key, value[key]]))) as EligibilityTarget;
}
function sameTarget(value: unknown, expected: EligibilityTarget) {
  const parsed = target(value);
  return parsed !== undefined && targetKeys.every(key => parsed[key] === expected[key]);
}
function result(gates: readonly { decision: EligibilityDecision; reason: string }[]): EligibilityModelResult {
  const decision = gates.reduce<EligibilityDecision>((current, gate) => rank[gate.decision] > rank[current] ? gate.decision : current, "ELIGIBLE");
  return Object.freeze({
    decision, scope: "ISOLATED_SYNTHETIC_MODEL", operationalAllowed: false,
    writeAllowed: false, projectionAllowed: false,
    reasons: Object.freeze([...new Set(gates.map(gate => gate.reason))].sort()),
  });
}
function hold(reason: string) { return result([{ decision: "HOLD", reason }]); }

async function readPort(load: () => Promise<unknown>, signal: AbortSignal): Promise<unknown> {
  let abort!: () => void;
  const interrupted = new Promise<never>((_resolve, reject) => {
    abort = () => reject(new Error("MODEL_INTERRUPTED"));
    signal.addEventListener("abort", abort, { once: true });
  });
  try {
    // Observe late port rejection too; an uncooperative port cannot hold the result.
    const pending = Promise.resolve().then(() => { signal.throwIfAborted(); return load(); });
    if (signal.aborted) abort();
    const value = await Promise.race([pending, interrupted]);
    signal.throwIfAborted();
    return value;
  } finally {
    signal.removeEventListener("abort", abort);
  }
}

// The returned function accepts identifiers only. Identity, snapshot, verdicts,
// authority and clock cannot be supplied through its request argument.
export function createEligibilitySnapshotModel({ readPrincipal, loadSnapshot, now, maxSnapshotAgeMs, evaluationTimeoutMs }: Dependencies) {
  if (typeof readPrincipal !== "function" || typeof loadSnapshot !== "function" || typeof now !== "function" ||
      !time(maxSnapshotAgeMs) || maxSnapshotAgeMs === 0 || !time(evaluationTimeoutMs) ||
      evaluationTimeoutMs === 0 || evaluationTimeoutMs > 2_147_483_647) throw new TypeError("INVALID_MODEL_CONFIGURATION");
  return async (request: unknown, signal?: AbortSignal): Promise<EligibilityModelResult> => {
    const controller = new AbortController();
    const abort = () => controller.abort();
    let timeout: ReturnType<typeof setTimeout> | undefined;
    try {
      const requested = target(request);
      if (!requested) return result([{ decision: "REJECT", reason: "REQUEST_IDENTIFIERS_ONLY" }]);
      signal?.addEventListener("abort", abort, { once: true });
      if (signal?.aborted) abort();
      timeout = setTimeout(abort, evaluationTimeoutMs);
      const principalValue: unknown = structuredClone(await readPort(() => readPrincipal(controller.signal), controller.signal));
      if (!record(principalValue) || typeof principalValue.userId !== "string" || !uuid.test(principalValue.userId) || !time(principalValue.expiresAt)) {
        return hold("IDENTITY_UNAVAILABLE");
      }
      const beforeLoad = now();
      if (!time(beforeLoad) || principalValue.expiresAt <= beforeLoad) return hold("IDENTITY_UNAVAILABLE");
      const principal: ModelPrincipal = Object.freeze({ userId: principalValue.userId, expiresAt: principalValue.expiresAt });
      let snapshot: unknown;
      try { snapshot = structuredClone(await readPort(() => loadSnapshot(requested, principal, controller.signal), controller.signal)); }
      catch { return hold(controller.signal.aborted ? "MODEL_INTERRUPTED" : "SNAPSHOT_UNAVAILABLE"); }
      // Reload the clock after the async read; slow loads cannot extend validity.
      const checkedAt = now();
      if (!time(checkedAt) || checkedAt < beforeLoad || principal.expiresAt <= checkedAt) return hold("IDENTITY_UNAVAILABLE");
      if (!record(snapshot) || snapshot.schemaVersion !== "ELIGIBILITY_MODEL_V1" || snapshot.provenance !== "SYNTHETIC_TEST" ||
          !text(snapshot.snapshotId) || !time(snapshot.capturedAt) || !time(snapshot.validUntil) ||
          snapshot.capturedAt > checkedAt || checkedAt - snapshot.capturedAt > maxSnapshotAgeMs || snapshot.validUntil <= checkedAt ||
          !sameTarget(snapshot.target, requested) || !text(snapshot.learnerId) || !record(snapshot.content) || !Array.isArray(snapshot.evidence)) {
        return hold("SNAPSHOT_INVALID_OR_STALE");
      }
      const gates: { decision: EligibilityDecision; reason: string }[] = [];
      const add = (decision: EligibilityDecision, reason: string) => gates.push({ decision, reason });
      if (snapshot.learnerId !== principal.userId) add("REJECT", "OWNER_MISMATCH");
      // Values below describe simulated policy facts, not actual publication approvals.
      if (snapshot.content.dataLane !== "OPERATIONAL") add("HOLD", "SYNTHETIC_OR_UNKNOWN_CONTENT_BLOCKED");
      if (snapshot.content.reviewState !== "PUBLISHABLE" || snapshot.content.publicationStatus !== "PUBLISHABLE" || snapshot.content.rightsStatus !== "AUTHORIZED") {
        add("HOLD", "CONTENT_APPROVAL_INCOMPLETE");
      }
      const byKind = new Map<EvidenceKind, Record<string, unknown>[]>();
      const idCounts = new Map<string, number>();
      for (const value of snapshot.evidence) {
        if (!record(value) || !REQUIRED_MODEL_EVIDENCE.includes(value.kind as EvidenceKind)) {
          add("HOLD", "UNKNOWN_EVIDENCE"); continue;
        }
        const kind = value.kind as EvidenceKind;
        byKind.set(kind, [...(byKind.get(kind) ?? []), value]);
        if (text(value.evidenceId)) idCounts.set(value.evidenceId, (idCounts.get(value.evidenceId) ?? 0) + 1);
      }
      for (const kind of REQUIRED_MODEL_EVIDENCE) {
        const values = byKind.get(kind) ?? [];
        if (values.length !== 1) { add("HOLD", `${kind}:MISSING_OR_DUPLICATE`); continue; }
        const value = values[0];
        if (!text(value.evidenceId) || idCounts.get(value.evidenceId) !== 1 || !text(value.sourceRef) ||
            value.authority !== "SERVER_STUB" || value.snapshotId !== snapshot.snapshotId || value.learnerId !== principal.userId ||
            !sameTarget(value.target, requested) || !time(value.checkedAt) || value.checkedAt > snapshot.capturedAt ||
            !time(value.validFrom) || !time(value.validUntil) || value.validFrom > checkedAt || value.validUntil <= checkedAt ||
            !["ELIGIBLE", "HOLD", "REJECT"].includes(value.verdict as string)) {
          add("HOLD", `${kind}:UNVERIFIED_OR_STALE`); continue;
        }
        add(value.verdict as EligibilityDecision, `${kind}:${value.verdict}`);
      }
      return result(gates);
    } catch {
      return hold(controller.signal.aborted ? "MODEL_INTERRUPTED" : "MODEL_INPUT_UNAVAILABLE");
    } finally {
      clearTimeout(timeout);
      signal?.removeEventListener("abort", abort);
    }
  };
}
