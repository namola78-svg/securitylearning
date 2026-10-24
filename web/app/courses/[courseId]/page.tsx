import Link from "next/link";
import { notFound } from "next/navigation";
import { readSearchReturn, withSearchReturn, type SearchNavigationParams } from "@/lib/search-navigation";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { conceptsForCourse, getCourse, listCourses } from "@/lib/data";
import { loadCanonicalUiData, routeCredentialDetail } from "@/lib/canonical/adapter";

export function generateStaticParams() { return listCourses().map(({ id }) => ({ courseId: id })); }

export default async function CoursePage({ params, searchParams }: { params: Promise<{ courseId: string }>; searchParams?: Promise<SearchNavigationParams> }) {
  const { courseId } = await params;
  const canonical = loadCanonicalUiData();
  if (canonical.status !== "ready") return <main className="page-wrap" role="alert"><h1>Learning data unavailable</h1><p>{canonical.message}</p></main>;
  const course = getCourse(courseId);
  if (!course) notFound();
  const credential = routeCredentialDetail(courseId);
  if (!credential) return <main className="page-wrap" role="alert"><h1>Programme unavailable</h1><p>No validated candidate detail DTO exists for this route.</p></main>;
  const searchHref = readSearchReturn((await searchParams)?.search, canonical.credentials.map(item => item.routeId));
  const lessons = conceptsForCourse(courseId).filter((concept) => canonical.concepts.some((item) => item.routeId === concept.id));
  return <div className="page-wrap">
    <div className="breadcrumbs"><Link href="/">Home</Link><span>/</span><span>Learning programme</span></div>
    {searchHref && <p className="breadcrumbs"><Link className="text-link" href={searchHref}>검색 결과로 돌아가기</Link></p>}
    <section className="course-hero"><div><Badge>{course.category}</Badge><h1>{credential.name}</h1><p>{credential.description}</p><p className="muted small canonical-id">Candidate {credential.kind} ID: <code>{credential.canonicalId}</code></p><p className="muted small canonical-id">DEMO standard version: <code>{credential.examStandardVersionIds.join(", ")}</code></p><div className="course-hero-progress"><Progress value={course.progress} label="Synthetic DEMO progress"/><span>{course.progress}% DEMO</span><span className="muted">{course.studied} / {course.lessons} synthetic items</span></div></div><div className="course-hero-mark mark-blue"><span className="icon-[lucide--shield-check]" aria-hidden="true"/></div></section>
    <div className="section-heading page-section-heading"><div><p className="eyebrow">COURSE CONTENT · DEMO</p><h2>Learning outline</h2><p className="muted small">Concept routes resolve through explicit synthetic Concept IDs.</p></div><Badge className="badge-outline">{lessons.length} DEMO concepts</Badge></div>
    {lessons.length ? <div className="lesson-list">{lessons.map((concept, index) => { const canonicalConcept = canonical.concepts.find((item) => item.routeId === concept.id)!; return <Card className="lesson-card" key={concept.id}><span className="lesson-number">{String(index + 1).padStart(2, "0")}</span><div className="lesson-copy"><span className="eyebrow canonical-id">{concept.unit} · {canonicalConcept.canonicalId}</span><h3>{canonicalConcept.title}</h3><p>{concept.summary}</p></div><Badge className="badge-demo">DEMO</Badge><Link className="button button-secondary lesson-link" href={withSearchReturn(`/concepts/${concept.id}`, searchHref)}>Open concept <span className="icon-[lucide--arrow-right]" aria-hidden="true"/></Link></Card>; })}</div> : <Card className="empty-state"><strong>No validated DEMO concepts are available.</strong><span>This route is kept unavailable until its synthetic DTO references validate.</span></Card>}
    <div className="demo-footer"><span className="icon-[lucide--info]" aria-hidden="true"/><span>Candidate programme IDs and all progress values here are synthetic demo data. They do not represent an official assessment or learner record.</span></div>
  </div>;
}
