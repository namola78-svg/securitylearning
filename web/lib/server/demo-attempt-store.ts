import "server-only";
import { createHash, randomUUID } from "node:crypto";
import type { DemoAnswer, DemoAttempt, DemoResult } from "@/lib/demo-assessment";
import { isDemoCreationToken } from "@/lib/demo-creation";
import { getDemoDefinition, type DemoDefinition } from "./demo-assessment-fixture";

class DemoErrorBase extends Error {
  constructor(readonly status: number, readonly code: string) { super(code); }
}
// The retained store can outlive a route module during Development reloads.
// Keep constructor identity process-local too; never classify errors by public fields.
const demoErrorGlobal = globalThis as typeof globalThis & { __securityLearningDemoErrorV1?: typeof DemoErrorBase };
export const DemoError = demoErrorGlobal.__securityLearningDemoErrorV1 ??= DemoErrorBase;
export type DemoError = InstanceType<typeof DemoError>;
type StoredAttempt = {
  owner: string; accessKey: string; definition: DemoDefinition; publicAttempt: DemoAttempt;
  expires: number; result?: DemoResult; signature?: string; creationHash?: string;
};
export const DEMO_TTL_MS = 30 * 60 * 1000;

export function createDemoAttemptStore({
  now = Date.now, id = randomUUID, definition = getDemoDefinition,
  capacity = 128, perOwner = 16, ttlMs = DEMO_TTL_MS,
}: {
  now?: () => number; id?: () => string; definition?: (id: string) => DemoDefinition | undefined;
  capacity?: number; perOwner?: number; ttlMs?: number;
} = {}) {
  const entries = new Map<string, StoredAttempt>();
  // At most one index per live attempt; retain neither the raw token nor expired indexes.
  const creations = new Map<string, string>();
  function prune() {
    const time = now();
    for (const [key, value] of entries) if (value.expires <= time) {
      if (value.creationHash) creations.delete(value.creationHash);
      entries.delete(key);
    }
  }
  function find(attemptId: string, accessKey: string | undefined) {
    prune();
    const entry = entries.get(attemptId);
    // Missing, expired and another browser's attempts have the same response.
    if (!accessKey || !entry || entry.accessKey !== accessKey) throw new DemoError(404, "ATTEMPT_UNAVAILABLE");
    // Recheck current canonical/rights eligibility before every read or submission.
    // A changed or withdrawn manifest must not reveal a cached result or grade stale items.
    try {
      const current = definition(entry.definition.assessmentId);
      if (!current || JSON.stringify(current) !== JSON.stringify(entry.definition)) throw new Error("Manifest changed");
    } catch { throw new DemoError(503, "DEMO_DATA_UNAVAILABLE"); }
    return entry;
  }
  // Trusted server callers choose keys; HTTP always mints an independent random key.
  function create(assessmentId: string, owner: string, accessKey = owner): DemoAttempt {
    let manifest: DemoDefinition | undefined;
    try { manifest = definition(assessmentId); } catch { throw new DemoError(503, "DEMO_DATA_UNAVAILABLE"); }
    if (!manifest) throw new DemoError(404, "ASSESSMENT_UNAVAILABLE");
    prune();
    if (entries.size >= capacity || [...entries.values()].filter(value => value.owner === owner).length >= perOwner) {
      throw new DemoError(503, "DEMO_CAPACITY_REACHED");
    }
    const time = now();
    const attempt: DemoAttempt = {
      attemptId: id(), assessmentId, title: manifest.title, createdAt: new Date(time).toISOString(),
      expiresAt: new Date(time + ttlMs).toISOString(), durationSeconds: manifest.durationSeconds,
      status: "in-progress",
      items: manifest.items.map(({ itemId, questionId, canonicalQuestionId, conceptId, prompt, options }) =>
        ({ itemId, questionId, canonicalQuestionId, conceptId, prompt, options: [...options] })),
    };
    entries.set(attempt.attemptId, { owner, accessKey, definition: structuredClone(manifest), publicAttempt: attempt, expires: time + ttlMs });
    return structuredClone(attempt);
  }
  return {
    create,
    createRecoverable(assessmentId: string, owner: string, accessKey: string, token: string) {
      if (!isDemoCreationToken(token)) throw new DemoError(400, "INVALID_CREATION_TOKEN");
      prune();
      const hash = createHash("sha256").update(token).digest("hex");
      const existingId = creations.get(hash);
      if (existingId) {
        const saved = entries.get(existingId)!;
        if (saved.publicAttempt.assessmentId !== assessmentId) throw new DemoError(409, "DEMO_CREATION_CONFLICT");
        const entry = find(existingId, saved.accessKey); // Recheck current canonical/rights eligibility.
        return { attempt: structuredClone(entry.publicAttempt), owner: entry.owner, accessKey: entry.accessKey, replayed: true };
      }
      // This synchronous section has no await: duplicate requests share one entry.
      const attempt = create(assessmentId, owner, accessKey);
      entries.get(attempt.attemptId)!.creationHash = hash;
      creations.set(hash, attempt.attemptId);
      return { attempt, owner, accessKey, replayed: false };
    },
    get(attemptId: string, accessKey: string | undefined): DemoAttempt | DemoResult {
      const entry = find(attemptId, accessKey);
      return structuredClone(entry.result ?? entry.publicAttempt);
    },
    submit(attemptId: string, accessKey: string | undefined, body: unknown): DemoResult {
      const entry = find(attemptId, accessKey);
      if (!isObject(body) || !exactKeys(body, ["assessmentId", "answers"]) || body.assessmentId !== entry.definition.assessmentId
        || !Array.isArray(body.answers) || body.answers.length !== entry.definition.items.length) {
        throw new DemoError(400, "INVALID_SUBMISSION");
      }
      const answers = new Map<string, DemoAnswer>();
      for (const answer of body.answers) {
        if (!isObject(answer) || !exactKeys(answer, ["itemId", "choice"]) || typeof answer.itemId !== "string" || answers.has(answer.itemId)) {
          throw new DemoError(400, "INVALID_SUBMISSION");
        }
        const item = entry.definition.items.find(item => item.itemId === answer.itemId);
        if (!item || (answer.choice !== null && (typeof answer.choice !== "number" || !Number.isInteger(answer.choice)
          || answer.choice < 0 || answer.choice >= item.options.length))) throw new DemoError(400, "INVALID_SUBMISSION");
        answers.set(answer.itemId, { itemId: answer.itemId, choice: answer.choice as number | null });
      }
      const ordered = entry.definition.items.map(item => answers.get(item.itemId)!);
      const signature = JSON.stringify(ordered);
      if (entry.result) {
        if (entry.signature !== signature) throw new DemoError(409, "ALREADY_SUBMITTED");
        return structuredClone(entry.result);
      }
      const items = entry.definition.items.map((item, index) => {
        const selectedChoice = ordered[index].choice;
        return { ...item, selectedChoice, outcome: selectedChoice === null ? "unanswered" as const
          : selectedChoice === item.correctChoice ? "correct" as const : "incorrect" as const };
      });
      entry.result = {
        attemptId, assessmentId: entry.definition.assessmentId, title: entry.definition.title,
        submittedAt: new Date(now()).toISOString(), expiresAt: entry.publicAttempt.expiresAt, status: "submitted",
        correct: items.filter(item => item.outcome === "correct").length, total: items.length, items,
        dataLane: "SYNTHETIC", publicationStatus: "HOLD", rightsStatus: "UNKNOWN", reviewState: "PROPOSED", competenceClaim: false,
      };
      entry.signature = signature;
      return structuredClone(entry.result);
    },
  };
}

export function isObject(value: unknown): value is Record<string, unknown> {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}
export function exactKeys(value: Record<string, unknown>, keys: string[]) {
  return Object.keys(value).length === keys.length && keys.every(key => Object.hasOwn(value, key));
}

// Explicitly process-local, bounded, expiring DEMO storage. Share across Next route chunks/HMR.
// A restart, another worker or another instance cannot recover these attempts.
const demoGlobal = globalThis as typeof globalThis & { __securityLearningDemoStoreV3?: ReturnType<typeof createDemoAttemptStore> };
export const demoAttemptStore = demoGlobal.__securityLearningDemoStoreV3 ??= createDemoAttemptStore();
