// A short-lived creation recovery capability, never a URL or learning-state field.
export const DEMO_CREATION_HEADER = "X-Demo-Creation-Token";
export type DemoCreation = Readonly<{ assessmentId: string; token: string }>;
export const isDemoCreationToken = (value: unknown): value is string => typeof value === "string" && /^[0-9a-f]{64}$/.test(value);
export function newDemoCreation(assessmentId: string): DemoCreation {
  const bytes = globalThis.crypto.getRandomValues(new Uint8Array(32));
  return { assessmentId, token: Array.from(bytes, byte => byte.toString(16).padStart(2, "0")).join("") };
}
