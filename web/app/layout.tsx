import type { Metadata } from "next";
import "./globals.css";
import { SiteShell } from "@/components/site-shell";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";
import { getRequestUiLocale } from "@/lib/locale-request";
import { requireNegotiatedUiLocale } from "@/lib/locale";

export const metadata: Metadata = { title: "Security Learning — 보안·IT 학습 대시보드", description: "7개 보안·IT 학습 과정을 위한 합성 데이터 기반 로컬 MVP" };

export default async function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  const uiLocale = requireNegotiatedUiLocale(await getRequestUiLocale());
  const data = loadCanonicalUiData();
  const canonicalConceptIdsByRoute = data.status === "ready"
    ? Object.fromEntries(data.concepts.map(({ routeId, canonicalId }) => [routeId, canonicalId]))
    : null;
  return <html lang={uiLocale}><body><SiteShell canonicalConceptIdsByRoute={canonicalConceptIdsByRoute} uiLocale={uiLocale}>{children}</SiteShell></body></html>;
}
