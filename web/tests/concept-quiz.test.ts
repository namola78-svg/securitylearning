import { describe, expect, it } from "vitest";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";
import { getConceptQuizLink } from "@/lib/concept-quiz";

function data() {
  const value = loadCanonicalUiData();
  if (value.status !== "ready") throw new Error("Synthetic fixture unavailable");
  return value;
}

describe("concept to synthetic quiz navigation", () => {
  it("links each supported concept to its own existing question, including later catalogue entries", () => {
    const value = data();
    for (const [concept, question] of [["least-privilege", "q-1"], ["identity-authentication", "q-2"], ["input-validation", "q-3"], ["control-purpose", "q-4"], ["relational-data-model", "q-5"]]) {
      expect(getConceptQuizLink(value, concept)).toEqual({ href: `/quiz?question=${question}`, canonicalQuestionId: `question:demo.${question}` });
    }
  });
  it("does not replace an absent concept question with the first or a related question", () => {
    for (const concept of ["role-access", "access-review", "separation-duties", "secure-design", "unknown", "least-privilege?question=q-5"]) {
      expect(getConceptQuizLink(data(), concept)).toBeUndefined();
    }
    expect(getConceptQuizLink(loadCanonicalUiData("OPERATIONS"), "least-privilege")).toBeUndefined();
    expect(getConceptQuizLink({ ...data(), questions: [] }, "least-privilege")).toBeUndefined();
  });
  it("requires matching canonical concept, programme, prompt and choice order", () => {
    const value = data();
    const original = value.questions[0];
    for (const changed of [
      { ...original, conceptIds: [value.concepts[1].canonicalId] },
      { ...original, programmeId: "credential:unrelated" },
      { ...original, prompt: "Changed question" },
      { ...original, choices: [...original.choices].reverse() },
    ]) {
      expect(getConceptQuizLink({ ...value, questions: [changed] }, "least-privilege")).toBeUndefined();
    }
    expect(getConceptQuizLink({ ...value, credentials: [] }, "least-privilege")).toBeUndefined();
  });
});
