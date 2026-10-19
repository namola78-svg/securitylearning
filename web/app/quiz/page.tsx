import Link from "next/link";
import { QuizSession } from "@/components/learning-actions";
import { PageIntro } from "@/components/page-intro";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";
import { listQuizQuestions } from "@/lib/data";

export default async function QuizPage({ searchParams }: { searchParams: Promise<{ question?: string | string[] }> }) {
  const data = loadCanonicalUiData();
  if (data.status !== "ready") return <main className="page-wrap" role="alert"><h1>Quiz data unavailable</h1><p>{data.message}</p></main>;
  const requested = (await searchParams).question ?? listQuizQuestions()[0].id;
  // The URL selects a known public question only; it cannot supply content, choices or grading data.
  const selected = typeof requested === "string" ? listQuizQuestions().find(question => question.id === requested && data.questions.some(dto => dto.id === `question:demo.${question.id}`)) : undefined;
  return <div className="page-wrap"><PageIntro eyebrow="QUICK CHECK" title="쪽지시험" description="자체 제작한 DEMO 문항으로 개념을 확인하고 즉시 해설을 살펴봅니다."/><div className="narrow-column"><div className="demo-callout"><span className="icon-[lucide--triangle-alert]" aria-hidden="true"/><span>아래 문항은 실제 시험 문항이 아닌 합성 데모입니다.</span></div>{selected ? <QuizSession key={selected.id} canonicalQuestions={data.questions} initialQuestionId={selected.id}/> : <div role="alert"><p>요청한 합성 문항을 선택할 수 없습니다.</p><Link className="button button-secondary" href="/quiz">처음 문항으로 이동</Link></div>}</div></div>;
}
