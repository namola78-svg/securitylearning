import { requireNegotiatedUiLocale } from "@/lib/locale";
import { getRequestUiLocale } from "@/lib/locale-request";

export default async function Loading() {
  const uiLocale = requireNegotiatedUiLocale(await getRequestUiLocale());
  const title = uiLocale === "en" ? "Loading learning materials" : "학습 자료를 불러오고 있어요";
  return <div lang={uiLocale} className="page-wrap" aria-live="polite"><p className="eyebrow">LOADING</p><h1>{title}</h1><div className="skeleton-line"/><div className="skeleton-line short"/></div>;
}
