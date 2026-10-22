import type { AdapterFailure, CanonicalUiData, ProgrammeCatalogView } from "./canonical/adapter";
import { searchLearning, type LearningSearchItem as CoreItem, type LearningSearchParams } from "../../packages/learning-core/src/search";
export type { LearningSearchParams } from "../../packages/learning-core/src/search";
export type LearningSearchItem = CoreItem & { href: string };
const link = (item: CoreItem): LearningSearchItem => ({ ...item,
  href: `/${item.kind === "course" ? "courses" : "concepts"}/${encodeURIComponent(item.id)}` });
export function buildLearningSearch(data: CanonicalUiData | AdapterFailure,
  catalog: { status: "ready"; programmes: ProgrammeCatalogView[] } | AdapterFailure, params: LearningSearchParams) {
  const result = searchLearning(data, catalog, params);
  return result.status === "ready" ? { ...result, courses: result.courses.map(link), concepts: result.concepts.map(link) } : result;
}
