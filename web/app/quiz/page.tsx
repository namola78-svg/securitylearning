import { QuizSession } from "@/components/learning-actions";
import { PageIntro } from "@/components/page-intro";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";
export default function QuizPage() {
  const data = loadCanonicalUiData();
  if (data.status !== "ready") return <main className="page-wrap" role="alert"><h1>Quiz data unavailable</h1><p>{data.message}</p></main>;
  return <div className="page-wrap"><PageIntro eyebrow="QUICK CHECK" title="쪽지시험" description="자체 제작한 DEMO 문항으로 개념을 확인하고 즉시 해설을 살펴봅니다."/><div className="narrow-column"><div className="demo-callout"><span className="icon-[lucide--triangle-alert]" aria-hidden="true"/><span>아래 문항은 실제 시험 문항이 아닌 합성 데모입니다.</span></div><QuizSession canonicalQuestions={data.questions}/></div></div>;
}
