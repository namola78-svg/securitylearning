import { describe, expect, it } from "vitest";
import fixture from "@/lib/canonical/fixtures/slot02-integration-contract-v1.json";
import {
  CanonicalAdapterError,
  buildProgress,
  contentAccessDecision,
  isFreshProjection,
  loadCanonicalUiData,
  parseDto,
  relationAccessDecision,
  relationForDemoUi,
  routeCredentialDetail,
  routeCredentialId,
  toConceptView,
  validateRelation,
  validateProgressScope,
  validateStandardRange,
} from "@/lib/canonical/adapter";

describe("Canonical DTO v1 adapter", () => {
  it("parses every Slot 02 fixture DTO with the Draft 2020-12 schema", () => {
    const validDtos = [
      ["CredentialSummary", fixture.credentialSummaries[0]],
      ["CredentialDetail", fixture.credentialDetail],
      ["ExamStandardVersion", fixture.examStandardVersions[0]],
      ["ConceptSummary", fixture.conceptSummary],
      ["ConceptDetail", fixture.conceptDetail],
      ["ConceptRelation", fixture.conceptRelation],
      ["LearningContent", fixture.learningContent],
      ["Question", fixture.question],
      ["Explanation", fixture.explanation],
      ["LearningEvidence", fixture.learningEvidence],
      ["ConceptMasteryProjection", fixture.conceptMasteryProjection],
      ["SkillStateProjection", fixture.skillStateProjection],
      ["UserCredentialProgress", fixture.userCredentialProgress],
    ] as const;
    for (const [type, value] of validDtos) expect(() => parseDto(type, value)).not.toThrow();
  });

  it("rejects unsupported versions and missing required fields", () => {
    expect(() => parseDto("ConceptSummary", { ...fixture.conceptSummary, schemaVersion: "99" }))
      .toThrowError(CanonicalAdapterError);
    expect(() => parseDto("CredentialSummary", { ...fixture.credentialSummaries[0], kind: undefined }))
      .toThrowError(CanonicalAdapterError);
  });

  it("rejects malformed Concept IDs and unexpected fields", () => {
    expect(() => parseDto("ConceptSummary", { ...fixture.conceptSummary, id: "cred:concept-lookalike" }))
      .toThrowError(CanonicalAdapterError);
    expect(() => parseDto("ConceptSummary", { ...fixture.conceptSummary, clientApproved: true }))
      .toThrowError(CanonicalAdapterError);
  });

  it("keeps examination standard periods separate and rejects empty/reversed intervals", () => {
    const [first, second] = fixture.examStandardVersions.map((value) => parseDto("ExamStandardVersion", value));
    expect(first.id).not.toBe(second.id);
    expect(first.validTo).toBe("2027-01-01");
    expect(second.validFrom).toBe("2027-01-01");
    expect(() => validateStandardRange({ ...first, validTo: first.validFrom })).toThrowError(CanonicalAdapterError);
  });

  it("rejects unsupported relation types, invalid directions, and endpoint orientation mismatches", () => {
    expect(() => parseDto("ConceptRelation", { ...fixture.conceptRelation, relationType: "sameAs" }))
      .toThrowError(CanonicalAdapterError);
    expect(() => parseDto("ConceptRelation", { ...fixture.conceptRelation, direction: "SIDEWAYS" }))
      .toThrowError(CanonicalAdapterError);
    const reversed = parseDto("ConceptRelation", { ...fixture.conceptRelation, direction: "INCOMING" });
    expect(() => validateRelation(reversed, new Set([reversed.anchorConceptId, reversed.relatedConceptId])))
      .toThrowError(CanonicalAdapterError);
  });

  it("rejects unknown concept references and keeps unreviewed relations as DEMO hints only", () => {
    const relation = parseDto("ConceptRelation", fixture.conceptRelation);
    expect(() => validateRelation(relation, new Set([relation.anchorConceptId])))
      .toThrowError(CanonicalAdapterError);
    expect(relationAccessDecision(relation, "OPERATIONS").operationalAllowed).toBe(false);
    expect(relationAccessDecision(relation, "DEMO_SYNTHETIC").code).toBe("DEMO_HINT_ONLY_NOT_A_LEARNING_ASSERTION");
    expect(relationForDemoUi(relation, "OPERATIONS")).toBeUndefined();
  });

  it("keeps rights HOLD and synthetic content out of operational responses", () => {
    const content = parseDto("LearningContent", fixture.learningContent);
    expect(content.publicationStatus).toBe("HOLD");
    expect(content.rightsStatus).toBe("UNKNOWN");
    expect(contentAccessDecision(content, "OPERATIONS")).toMatchObject({ demoUiAllowed: false, operationalAllowed: false, code: "TRUSTED_SERVER_BOUNDARY_UNAVAILABLE" });
    expect(contentAccessDecision(content, "DEMO_SYNTHETIC")).toMatchObject({ demoUiAllowed: true, operationalAllowed: false, code: "DEMO_DISPLAY_ONLY_NOT_PUBLICATION_AUTHORIZED" });
    expect(contentAccessDecision({ ...content, dataLane: "OPERATIONAL" }, "DEMO_SYNTHETIC").demoUiAllowed).toBe(false);
    const spoofed = { ...content, publicationStatus: "PUBLISHABLE", rightsStatus: "AUTHORIZED", reviewState: "PUBLISHABLE" } as const;
    expect(contentAccessDecision(spoofed, "OPERATIONS").operationalAllowed).toBe(false);
  });

  it("maps seven routes to distinct candidate programme IDs without deriving IDs from labels", () => {
    const data = loadCanonicalUiData();
    expect(data.status).toBe("ready");
    if (data.status !== "ready") return;
    expect(data.credentials).toHaveLength(7);
    expect(new Set(data.credentials.map(({ canonicalId }) => canonicalId)).size).toBe(7);
    expect(routeCredentialId("sw-weakness")?.kind).toBe("program");
    expect(data.credentials.find(({ routeId }) => routeId === "sw-weakness")?.canonicalId)
      .toBe("prog:sw_weakness_diagnostician");
  });

  it("validates and resolves a v1 CredentialDetail for each programme route", () => {
    const data = loadCanonicalUiData();
    expect(data.status).toBe("ready");
    if (data.status !== "ready") return;
    expect(data.credentials).toHaveLength(7);
    for (const credential of data.credentials) {
      const detail = routeCredentialDetail(credential.routeId);
      expect(detail).toMatchObject({ canonicalId: credential.canonicalId, kind: credential.kind });
      expect(detail?.description.length).toBeGreaterThan(0);
      expect(detail?.examStandardVersionIds).toHaveLength(1);
    }
    expect(routeCredentialDetail("unknown-route")).toBeUndefined();
  });

  it("keeps progress scoped to a programme and its version", () => {
    const first = buildProgress("isms-p", ["concept:demo.least_privilege"]);
    const second = buildProgress("cppg", ["concept:demo.least_privilege"]);
    expect(first?.programmeId).not.toBe(second?.programmeId);
    expect(first?.scopeKey).not.toBe(second?.scopeKey);
    expect(first?.completedCount).toBe(1);
    expect(second?.completedCount).toBe(0);
    if (first) expect(() => validateProgressScope({ ...first, programmeId: "cred:cppg" })).toThrowError(CanonicalAdapterError);
    expect(() => validateProgressScope(fixture.userCredentialProgress)).not.toThrow();
  });

  it("keeps evidence separate from mastery projection data", () => {
    expect(() => parseDto("LearningEvidence", fixture.learningEvidence)).not.toThrow();
    expect(() => parseDto("ConceptMasteryProjection", fixture.conceptMasteryProjection)).not.toThrow();
    expect(() => parseDto("LearningEvidence", { ...fixture.learningEvidence, masteryEstimate: 0.8 }))
      .toThrowError(CanonicalAdapterError);
    expect("masteryEstimate" in fixture.learningEvidence).toBe(false);
    expect(fixture.conceptMasteryProjection.competenceClaim).toBe(false);
  });

  it("rejects dirty and stale generation projections", () => {
    const projection = fixture.conceptMasteryProjection;
    expect(isFreshProjection(projection, projection.inputGeneration)).toBe(true);
    expect(isFreshProjection(projection, projection.inputGeneration + 1)).toBe(false);
    expect(isFreshProjection({ ...projection, dirty: true }, projection.inputGeneration)).toBe(false);
  });

  it("resolves ontology concepts to existing lesson route aliases and separates ExamItem from Concept", () => {
    const data = loadCanonicalUiData();
    expect(data.status).toBe("ready");
    if (data.status !== "ready") return;
    const concept = data.concepts.find(({ routeId }) => routeId === "least-privilege");
    expect(concept?.canonicalId).toBe("concept:demo.least_privilege");
    expect(data.questions[0]).toMatchObject({ id: "question:demo.q-1", examItemId: null });
    expect(data.questions[0].conceptIds).toContain(concept?.canonicalId);
    const dtoLabel = toConceptView(parseDto("ConceptDetail", { ...fixture.conceptDetail, id: concept!.canonicalId, preferredLabel: "DTO-owned label", language: "en-US" }), "ko");
    expect(dtoLabel.label).toEqual({ kind: "translated", text: "DTO-owned label", language: "en-US" });
    expect(dtoLabel.definition).toBe(fixture.conceptDetail.definition);
    const untranslated = toConceptView(parseDto("ConceptDetail", { ...fixture.conceptDetail, id: concept!.canonicalId, preferredLabel: "Unmatched language label", language: "fr" }), "ko");
    expect(untranslated.label).toEqual({ kind: "untranslated", messageKey: "concept.labelUnavailable" });
    const englishUi = loadCanonicalUiData("DEMO_SYNTHETIC", "en");
    expect(englishUi.status).toBe("ready");
    if (englishUi.status === "ready") {
      expect(englishUi.concepts.find(({ routeId }) => routeId === "least-privilege")?.label)
        .toEqual({ kind: "translated", text: "최소 권한 원칙", language: "ko" });
    }
    expect(data.concepts.find(({ routeId }) => routeId === "least-privilege")?.canonicalId).toBe(concept!.canonicalId);
    expect(loadCanonicalUiData("OPERATIONS")).toMatchObject({ status: "error", code: "TRUSTED_SERVER_BOUNDARY_UNAVAILABLE" });
  });

  it("preserves the direction of every synthetic graph edge across the mapped credential routes", () => {
    const data = loadCanonicalUiData();
    expect(data.status).toBe("ready");
    if (data.status !== "ready") return;
    const conceptIds = new Set(data.concepts.map(({ canonicalId }) => canonicalId));
    const routeForId = new Map(data.concepts.map(({ canonicalId, routeId }) => [canonicalId, routeId]));
    const courseForRoute = new Map(data.concepts.map(({ routeId, courseId }) => [routeId, courseId]));
    for (const relation of data.relations) validateRelation(relation, conceptIds);
    const crossCredentialEdges = data.relationHints.filter(({ relation }) => {
      const anchorRoute = routeForId.get(relation.anchorConceptId);
      const relatedRoute = routeForId.get(relation.relatedConceptId);
      return anchorRoute && relatedRoute && courseForRoute.get(anchorRoute) !== courseForRoute.get(relatedRoute);
    });
    expect(crossCredentialEdges.length).toBeGreaterThan(0);
    expect(data.relations.every(({ dataLane, reviewState }) => dataLane === "SYNTHETIC" && reviewState === "PROPOSED")).toBe(true);
    expect(data.relations.every((relation) => relationAccessDecision(relation, "OPERATIONS").operationalAllowed === false)).toBe(true);
  });
});
