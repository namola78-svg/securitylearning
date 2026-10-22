import fixture from "./fixtures/learning-demo.json";
import type { Course, Concept, Flashcard, SearchData, ProgrammeView } from "@securitylearning/contracts";
import { canonicalCourseAliases, validateFlashcardCatalog } from "@securitylearning/learning-core/catalog";

if (fixture.schemaVersion !== 1 || fixture.dataLane !== "SYNTHETIC" ||
  fixture.publicationStatus !== "HOLD" || fixture.rightsStatus !== "UNKNOWN" || fixture.reviewState !== "PROPOSED") {
  throw new Error("Synthetic demo metadata is unavailable");
}
export const courses: readonly Course[] = fixture.courses;
export const concepts: readonly Concept[] = fixture.concepts;
export const cards: readonly Flashcard[] = fixture.flashcards;
export const catalogue = validateFlashcardCatalog(courses, concepts, cards);
if (catalogue.status !== "ready") throw new Error("Synthetic catalogue is unavailable");
export const programmes: ProgrammeView[] = courses.flatMap(course => {
  const alias = canonicalCourseAliases.find(([id]) => id === course.id);
  return alias ? [{ routeId: course.id, canonicalId: alias[1], kind: alias[2], name: course.name, description: course.description }] : [];
});
export const searchData: SearchData = {
  status: "ready", credentials: programmes,
  concepts: concepts.map(concept => ({
    routeId: concept.id, canonicalId: `concept:demo.${concept.id.replaceAll("-", "_")}`,
    title: concept.title, definition: concept.definition, courseId: concept.courseId,
    label: { kind: "translated", text: concept.title, language: "ko" },
  })),
};
export function exactId(value: string | string[] | undefined): string | undefined {
  return typeof value === "string" && value.length <= 100 ? value : undefined;
}
