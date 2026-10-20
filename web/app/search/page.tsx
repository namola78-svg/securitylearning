import Link from "next/link";
import { makeSearchHref, withSearchReturn } from "@/lib/search-navigation";
import { PageIntro } from "@/components/page-intro";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { loadCanonicalProgrammeCatalog, loadCanonicalUiData } from "@/lib/canonical/adapter";
import { buildLearningSearch, type LearningSearchItem, type LearningSearchParams } from "@/lib/learning-search";

export const metadata = { title: "과정·개념 검색", robots: { index: false, follow: false } };

function Results({ title, items, searchHref }: { title: string; items: LearningSearchItem[]; searchHref: string }) {
  return <section className="search-result-section" aria-label={`${title} 검색 결과`}>
    <h2>{title} <span className="muted small">{items.length}개</span></h2>
    {items.length ? <ul className="search-result-list">{items.map(item => <li key={item.canonicalId} className="card search-result">
      <p className="eyebrow">{item.kind === "course" ? "학습 과정" : item.courseName} · SYNTHETIC DEMO</p>
      <h3><Link className="text-link" href={withSearchReturn(item.href, searchHref)}>{item.title}</Link></h3>
      <p className="search-description">{item.description}</p>
      <p className="muted small canonical-id">{item.canonicalId}</p>
    </li>)}</ul> : <p className="muted">조건에 맞는 {title === "과정" ? "과정이" : "개념이"} 없습니다.</p>}
  </section>;
}

export default async function LearningSearchPage({ searchParams }: { searchParams: Promise<LearningSearchParams> }) {
  const result = buildLearningSearch(loadCanonicalUiData(), loadCanonicalProgrammeCatalog(), await searchParams);
  if (result.status !== "ready") return <div className="page-wrap" role="alert"><h1>검색 자료를 사용할 수 없습니다</h1><p>{result.message}</p></div>;
  const total = result.courses.length + result.concepts.length;
  const searchHref = makeSearchHref(result.query, result.course);
  return <div className="page-wrap search-page">
    <PageIntro eyebrow="LEARNING CATALOG" title="과정·개념 검색" description="합성 학습 자료의 이름과 설명에서 검색하고, 과정별로 좁혀 보세요."/>
    <form key={`${result.query}|${result.course}|${result.error ?? ""}`} action="/search" method="get" className="card learning-search-form" role="search" aria-label="학습 자료 검색">
      <div className="search-field"><label htmlFor="learning-query">검색어</label><Input id="learning-query" name="q" type="search" defaultValue={result.query} maxLength={100} placeholder="예: 최소 권한, ISMS-P" aria-describedby="search-help"/></div>
      <div className="search-field"><label htmlFor="learning-course">과정</label><select id="learning-course" name="course" defaultValue={result.course}><option value="">전체 과정</option>{result.options.map(option => <option key={option.id} value={option.id}>{option.name}</option>)}</select></div>
      <Button type="submit">검색</Button><Link className="text-link search-reset" href="/search">검색 초기화</Link>
      <p id="search-help" className="muted small">띄어 쓴 단어를 모두 포함하는 자료를 찾습니다. 검색어는 100자까지 입력할 수 있습니다.</p>
    </form>
    {result.error ? <div className="search-feedback" role="alert"><p>{result.error}</p><p>조건을 고쳐 검색하거나 검색 초기화를 선택해 주세요.</p></div> : <>
      <p className="search-feedback" role="status">검색 결과 {total}개 · 과정 {result.courses.length}개 · 개념 {result.concepts.length}개</p>
      {!total && <div className="card empty-state"><strong>검색 결과가 없습니다</strong><span>검색어를 줄이거나 전체 과정을 선택해 보세요.</span><Link className="text-link" href="/search">전체 자료 보기</Link></div>}
      <Results title="과정" items={result.courses} searchHref={searchHref}/><Results title="개념" items={result.concepts} searchHref={searchHref}/>
    </>}
    <p className="demo-footer">기존 합성 DEMO 자료만 검색합니다. 공식 출처·재사용 권리는 검증 전이며 게시 상태는 HOLD입니다.</p>
  </div>;
}
