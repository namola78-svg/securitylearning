import { ProgrammeCatalog } from "@/components/programme-catalog";
import { PageIntro } from "@/components/page-intro";
import { loadCanonicalProgrammeCatalog } from "@/lib/canonical/adapter";
import { listCourses } from "@/lib/data";

export default function ProgrammesPage() {
  const data = loadCanonicalProgrammeCatalog();
  if (data.status !== "ready") {
    return <main className="page-wrap" role="alert"><h1>Programme catalogue unavailable</h1><p>{data.message}</p></main>;
  }

  const demoCourses = new Map(listCourses().map((course) => [course.id, course]));
  const programmes = data.programmes.map((programme) => {
    const demo = demoCourses.get(programme.routeId);
    return {
      ...programme,
      category: demo?.category ?? "학습 트랙",
      demoProgress: demo?.progress ?? 0,
      demoStudied: demo?.studied ?? 0,
      demoLessons: demo?.lessons ?? 0,
    };
  });

  return <div className="page-wrap">
    <PageIntro eyebrow="PROGRAMME CATALOGUE · DEMO" title="7개 학습 트랙" description="자격 트랙과 교육 프로그램을 살펴보고 이름으로 검색할 수 있습니다." />
    <ProgrammeCatalog programmes={programmes} />
  </div>;
}
