import Link from "next/link";
import { FlashcardSession } from "@/components/learning-actions";
import { PageIntro } from "@/components/page-intro";
import { getRequestUiLocale } from "@/lib/locale-request";
import { requireNegotiatedUiLocale, type UiLocale } from "@/lib/locale";
import { flashcardFilterHref, getFlashcardCatalog, resolveFlashcardBrowse, type FlashcardQuery } from "@/lib/flashcard-catalog";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";

const pageCopy: Record<UiLocale, { title: string; description: string; filters: string; course: string; allCourses: string; area: string; allAreas: string; search: string; searchPlaceholder: string; apply: string; reset: string; unavailable: string }> = {
  ko: { title: "플래시카드", description: "합성 데모 카드를 탐색하고, 복습 결과는 이 기기에만 저장해요.", filters: "카드 찾기", course: "자격과정", allCourses: "모든 과정", area: "영역", allAreas: "모든 영역", search: "질문 및 개념 제목 검색", searchPlaceholder: "질문 또는 개념 제목에서 검색", apply: "필터 적용", reset: "필터 초기화", unavailable: "카드 카탈로그를 안전하게 표시할 수 없습니다." },
  en: { title: "Flashcards", description: "Browse synthetic demo cards. Review results stay on this device.", filters: "Find cards", course: "Programme", allCourses: "All programmes", area: "Area", allAreas: "All areas", search: "Search questions and concept titles", searchPlaceholder: "Search questions or concept titles", apply: "Apply filters", reset: "Clear filters", unavailable: "The flashcard catalogue cannot be shown safely." },
};

export default async function FlashcardsPage({ searchParams }: { searchParams: Promise<FlashcardQuery> }) {
  const [query, localeResult] = await Promise.all([searchParams, getRequestUiLocale()]);
  const uiLocale = requireNegotiatedUiLocale(localeResult);
  const copy = pageCopy[uiLocale];
  const browse = resolveFlashcardBrowse(query, getFlashcardCatalog());
  const canonicalData = loadCanonicalUiData();

  if (browse.status !== "ready" || canonicalData.status !== "ready") {
    return <main className="page-wrap" role="alert"><h1>{copy.unavailable}</h1></main>;
  }

  const canonicalConceptIds = Object.fromEntries(canonicalData.concepts.map(({ routeId, canonicalId }) => [routeId, canonicalId]));
  const units = [...new Set(browse.catalog.items
    .filter(({ concept }) => !browse.filters.courseId || concept.courseId === browse.filters.courseId)
    .map(({ concept }) => concept.unit))].sort((left, right) => left.localeCompare(right, uiLocale));
  return <div className="page-wrap">
    <PageIntro eyebrow="SYNTHETIC DEMO" title={copy.title} description={copy.description} />
    <section className="card stack-md" aria-labelledby="flashcard-filter-title">
      <h2 id="flashcard-filter-title">{copy.filters}</h2>
      <form method="get" action="/flashcards" className="stack-sm">
        <label>{copy.course}
          <select name="course" defaultValue={browse.filters.courseId ?? ""}>
            <option value="">{copy.allCourses}</option>
            {browse.catalog.courses.map((course) => <option key={course.id} value={course.id} lang="ko">{course.shortName}</option>)}
          </select>
        </label>
        <label>{copy.area}
          <select name="unit" defaultValue={browse.filters.unit ?? ""}>
            <option value="">{copy.allAreas}</option>
            {units.map((unit) => <option key={unit} value={unit} lang="ko">{unit}</option>)}
          </select>
        </label>
        <label>{copy.search}
          <input type="search" name="q" defaultValue={browse.filters.search} maxLength={120} placeholder={copy.searchPlaceholder} />
        </label>
        <div className="row-actions"><button className="button button-primary" type="submit">{copy.apply}</button><Link className="button button-secondary" href={flashcardFilterHref({ courseId: null, unit: null, search: "" })}>{copy.reset}</Link></div>
      </form>
    </section>
    {browse.filterIssue && <p role="status">{uiLocale === "en" ? "One or more filters are invalid. Choose from the available options." : "필터 값이 올바르지 않습니다. 제공된 항목에서 선택해 주세요."}</p>}
    <div className="narrow-column">
      <FlashcardSession
        key={`${browse.filters.courseId ?? ""}|${browse.filters.unit ?? ""}|${browse.filters.search}|${browse.selectedCardId ?? ""}`}
        cards={browse.items}
        selectedCardId={browse.selectedCardId}
        selectionIssue={browse.selectionIssue}
        filters={browse.filters}
        canonicalConceptIds={canonicalConceptIds}
        uiLocale={uiLocale}
        showCatalog
      />
    </div>
  </div>;
}
