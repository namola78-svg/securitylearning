import { FlashcardSession } from "@/components/learning-actions";
import { PageIntro } from "@/components/page-intro";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";
export default function FlashcardsPage() {
  const data = loadCanonicalUiData();
  if (data.status !== "ready") return <main className="page-wrap" role="alert"><h1>Flashcard data unavailable</h1><p>{data.message}</p></main>;
  const canonicalConceptIds = Object.fromEntries(data.concepts.map(({ routeId, canonicalId }) => [routeId, canonicalId]));
  return <div className="page-wrap"><PageIntro eyebrow="ACTIVE RECALL" title="플래시카드" description="짧은 질문으로 핵심 개념을 떠올리고, 이해 여부를 기록해요."/><div className="narrow-column"><FlashcardSession canonicalConceptIds={canonicalConceptIds}/></div></div>;
}
