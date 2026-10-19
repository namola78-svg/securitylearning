import Ajv2020 from "ajv/dist/2020";
import addFormats from "ajv-formats";
import schema from "./integration-contract-v1.schema.json";
import { canonicalCourseAliases } from "./course-route-aliases";
import { concepts, courses, quizQuestions } from "@/lib/data";
import { DEFAULT_UI_LOCALE, selectConceptLabel, type UiLocale } from "@/lib/locale";

export const DTO_VERSION = "1" as const;
export type DataMode = "DEMO_SYNTHETIC" | "OPERATIONS";
export type RelationType = "broader" | "narrower" | "related" | "prerequisiteOf" | "implements" | "mitigates";
export type RelationDirection = "OUTGOING" | "INCOMING";

type SourceRef = {
  id: string; sourceKind: "SYNTHETIC"; title: string; url: null;
  version: string; locator: string; capturedAt: string; digestSha256: null;
};
type CredentialSummary = {
  dtoType: "CredentialSummary"; schemaVersion: "1"; id: string;
  kind: "credential" | "program"; displayName: string; authorityId: null;
  reviewState: "PROPOSED"; dataLane: "SYNTHETIC"; sourceRefs: SourceRef[];
};
type CredentialDetail = Omit<CredentialSummary, "dtoType"> & { dtoType: "CredentialDetail"; description: string; examStandardVersionIds: string[] };
type ExamStandardVersion = {
  dtoType: "ExamStandardVersion"; schemaVersion: "1"; id: string; programmeId: string;
  versionLabel: string; validFrom: string; validTo: string | null; capturedAt: string;
  reviewState: "PROPOSED"; dataLane: "SYNTHETIC"; sourceRefs: SourceRef[];
};
type ConceptSummary = {
  dtoType: "ConceptSummary"; schemaVersion: "1"; id: string; preferredLabel: string;
  language: string; reviewState: "PROPOSED"; dataLane: "SYNTHETIC"; sourceRefs: SourceRef[];
};
type ConceptDetail = Omit<ConceptSummary, "dtoType"> & { dtoType: "ConceptDetail"; definition: string };
type ConceptRelation = {
  dtoType: "ConceptRelation"; schemaVersion: "1"; id: string; relationContractVersion: number;
  relationContractDigest: string; relationType: RelationType; direction: RelationDirection;
  subjectId: string; objectId: string; anchorConceptId: string; relatedConceptId: string;
  confidence: null; validFrom: null; validTo: null; reviewState: "PROPOSED" | "PUBLISHABLE" | "SOURCE_VERIFIED" | "EXPERT_APPROVED" | "REJECTED" | "SUPERSEDED";
  dataLane: "SYNTHETIC" | "OPERATIONAL"; sourceRefs: SourceRef[];
};
type LearningContent = {
  dtoType: "LearningContent"; schemaVersion: "1"; id: string; contentKind: "lesson" | "question";
  title: string; programmeId: string; examStandardVersionId: string;
  publicationStatus: "HOLD" | "PUBLISHABLE" | "WITHDRAWN"; rightsStatus: "UNKNOWN" | "PENDING" | "AUTHORIZED" | "RESTRICTED" | "DENIED" | "EXPIRED";
  reviewState: "PROPOSED" | "PUBLISHABLE" | "SOURCE_VERIFIED" | "EXPERT_APPROVED" | "REJECTED" | "SUPERSEDED";
  dataLane: "SYNTHETIC" | "OPERATIONAL"; demoLabel: boolean; sourceRefs: SourceRef[];
};
export type Question = {
  dtoType: "Question"; schemaVersion: "1"; id: string; learningContentId: string;
  prompt: string; choices: string[]; examItemId: null; conceptIds: string[];
  examItemMappings: []; programmeId: string; examStandardVersionId: string;
  publicationStatus: "HOLD"; rightsStatus: "UNKNOWN"; reviewState: "PROPOSED";
  dataLane: "SYNTHETIC"; demoLabel: true; sourceRefs: SourceRef[];
};
type Explanation = { dtoType: "Explanation"; schemaVersion: "1"; [field: string]: unknown };
type LearningEvidence = {
  dtoType: "LearningEvidence"; schemaVersion: "1"; id: string; learnerId: string;
  eventKind: "RESPONSE"; conceptId: string; learningContentId: string; programmeId: string;
  programmeVersionId: string; occurredAt: string; recordedAt: string;
  evidenceState: "ACTIVE"; dataLane: "SYNTHETIC";
};
type ConceptMasteryProjection = {
  dtoType: "ConceptMasteryProjection"; schemaVersion: "1"; id: string; learnerId: string;
  conceptId: string; programmeId: string; programmeVersionId: string;
  masteryEstimate: number | null; confidence: number | null; evidenceCount: number;
  evidenceIds: string[]; inputGeneration: number; projectionVersion: string;
  computedAt: string; dirty: boolean; competenceClaim: false; dataLane: "SYNTHETIC";
};
type SkillStateProjection = {
  dtoType: "SkillStateProjection"; schemaVersion: "1"; id: string; learnerId: string;
  skillId: string; programmeId: string; programmeVersionId: string;
  stateEstimate: number | null; confidence: number | null; evidenceIds: string[];
  approvedMappingIds: string[]; inputGeneration: number; projectionVersion: string;
  computedAt: string; dirty: boolean; competenceClaim: false; dataLane: "SYNTHETIC";
};
export type UserCredentialProgress = {
  dtoType: "UserCredentialProgress"; schemaVersion: "1"; learnerId: string;
  programmeId: string; programmeVersionId: string; scopeKey: string;
  completedConceptIds: string[]; completedCount: number; totalConceptCount: number;
  updatedAt: string; dataLane: "SYNTHETIC";
};

export type CanonicalDto = CredentialSummary | CredentialDetail | ExamStandardVersion | ConceptSummary | ConceptDetail |
  ConceptRelation | LearningContent | Question | LearningEvidence | ConceptMasteryProjection |
  SkillStateProjection | UserCredentialProgress | Explanation;

export type CredentialView = { routeId: string; canonicalId: string; name: string; kind: CredentialSummary["kind"] };
export type CredentialDetailView = CredentialView & { description: string; examStandardVersionIds: string[] };
export type ProgrammeCatalogView = CredentialDetailView & {
  authorityId: null; reviewState: "PROPOSED"; dataLane: "SYNTHETIC";
};
export type ConceptLabelView =
  | { kind: "translated"; text: string; language: string }
  | { kind: "untranslated"; messageKey: "concept.labelUnavailable" };
export type ConceptView = { routeId: string; canonicalId: string; label: ConceptLabelView; definition: string; courseId: string };
export type RelationView = { relation: ConceptRelation; concept: ConceptView; label: "DEMO relationship hint" };
export type CanonicalUiData = {
  status: "ready"; mode: "DEMO_SYNTHETIC"; credentials: CredentialView[];
  concepts: ConceptView[]; relations: ConceptRelation[]; relationHints: RelationView[]; questions: Question[];
};
export type AdapterFailure = { status: "error"; code: string; message: string };

export class CanonicalAdapterError extends Error {
  constructor(readonly code: string, message: string) { super(message); this.name = "CanonicalAdapterError"; }
}

const ajv = new Ajv2020({ allErrors: true, strict: true });
addFormats(ajv);
ajv.addSchema(schema);
const validatorCache = new Map<string, ReturnType<typeof ajv.compile>>();

const typeToDefinition: Record<string, string> = {
  CredentialSummary: "credentialSummary", CredentialDetail: "credentialDetail", ExamStandardVersion: "examStandardVersion",
  ConceptSummary: "conceptSummary", ConceptDetail: "conceptDetail", ConceptRelation: "conceptRelation",
  LearningContent: "learningContent", Question: "question", LearningEvidence: "learningEvidence",
  ConceptMasteryProjection: "conceptMasteryProjection", SkillStateProjection: "skillStateProjection",
  UserCredentialProgress: "userCredentialProgress", Explanation: "explanation",
};

export function parseDto<K extends CanonicalDto["dtoType"]>(expectedType: K, value: unknown): Extract<CanonicalDto, { dtoType: K }>;
export function parseDto(expectedType: CanonicalDto["dtoType"], value: unknown): CanonicalDto {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    throw new CanonicalAdapterError("INVALID_DTO", "DTO must be an object.");
  }
  const dto = value as Record<string, unknown>;
  if (dto.schemaVersion !== DTO_VERSION) {
    throw new CanonicalAdapterError("UNSUPPORTED_DTO_VERSION", `Unsupported DTO version: ${String(dto.schemaVersion ?? "missing")}`);
  }
  if (dto.dtoType !== expectedType) {
    throw new CanonicalAdapterError("DTO_TYPE_MISMATCH", `Expected ${expectedType}.`);
  }
  const definition = typeToDefinition[expectedType];
  if (!definition) throw new CanonicalAdapterError("UNSUPPORTED_DTO_TYPE", `Unsupported DTO type: ${expectedType}`);
  let validate = validatorCache.get(expectedType);
  if (!validate) {
    validate = ajv.compile({ $ref: `${schema.$id}#/$defs/${definition}` });
    validatorCache.set(expectedType, validate);
  }
  if (!validate(value)) {
    throw new CanonicalAdapterError("SCHEMA_VALIDATION_FAILED", ajv.errorsText(validate.errors));
  }
  return value as CanonicalDto;
}

export function routeCredentialId(routeId: string): CredentialView | undefined {
  return credentialViews.find((credential) => credential.routeId === routeId);
}

export function routeCredentialDetail(routeId: string): CredentialDetailView | undefined {
  const summary = routeCredentialId(routeId);
  const detail = credentialDetailDtos.find((item) => item.id === summary?.canonicalId);
  if (!summary || !detail) return undefined;
  return { ...summary, description: detail.description, examStandardVersionIds: detail.examStandardVersionIds };
}

export function routeConceptId(canonicalId: string): string | undefined {
  return conceptRouteForCanonical.get(canonicalId);
}

const credentialViews: CredentialView[] = canonicalCourseAliases.flatMap(([routeId, canonicalId, kind]) => {
  const course = courses.find((item) => item.id === routeId);
  return course ? [{ routeId, canonicalId, name: course.name, kind }] : [];
});
const routeForConcept = new Map(concepts.map((concept) => [concept.id, `concept:demo.${concept.id.replaceAll("-", "_")}`]));
const conceptRouteForCanonical = new Map([...routeForConcept].map(([routeId, canonicalId]) => [canonicalId, routeId]));
const capturedAt = "2026-10-14T00:00:00Z";
const demoSource = (locator: string): SourceRef => ({
  id: "source:slot03-demo", sourceKind: "SYNTHETIC", title: "Slot 03 locally authored synthetic fixture",
  url: null, version: "1", locator, capturedAt, digestSha256: null,
});
const standards: ExamStandardVersion[] = credentialViews.map((credential) => ({
  dtoType: "ExamStandardVersion", schemaVersion: DTO_VERSION,
  id: `standard:demo.${credential.routeId.replaceAll("-", "_")}.v1`,
  programmeId: credential.canonicalId, versionLabel: "DEMO-LOCAL-v1", validFrom: "2026-01-01",
  validTo: null, capturedAt, reviewState: "PROPOSED", dataLane: "SYNTHETIC",
  sourceRefs: [demoSource(`fixture:standard:${credential.routeId}`)],
}));

const credentialDtos: CredentialSummary[] = credentialViews.map((credential) => ({
  dtoType: "CredentialSummary", schemaVersion: DTO_VERSION, id: credential.canonicalId,
  kind: credential.kind, displayName: credential.name, authorityId: null,
  reviewState: "PROPOSED", dataLane: "SYNTHETIC", sourceRefs: [demoSource(`fixture:programme:${credential.routeId}`)],
}));
const credentialDetailDtos: CredentialDetail[] = credentialViews.map((credential) => {
  const course = courses.find((item) => item.id === credential.routeId)!;
  const standard = standards.find((item) => item.programmeId === credential.canonicalId)!;
  return {
    dtoType: "CredentialDetail", schemaVersion: DTO_VERSION, id: credential.canonicalId,
    kind: credential.kind, displayName: credential.name, description: course.description,
    authorityId: null, reviewState: "PROPOSED", dataLane: "SYNTHETIC",
    sourceRefs: [demoSource(`fixture:programme-detail:${credential.routeId}`)],
    examStandardVersionIds: [standard.id],
  };
});
// The local concept fixture labels are authored in Korean; this is fixture metadata, not a default for arbitrary DTO text.
const demoConceptLabelLanguage = "ko";
const conceptDtos: ConceptDetail[] = concepts.map((concept) => ({
  dtoType: "ConceptDetail", schemaVersion: DTO_VERSION, id: routeForConcept.get(concept.id)!,
  preferredLabel: concept.title, language: demoConceptLabelLanguage, definition: concept.definition,
  reviewState: "PROPOSED", dataLane: "SYNTHETIC", sourceRefs: [demoSource(`fixture:concept:${concept.id}`)],
}));

function buildRelations(): ConceptRelation[] {
  const relations: ConceptRelation[] = [];
  const seen = new Set<string>();
  for (const concept of concepts) {
    const anchor = routeForConcept.get(concept.id)!;
    const hints: { route: string; type: RelationType; direction: RelationDirection }[] = [
      ...concept.related.map((route) => ({ route, type: "related" as const, direction: "OUTGOING" as const })),
      ...concept.prerequisites.map((route) => ({ route, type: "prerequisiteOf" as const, direction: "INCOMING" as const })),
    ];
    for (const hint of hints) {
      const related = routeForConcept.get(hint.route);
      if (!related || related === anchor) continue;
      const subjectId = hint.direction === "OUTGOING" ? anchor : related;
      const objectId = hint.direction === "OUTGOING" ? related : anchor;
      const identity = `${hint.type}:${subjectId}:${objectId}`;
      if (seen.has(identity)) continue;
      seen.add(identity);
      relations.push({
        dtoType: "ConceptRelation", schemaVersion: DTO_VERSION,
        id: `relation:demo.${relations.length + 1}`, relationContractVersion: 1,
        relationContractDigest: "synthetic-local-hint-no-canonical-contract-claim",
        relationType: hint.type, direction: hint.direction, subjectId, objectId,
        anchorConceptId: anchor, relatedConceptId: related, confidence: null,
        validFrom: null, validTo: null, reviewState: "PROPOSED", dataLane: "SYNTHETIC",
        sourceRefs: [demoSource(`fixture:relationship-hint:${concept.id}:${hint.route}`)],
      });
    }
  }
  return relations;
}

function makeQuestion(question: typeof quizQuestions[number], index: number): Question {
  const course = courses.find((item) => concepts.find((concept) => concept.id === question.conceptId)?.courseId === item.id)!;
  const credential = credentialViews.find((item) => item.routeId === course.id)!;
  const standard = standards.find((item) => item.programmeId === credential.canonicalId)!;
  return {
    dtoType: "Question", schemaVersion: DTO_VERSION, id: `question:demo.${question.id}`,
    learningContentId: `content:demo.question.${question.id}`, prompt: question.prompt,
    choices: question.options, examItemId: null,
    conceptIds: [routeForConcept.get(question.conceptId)!], examItemMappings: [],
    programmeId: credential.canonicalId, examStandardVersionId: standard.id,
    publicationStatus: "HOLD", rightsStatus: "UNKNOWN", reviewState: "PROPOSED",
    dataLane: "SYNTHETIC", demoLabel: true,
    sourceRefs: [demoSource(`fixture:question:${index + 1}`)],
  };
}
const questionDtos = quizQuestions.map(makeQuestion);

export const syntheticCanonicalData = {
  credentials: credentialDtos,
  standards,
  concepts: conceptDtos,
  relations: buildRelations(),
  contents: questionDtos.map((question) => ({
    dtoType: "LearningContent", schemaVersion: DTO_VERSION, id: question.learningContentId,
    contentKind: "question", title: "DEMO synthetic practice question",
    programmeId: question.programmeId, examStandardVersionId: question.examStandardVersionId,
    publicationStatus: "HOLD", rightsStatus: "UNKNOWN", reviewState: "PROPOSED",
    dataLane: "SYNTHETIC", demoLabel: true, sourceRefs: question.sourceRefs,
  } satisfies LearningContent)),
  questions: questionDtos,
};

export function validateRelation(relation: ConceptRelation, knownConceptIds: ReadonlySet<string>): void {
  if (relation.relationContractVersion !== 1 || !relation.relationContractDigest) {
    throw new CanonicalAdapterError("RELATION_CONTRACT_UNSUPPORTED", "Unknown relation contract.");
  }
  if (!knownConceptIds.has(relation.anchorConceptId) || !knownConceptIds.has(relation.relatedConceptId)) {
    throw new CanonicalAdapterError("UNKNOWN_CONCEPT_REFERENCE", "Relation endpoint does not exist.");
  }
  const expected = relation.direction === "OUTGOING"
    ? [relation.anchorConceptId, relation.relatedConceptId]
    : [relation.relatedConceptId, relation.anchorConceptId];
  if (relation.subjectId !== expected[0] || relation.objectId !== expected[1]) {
    throw new CanonicalAdapterError("RELATION_DIRECTION_INVALID", "Stored endpoints do not match relation direction.");
  }
}

export function validateStandardRange(standard: ExamStandardVersion): void {
  if (standard.validTo !== null && standard.validTo <= standard.validFrom) {
    throw new CanonicalAdapterError("EXAM_STANDARD_INTERVAL_INVALID", "validTo must be later than validFrom; the interval is half-open.");
  }
}

export function validateProgressScope(progress: Pick<UserCredentialProgress, "learnerId" | "programmeId" | "programmeVersionId" | "scopeKey" | "completedConceptIds" | "completedCount" | "totalConceptCount">): void {
  const expectedScope = `${progress.learnerId}|${progress.programmeId}|${progress.programmeVersionId}`;
  if (progress.scopeKey !== expectedScope || progress.completedCount !== progress.completedConceptIds.length || progress.completedCount > progress.totalConceptCount) {
    throw new CanonicalAdapterError("PROGRESS_SCOPE_INVALID", "Progress scope or aggregate counts do not match this programme/version record.");
  }
}

export function relationForDemoUi(relation: ConceptRelation, mode: DataMode = "DEMO_SYNTHETIC", locale: UiLocale = DEFAULT_UI_LOCALE): RelationView | undefined {
  if (mode !== "DEMO_SYNTHETIC" || relation.dataLane !== "SYNTHETIC" || relation.reviewState === "PUBLISHABLE") return undefined;
  const routeId = conceptRouteForCanonical.get(relation.relatedConceptId);
  const concept = concepts.find((item) => item.id === routeId);
  const conceptDto = conceptDtos.find((item) => item.id === relation.relatedConceptId);
  if (!concept || !conceptDto) return undefined;
  return { relation, concept: toConceptView(conceptDto, locale), label: "DEMO relationship hint" };
}

export function contentAccessDecision(record: LearningContent | Question, mode: DataMode) {
  if (mode === "OPERATIONS") return { demoUiAllowed: false, operationalAllowed: false, code: "TRUSTED_SERVER_BOUNDARY_UNAVAILABLE" } as const;
  if (record.dataLane !== "SYNTHETIC" || record.demoLabel !== true) return { demoUiAllowed: false, operationalAllowed: false, code: "DEMO_DATA_REQUIRED" } as const;
  return { demoUiAllowed: true, operationalAllowed: false, code: "DEMO_DISPLAY_ONLY_NOT_PUBLICATION_AUTHORIZED" } as const;
}

export function relationAccessDecision(relation: ConceptRelation, mode: DataMode) {
  if (mode === "OPERATIONS") return { demoUiAllowed: false, operationalAllowed: false, code: "TRUSTED_SERVER_BOUNDARY_UNAVAILABLE" } as const;
  if (relation.dataLane !== "SYNTHETIC") return { demoUiAllowed: false, operationalAllowed: false, code: "DEMO_DATA_REQUIRED" } as const;
  return { demoUiAllowed: true, operationalAllowed: false, code: "DEMO_HINT_ONLY_NOT_A_LEARNING_ASSERTION" } as const;
}

export function isFreshProjection(projection: { inputGeneration: number; dirty: boolean }, currentGeneration: number): boolean {
  return projection.dirty === false && projection.inputGeneration === currentGeneration;
}

export function buildProgress(courseId: string, completedConceptRouteIds: readonly string[], learnerId = "learner:local-demo"): UserCredentialProgress | undefined {
  const credential = credentialViews.find((item) => item.routeId === courseId);
  if (!credential) return undefined;
  const standard = standards.find((item) => item.programmeId === credential.canonicalId)!;
  const courseConceptIds = concepts.filter((item) => item.courseId === courseId).map((item) => routeForConcept.get(item.id)!);
  const completedConceptIds = [...new Set(completedConceptRouteIds.filter((id) => courseConceptIds.includes(id)))];
  return {
    dtoType: "UserCredentialProgress", schemaVersion: DTO_VERSION, learnerId,
    programmeId: credential.canonicalId, programmeVersionId: standard.id,
    scopeKey: `${learnerId}|${credential.canonicalId}|${standard.id}`,
    completedConceptIds, completedCount: completedConceptIds.length,
    totalConceptCount: courseConceptIds.length, updatedAt: capturedAt, dataLane: "SYNTHETIC",
  };
}

export function toConceptView(concept: ConceptDetail, locale: UiLocale = DEFAULT_UI_LOCALE): ConceptView {
  const routeId = conceptRouteForCanonical.get(concept.id);
  const routeConcept = concepts.find((item) => item.id === routeId);
  if (!routeId || !routeConcept) throw new CanonicalAdapterError("UNKNOWN_CONCEPT_REFERENCE", "Concept DTO does not resolve to a local demo route.");
  const selectedLabel = selectConceptLabel([{ text: concept.preferredLabel, language: concept.language }], locale).selectedLabel;
  return {
    routeId,
    canonicalId: concept.id,
    label: selectedLabel
      ? { kind: "translated", text: selectedLabel.text, language: selectedLabel.language }
      : { kind: "untranslated", messageKey: "concept.labelUnavailable" },
    definition: concept.definition,
    courseId: routeConcept.courseId,
  };
}

function assertBundle(): void {
  const credentials = credentialDtos.map((dto) => parseDto("CredentialSummary", dto));
  const credentialDetails = credentialDetailDtos.map((dto) => parseDto("CredentialDetail", dto));
  const standards = syntheticCanonicalData.standards.map((dto) => parseDto("ExamStandardVersion", dto));
  standards.forEach(validateStandardRange);
  const concepts = conceptDtos.map((dto) => parseDto("ConceptDetail", dto));
  const contents = syntheticCanonicalData.contents.map((dto) => parseDto("LearningContent", dto));
  const questions = questionDtos.map((dto) => parseDto("Question", dto));
  const credentialIds = new Set(credentials.map(({ id }) => id));
  const conceptIds = new Set(concepts.map(({ id }) => id));
  const standardIds = new Set(standards.map(({ id }) => id));
  if (credentialIds.size !== 7 || credentialDetails.length !== credentialIds.size || credentialDetails.some(({ id }) => !credentialIds.has(id)) || standards.some(({ programmeId }) => !credentialIds.has(programmeId))) {
    throw new CanonicalAdapterError("CREDENTIAL_MAPPING_INVALID", "Programme mapping is incomplete.");
  }
  for (const relation of syntheticCanonicalData.relations) {
    parseDto("ConceptRelation", relation);
    validateRelation(relation, conceptIds);
  }
  for (const content of contents) {
    if (!credentialIds.has(content.programmeId) || !standardIds.has(content.examStandardVersionId)) {
      throw new CanonicalAdapterError("CONTENT_REFERENCE_INVALID", "Content programme/version reference is invalid.");
    }
  }
  for (const question of questions) {
    parseDto("Question", question);
    if (!contents.some(({ id }) => id === question.learningContentId) || question.conceptIds.some((id) => !conceptIds.has(id))) {
      throw new CanonicalAdapterError("QUESTION_REFERENCE_INVALID", "Question references an unknown DTO.");
    }
  }
}

export function loadCanonicalUiData(mode: DataMode = "DEMO_SYNTHETIC", locale: UiLocale = DEFAULT_UI_LOCALE): CanonicalUiData | AdapterFailure {
  if (mode === "OPERATIONS") return { status: "error", code: "TRUSTED_SERVER_BOUNDARY_UNAVAILABLE", message: "Operational learning data is unavailable until a trusted server authorization boundary exists." };
  try {
    assertBundle();
    return {
      status: "ready", mode, credentials: credentialViews,
      concepts: conceptDtos.map((concept) => toConceptView(concept, locale)),
      relations: syntheticCanonicalData.relations,
      relationHints: syntheticCanonicalData.relations.map((relation) => relationForDemoUi(relation, mode, locale)).filter((item) => item !== undefined),
      questions: questionDtos,
    };
  } catch (error) {
    const failure = error instanceof CanonicalAdapterError ? error : new CanonicalAdapterError("CANONICAL_DATA_INVALID", "Canonical demo data could not be validated.");
    return { status: "error", code: failure.code, message: failure.message };
  }
}

export function loadCanonicalProgrammeCatalog(mode: DataMode = "DEMO_SYNTHETIC"):
  | { status: "ready"; mode: "DEMO_SYNTHETIC"; programmes: ProgrammeCatalogView[] }
  | AdapterFailure {
  const uiData = loadCanonicalUiData(mode);
  if (uiData.status !== "ready") return uiData;
  return {
    status: "ready",
    mode: uiData.mode,
    programmes: uiData.credentials.map((credential) => {
      const summary = credentialDtos.find((item) => item.id === credential.canonicalId)!;
      const detail = credentialDetailDtos.find((item) => item.id === credential.canonicalId)!;
      return {
        ...credential,
        description: detail.description,
        examStandardVersionIds: detail.examStandardVersionIds,
        authorityId: summary.authorityId,
        reviewState: summary.reviewState,
        dataLane: summary.dataLane,
      };
    }),
  };
}
