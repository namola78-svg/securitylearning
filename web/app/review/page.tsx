import { ReviewPanel } from "@/components/review-panel";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";

export default function ReviewPage() {
  const data = loadCanonicalUiData();
  if (data.status !== "ready") return <main className="page-wrap" role="alert"><h1>Review data unavailable</h1><p>{data.message}</p></main>;
  return <ReviewPanel canonicalConceptIdsByRoute={Object.fromEntries(data.concepts.map(({ routeId, canonicalId }) => [routeId, canonicalId]))}/>;
}
