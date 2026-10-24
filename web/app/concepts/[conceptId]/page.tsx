import Link from "next/link";
import { notFound } from "next/navigation";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ReviewAction } from "@/components/learning-actions";
import { readSearchReturn, withSearchReturn, type SearchNavigationParams } from "@/lib/search-navigation";
import { getConceptQuizLink } from "@/lib/concept-quiz";
import { getConcept, getCourse, listConcepts } from "@/lib/data";
import { loadCanonicalUiData, relationForDemoUi } from "@/lib/canonical/adapter";

export function generateStaticParams() { return listConcepts().map(({ id }) => ({ conceptId: id })); }

export default async function ConceptPage({ params, searchParams }: { params: Promise<{ conceptId: string }>; searchParams?: Promise<SearchNavigationParams> }) {
  const { conceptId } = await params;
  const canonical = loadCanonicalUiData();
  if (canonical.status !== "ready") return <main className="page-wrap" role="alert"><h1>Learning data unavailable</h1><p>{canonical.message}</p></main>;
  const concept = getConcept(conceptId);
  if (!concept) notFound();
  const canonicalConcept = canonical.concepts.find((item) => item.routeId === conceptId);
  if (!canonicalConcept) return <main className="page-wrap" role="alert"><h1>Concept unavailable</h1><p>The requested concept is not in the validated DEMO DTO set.</p></main>;
  const searchHref = readSearchReturn((await searchParams)?.search, canonical.credentials.map(item => item.routeId));
  const quiz = getConceptQuizLink(canonical, conceptId);
  const course = getCourse(concept.courseId);
  const relationHints = canonical.relations
    .filter((relation) => relation.anchorConceptId === canonicalConcept.canonicalId)
    .map((relation) => relationForDemoUi(relation))
    .filter((item) => item !== undefined);
  const relatedHints = relationHints.filter(({ relation }) => relation.relationType === "related");
  const prerequisiteHints = relationHints.filter(({ relation }) => relation.relationType === "prerequisiteOf");

  return <div className="page-wrap">
    <div className="breadcrumbs"><Link href="/">Home</Link><span>/</span><Link href={withSearchReturn(`/courses/${concept.courseId}`, searchHref)}>{course?.shortName}</Link><span>/</span><span>Concept lesson</span></div>
    {searchHref && <p className="breadcrumbs"><Link className="text-link" href={searchHref}>검색 결과로 돌아가기</Link></p>}
    <div className="concept-layout"><article>
      <div className="concept-heading"><Badge>{concept.unit}</Badge><Badge className="badge-demo">SYNTHETIC · DEMO</Badge><h1>{canonicalConcept.title}</h1><p className="lead">{concept.summary}</p><div className="concept-meta"><span className="icon-[lucide--book-open]" aria-hidden="true"/> {course?.name} <span>·</span> {canonicalConcept.canonicalId}</div></div>
      <Card className="theory-card"><p className="eyebrow">CORE IDEA · DEMO CONTENT</p><h2>Key theory</h2><p>{canonicalConcept.definition}</p></Card>
      <Card className="example-card"><div className="example-icon icon-[lucide--lightbulb]" aria-hidden="true"/><div><p className="eyebrow">EXAMPLE</p><h2>Illustrative example</h2><p>{concept.example}</p></div></Card>
      <Card className="theory-card"><section aria-labelledby="concept-quiz-title">
        <p className="eyebrow">QUICK CHECK · SYNTHETIC DEMO</p><h2 id="concept-quiz-title">이 개념 퀴즈</h2>
        {quiz ? <><p>읽은 내용을 합성 문항으로 확인해 보세요.</p><Link className="button button-primary" href={withSearchReturn(quiz.href, searchHref)} prefetch={false} data-canonical-question={quiz.canonicalQuestionId}>합성 퀴즈 풀기</Link></> : <p>이 개념에 연결된 합성 퀴즈가 아직 없습니다.</p>}
      </section></Card>
      <div className="learning-footer"><span className="muted small">Learning status is stored locally on this device.</span><ReviewAction conceptId={concept.id}/></div>
    </article><aside className="concept-side">
      <Card><p className="eyebrow">RELATED CONCEPTS · SYNTHETIC</p><h2>DEMO relationship hints</h2>{relatedHints.length ? <div className="related-list">{relatedHints.map(({ relation, concept: related }) => <Link key={relation.id} href={withSearchReturn(`/concepts/${related.routeId}`, searchHref)} className="related-item"><span className="related-node"/><span><strong>{related.title}</strong><small>DEMO · {relation.relationType} · {relation.direction}</small></span><span className="icon-[lucide--arrow-up-right]" aria-hidden="true"/></Link>)}</div> : <p className="muted small">No DEMO relationship hints.</p>}</Card>
      <Card><p className="eyebrow">PREREQUISITES · SYNTHETIC</p><h2>DEMO prerequisite hints</h2>{prerequisiteHints.length ? <div className="related-list">{prerequisiteHints.map(({ relation, concept: prerequisite }) => <Link key={relation.id} href={withSearchReturn(`/concepts/${prerequisite.routeId}`, searchHref)} className="related-item"><span className="related-node prerequisite-node"/><span><strong>{prerequisite.title}</strong><small>DEMO · prerequisiteOf · {relation.direction}</small></span><span className="icon-[lucide--arrow-up-right]" aria-hidden="true"/></Link>)}</div> : <p className="muted small">No DEMO prerequisite hints.</p>}</Card>
      <Link href="/ontology" className="ontology-link"><span className="icon-[lucide--network]" aria-hidden="true"/> View concept map <span className="icon-[lucide--arrow-right]" aria-hidden="true"/></Link>
    </aside></div>
    <div className="demo-footer"><span className="icon-[lucide--info]" aria-hidden="true"/><span>Local synthetic learning content only. Rights, official sources, and operational publication are not verified.</span></div>
  </div>;
}
