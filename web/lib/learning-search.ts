import type { AdapterFailure, CanonicalUiData, ProgrammeCatalogView } from "./canonical/adapter";

export type LearningSearchParams = Record<string, string | string[] | undefined>;
type CourseOption = { id: string; name: string };
export type LearningSearchItem = {
  id: string; kind: "course" | "concept"; title: string; description: string;
  courseId: string; courseName: string; canonicalId: string; href: string;
};
type SearchReady = {
  status: "ready"; query: string; course: string; error?: string;
  options: CourseOption[]; courses: LearningSearchItem[]; concepts: LearningSearchItem[];
};
const normalize = (text: string) => text.normalize("NFKC").toLowerCase().trim().replace(/\s+/g, " ");

// Consume only the existing validated DEMO views; questions, keys and local records are not indexed.
export function buildLearningSearch(
  data: CanonicalUiData | AdapterFailure,
  catalog: { status: "ready"; programmes: ProgrammeCatalogView[] } | AdapterFailure,
  params: LearningSearchParams,
): SearchReady | AdapterFailure {
  if (data.status !== "ready") return data;
  if (catalog.status !== "ready") return catalog;
  const eligible = catalog.programmes.filter(programme => data.credentials.some(credential =>
    credential.routeId === programme.routeId && credential.canonicalId === programme.canonicalId && credential.kind === programme.kind));
  const byCourse = new Map(eligible.map(programme => [programme.routeId, programme]));
  const options = eligible.map(programme => ({ id: programme.routeId, name: programme.name }));
  const rawQuery = params.q ?? "", rawCourse = params.course ?? "";
  const query = typeof rawQuery === "string" && rawQuery.length <= 100 ? rawQuery.trim() : "";
  const course = typeof rawCourse === "string" && byCourse.has(rawCourse) ? rawCourse : "";
  let error: string | undefined;
  if (Array.isArray(rawQuery) || Array.isArray(rawCourse)) error = "검색어와 과정은 각각 하나만 지정해 주세요.";
  else if (rawQuery.length > 100 || normalize(rawQuery).length > 100) error = "검색어를 100자 이내로 입력해 주세요.";
  else if (rawCourse && !byCourse.has(rawCourse)) error = "목록에 있는 과정을 선택해 주세요.";
  const base = { status: "ready" as const, query, course, options };
  // Invalid selectors must not silently broaden the result set.
  if (error) return { ...base, error, courses: [], concepts: [] };
  const tokens = normalize(query).split(" ").filter(Boolean);
  const matches = (item: LearningSearchItem) => (!course || item.courseId === course)
    && tokens.every(token => normalize(`${item.title} ${item.description} ${item.canonicalId} ${item.courseName}`).includes(token));
  const courses: LearningSearchItem[] = eligible.map(programme => ({
    id: programme.routeId, kind: "course", title: programme.name, description: programme.description,
    courseId: programme.routeId, courseName: programme.name, canonicalId: programme.canonicalId,
    href: `/courses/${encodeURIComponent(programme.routeId)}`,
  }));
  const concepts: LearningSearchItem[] = data.concepts.flatMap(concept => {
    const programme = byCourse.get(concept.courseId);
    if (!programme || concept.label.kind !== "translated") return [];
    return [{ id: concept.routeId, kind: "concept" as const, title: concept.title, description: concept.definition,
      courseId: concept.courseId, courseName: programme.name, canonicalId: concept.canonicalId,
      href: `/concepts/${encodeURIComponent(concept.routeId)}` }];
  });
  return { ...base, courses: courses.filter(matches), concepts: concepts.filter(matches) };
}
