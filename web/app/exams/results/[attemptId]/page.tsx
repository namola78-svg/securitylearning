import { DemoResultReview } from "@/components/demo-result";
import { PageIntro } from "@/components/page-intro";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";
export const metadata = { title: "합성 데모 제출 결과", robots: { index: false, follow: false } };
export default async function DemoResultPage({ params }: { params: Promise<{ attemptId: string }> }) {
  const data = loadCanonicalUiData();
  if (data.status !== "ready") return <div className="page-wrap" role="alert"><h1>결과 자료를 사용할 수 없습니다</h1><p>{data.message}</p></div>;
  const { attemptId } = await params;
  return <div className="page-wrap"><PageIntro eyebrow="DEMO REVIEW" title="제출 결과와 해설" description="이 브라우저에서 서버에 제출한 합성 데모만 확인할 수 있습니다."/><div className="narrow-column"><DemoResultReview attemptId={attemptId} canonicalQuestionIds={data.questions.map(question => question.id)}/></div></div>;
}
