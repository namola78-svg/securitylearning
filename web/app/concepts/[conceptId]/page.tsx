import Link from "next/link";
import { notFound } from "next/navigation";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ReviewAction } from "@/components/learning-actions";
import { getConcept, getCourse, listConcepts } from "@/lib/data";
import { loadCanonicalUiData, relationForDemoUi } from "@/lib/canonical/adapter";
import { ConceptLabel } from "@/components/concept-label";
import { getRequestUiLocale } from "@/lib/locale-request";
import { requireNegotiatedUiLocale } from "@/lib/locale";

export function generateStaticParams() { return listConcepts().map(({ id }) => ({ conceptId: id })); }

export default async function ConceptPage({ params }: { params: Promise<{ conceptId: string }> }) {
  const uiLocale = requireNegotiatedUiLocale(await getRequestUiLocale());
  const { conceptId } = await params;
  const canonical = loadCanonicalUiData("DEMO_SYNTHETIC", uiLocale);
  if (canonical.status !== "ready") return <main className="page-wrap" role="alert"><h1>Learning data unavailable</h1><p>{canonical.message}</p></main>;
  const concept = getConcept(conceptId);
  if (!concept) notFound();
  const canonicalConcept = canonical.concepts.find((item) => item.routeId === conceptId);
  if (!canonicalConcept) return <main className="page-wrap" role="alert"><h1>Concept unavailable</h1><p>The requested concept is not in the validated DEMO DTO set.</p></main>;
  const course = getCourse(concept.courseId);
  const relationHints = canonical.relations
    .filter((relation) => relation.anchorConceptId === canonicalConcept.canonicalId)
    .map((relation) => relationForDemoUi(relation, "DEMO_SYNTHETIC", uiLocale))
    .filter((item) => item !== undefined);
  const relatedHints = relationHints.filter(({ relation }) => relation.relationType === "related");
  const prerequisiteHints = relationHints.filter(({ relation }) => relation.relationType === "prerequisiteOf");

  return <div className="page-wrap">
    <div className="breadcrumbs"><Link href="/">Home</Link><span>/</span><Link href={`/courses/${concept.courseId}`}>{course?.shortName}</Link><span>/</span><span>Concept lesson</span></div>
    <div className="concept-layout"><article>
      <div className="concept-heading"><Badge>{concept.unit}</Badge><Badge className="badge-demo">SYNTHETIC · DEMO</Badge><h1><ConceptLabel label={canonicalConcept.label} uiLocale={uiLocale}/></h1><p className="lead">{concept.summary}</p><div className="concept-meta"><span className="icon-[lucide--book-open]" aria-hidden="true"/> {course?.name} <span>·</span> {canonicalConcept.canonicalId}</div></div>
      <Card className="theory-card"><p className="eyebrow">CORE IDEA · DEMO CONTENT</p><h2>Key theory</h2><p>{canonicalConcept.definition}</p></Card>
      <Card className="example-card"><div className="example-icon icon-[lucide--lightbulb]" aria-hidden="true"/><div><p className="eyebrow">EXAMPLE</p><h2>Illustrative example</h2><p>{concept.example}</p></div></Card>
      <div className="learning-footer"><span className="muted small">Learning status is stored locally on this device.</span><ReviewAction conceptId={concept.id}/></div>
    </article><aside className="concept-side">
      <Card><p className="eyebrow">RELATED CONCEPTS · SYNTHETIC</p><h2>DEMO relationship hints</h2>{relatedHints.length ? <div className="related-list">{relatedHints.map(({ relation, concept: related }) => <Link key={relation.id} href={`/concepts/${related.routeId}`} className="related-item"><span className="related-node"/><span><strong><ConceptLabel label={related.label} uiLocale={uiLocale}/></strong><small>DEMO · {relation.relationType} · {relation.direction}</small></span><span className="icon-[lucide--arrow-up-right]" aria-hidden="true"/></Link>)}</div> : <p className="muted small">No DEMO relationship hints.</p>}</Card>
      <Card><p className="eyebrow">PREREQUISITES · SYNTHETIC</p><h2>DEMO prerequisite hints</h2>{prerequisiteHints.length ? <div className="related-list">{prerequisiteHints.map(({ relation, concept: prerequisite }) => <Link key={relation.id} href={`/concepts/${prerequisite.routeId}`} className="related-item"><span className="related-node prerequisite-node"/><span><strong><ConceptLabel label={prerequisite.label} uiLocale={uiLocale}/></strong><small>DEMO · prerequisiteOf · {relation.direction}</small></span><span className="icon-[lucide--arrow-up-right]" aria-hidden="true"/></Link>)}</div> : <p className="muted small">No DEMO prerequisite hints.</p>}</Card>
      <Link href="/ontology" className="ontology-link"><span className="icon-[lucide--network]" aria-hidden="true"/> View concept map <span className="icon-[lucide--arrow-right]" aria-hidden="true"/></Link>
    </aside></div>
    <div className="demo-footer"><span className="icon-[lucide--info]" aria-hidden="true"/><span>Local synthetic learning content only. Rights, official sources, and operational publication are not verified.</span></div>
  </div>;
}
