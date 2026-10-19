import { Dashboard } from "@/components/dashboard";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";
export default function Home() {
  const data = loadCanonicalUiData();
  if (data.status !== "ready") return <main className="page-wrap" role="alert"><h1>Learning data unavailable</h1><p>{data.message}</p></main>;
  return <Dashboard canonicalConceptIdsByRoute={Object.fromEntries(data.concepts.map(({ routeId, canonicalId }) => [routeId, canonicalId]))} canonicalCredentialIdsByRoute={Object.fromEntries(data.credentials.map(({ routeId, canonicalId }) => [routeId, canonicalId]))}/>;
}
