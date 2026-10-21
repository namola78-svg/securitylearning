import { canonicalCourseRouteIds, courseRouteIdsMatch } from "@/lib/canonical/course-route-aliases";
import { listCourses, listFlashcards, listConcepts, type Concept, type Course } from "@/lib/data";

export type Flashcard = ReturnType<typeof listFlashcards>[number];
export type FlashcardCatalogItem = { card: Flashcard; concept: Concept; course: Course };
export type FlashcardCatalog = { status: "ready"; items: FlashcardCatalogItem[]; courses: readonly Course[]; units: string[] }
  | { status: "unavailable" };

export type FlashcardQuery = Record<string, string | string[] | undefined>;
export type FlashcardFilters = { courseId: string | null; unit: string | null; search: string };
export type SelectionIssue = "unknown-or-duplicate" | "outside-filter" | null;
export type FlashcardBrowse = {
  status: "ready";
  catalog: FlashcardCatalog & { status: "ready" };
  filters: FlashcardFilters;
  items: FlashcardCatalogItem[];
  selectedCardId: string | null;
  selectionIssue: SelectionIssue;
  filterIssue: boolean;
};

const MAX_SEARCH_LENGTH = 120;

export function validateFlashcardCatalog(
  courses: readonly Course[],
  concepts: readonly Concept[],
  cards: readonly Flashcard[],
): FlashcardCatalog {
  const courseIds = courses.map(({ id }) => id);
  if (!courseRouteIdsMatch(courseIds)) return { status: "unavailable" };

  const conceptById = new Map<string, Concept>();
  for (const concept of concepts) {
    if (!concept.id || conceptById.has(concept.id) || !courseIds.includes(concept.courseId)) {
      return { status: "unavailable" };
    }
    conceptById.set(concept.id, concept);
  }

  const courseById = new Map(courses.map((course) => [course.id, course]));
  const cardIds = new Set<string>();
  const items: FlashcardCatalogItem[] = [];
  for (const card of cards) {
    const concept = conceptById.get(card.conceptId);
    const course = concept ? courseById.get(concept.courseId) : undefined;
    if (!card.id || cardIds.has(card.id) || !concept || !course) return { status: "unavailable" };
    cardIds.add(card.id);
    items.push({ card, concept, course });
  }

  return {
    status: "ready",
    items,
    courses,
    units: [...new Set(items.map(({ concept }) => concept.unit))].sort((a, b) => a.localeCompare(b, "ko")),
  };
}

export function getFlashcardCatalog(): FlashcardCatalog {
  return validateFlashcardCatalog(listCourses(), listConcepts(), listFlashcards());
}

function singleValue(value: string | string[] | undefined): { value?: string; valid: boolean } {
  if (value === undefined) return { valid: true };
  if (typeof value !== "string") return { valid: false };
  return { value, valid: true };
}

export function resolveFlashcardBrowse(query: FlashcardQuery, catalog = getFlashcardCatalog()): FlashcardBrowse | { status: "unavailable" } {
  if (catalog.status !== "ready") return { status: "unavailable" };

  const rawCourse = singleValue(query.course);
  const rawUnit = singleValue(query.unit);
  const rawSearch = singleValue(query.q);
  const rawCard = singleValue(query.card);
  const courseId = rawCourse.value || null;
  const unit = rawUnit.value || null;
  const search = (rawSearch.value ?? "").trim();
  const normalizedSearch = search.normalize("NFKC").toLocaleLowerCase("ko-KR");
  const filterIssue = !rawCourse.valid || !rawUnit.valid || !rawSearch.valid
    || (courseId !== null && !canonicalCourseRouteIds().includes(courseId))
    || (unit !== null && !catalog.units.includes(unit))
    || search.length > MAX_SEARCH_LENGTH
    || normalizedSearch.length > MAX_SEARCH_LENGTH;
  const filters: FlashcardFilters = { courseId, unit, search };
  const needle = normalizedSearch;
  const items = filterIssue ? [] : catalog.items.filter(({ card, concept }) =>
    (courseId === null || concept.courseId === courseId)
    && (unit === null || concept.unit === unit)
    && (needle === "" || card.front.normalize("NFKC").toLocaleLowerCase("ko-KR").includes(needle)
      || concept.title.normalize("NFKC").toLocaleLowerCase("ko-KR").includes(needle)),
  );

  let selectedCardId: string | null = null;
  let selectionIssue: SelectionIssue = null;
  if (query.card === undefined) {
    selectedCardId = items[0]?.card.id ?? null;
  } else if (!rawCard.valid || !rawCard.value || !catalog.items.some(({ card }) => card.id === rawCard.value)) {
    selectionIssue = "unknown-or-duplicate";
  } else if (!items.some(({ card }) => card.id === rawCard.value)) {
    selectionIssue = "outside-filter";
  } else {
    selectedCardId = rawCard.value;
  }

  return { status: "ready", catalog, filters, items, selectedCardId, selectionIssue, filterIssue };
}

export function flashcardHref(filters: FlashcardFilters, cardId: string): string {
  const params = new URLSearchParams();
  if (filters.courseId) params.set("course", filters.courseId);
  if (filters.unit) params.set("unit", filters.unit);
  if (filters.search) params.set("q", filters.search);
  params.set("card", cardId);
  return `/flashcards?${params.toString()}`;
}

export function flashcardFilterHref(filters: FlashcardFilters): string {
  const params = new URLSearchParams();
  if (filters.courseId) params.set("course", filters.courseId);
  if (filters.unit) params.set("unit", filters.unit);
  if (filters.search) params.set("q", filters.search);
  const queryString = params.toString();
  return queryString ? `/flashcards?${queryString}` : "/flashcards";
}
