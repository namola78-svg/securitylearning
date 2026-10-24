import { PageIntro } from "@/components/page-intro";
import { OntologyExplorer } from "@/components/ontology-explorer";
import { LocalePreferenceForm } from "@/components/locale-preference-form";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";
import { getRequestUiLocale } from "@/lib/locale-request";
import { requireNegotiatedUiLocale } from "@/lib/locale";

export default async function OntologyPage() {
  const data = loadCanonicalUiData();
  if (data.status !== "ready") return <main className="page-wrap" role="alert"><h1>학습 데이터를 표시할 수 없습니다</h1><p>{data.message}</p></main>;
  const uiLocale = requireNegotiatedUiLocale(await getRequestUiLocale());
  return <div className="page-wrap"><PageIntro eyebrow="개념 관계 지도 · DTO v1 후보" title="개념 지식지도" description="합성 개념 관계를 살펴보고 기존 학습 화면으로 이동할 수 있습니다."/><LocalePreferenceForm locale={uiLocale}/><OntologyExplorer data={data} uiLocale={uiLocale}/></div>;
}
