import Link from "next/link";
import { readSearchReturn, type SearchNavigationParams } from "@/lib/search-navigation";
import { DemoHistoryList } from "@/components/demo-history";
import { ExamSession } from "@/components/learning-actions";
import { PageIntro } from "@/components/page-intro";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";
export default async function ExamsPage({ searchParams }: { searchParams?: Promise<SearchNavigationParams> }) {
  const data = loadCanonicalUiData();
  if (data.status !== "ready") return <main className="page-wrap" role="alert"><h1>Exam data unavailable</h1><p>{data.message}</p></main>;
  const searchHref = readSearchReturn((await searchParams)?.search, data.credentials.map(item => item.routeId));
  return <div className="page-wrap"><PageIntro eyebrow="PRACTICE MODE" title="모의고사" description="시험 흐름을 익히는 기본 인터페이스입니다. 모든 문항과 결과는 합성 데모입니다."/><div className="narrow-column">{searchHref && <p className="breadcrumbs"><Link className="text-link" href={searchHref}>검색 결과로 돌아가기</Link></p>}<div className="exam-disclaimer"><span className="icon-[lucide--shield-alert]" aria-hidden="true"/><div><strong>DEMO ONLY</strong><p>실제 자격 시험의 출제기준, 난이도 또는 합격 가능성을 나타내지 않습니다.</p></div></div><ExamSession canonicalQuestions={data.questions} searchHref={searchHref}/><DemoHistoryList searchHref={searchHref} canonicalQuestionIds={data.questions.map(question => question.id)}/></div></div>;
}
