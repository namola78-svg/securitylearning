import { WrongAnswersPanel } from "@/components/wrong-answers-panel";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";

export default function WrongAnswersPage() {
  const data = loadCanonicalUiData();
  if (data.status !== "ready") return <main className="page-wrap" role="alert"><h1>Wrong-answer data unavailable</h1><p>{data.message}</p></main>;
  return <WrongAnswersPanel canonicalQuestionIds={data.questions.map(question => question.id)} canonicalConceptIdsByRoute={Object.fromEntries(data.concepts.map(({ routeId, canonicalId }) => [routeId, canonicalId]))}/>;
}
