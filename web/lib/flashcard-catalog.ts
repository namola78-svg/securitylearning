import { listCourses, listConcepts, listFlashcards } from "@/lib/data";
import { validateFlashcardCatalog, resolveFlashcardBrowse as resolveBrowse, type FlashcardQuery } from "../../packages/learning-core/src/catalog";
export { validateFlashcardCatalog } from "../../packages/learning-core/src/catalog";
export type { Flashcard, FlashcardCatalog, FlashcardCatalogItem, FlashcardFilters, FlashcardQuery, FlashcardBrowse, SelectionIssue } from "../../packages/learning-core/src/catalog";
import type { FlashcardFilters } from "../../packages/learning-core/src/catalog";
export function getFlashcardCatalog() { return validateFlashcardCatalog(listCourses(), listConcepts(), listFlashcards()); }
export function resolveFlashcardBrowse(query: FlashcardQuery, catalog = getFlashcardCatalog()) { return resolveBrowse(query, catalog); }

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
