import Link from "next/link";
import { requireNegotiatedUiLocale } from "@/lib/locale";
import { getRequestUiLocale } from "@/lib/locale-request";

export default async function NotFound() {
  const uiLocale = requireNegotiatedUiLocale(await getRequestUiLocale());
  const copy = uiLocale === "en"
    ? { title: "Learning material not found", description: "Check the address or choose an available course from the dashboard.", back: "Return to dashboard" }
    : { title: "학습 자료를 찾을 수 없어요", description: "주소를 확인하거나 대시보드에서 이용 가능한 과정을 선택해 주세요.", back: "대시보드로 돌아가기" };
  return <main lang={uiLocale} className="error-state"><span className="icon-[lucide--map-pin-off]" aria-hidden="true"/><p className="eyebrow">NOT FOUND</p><h1>{copy.title}</h1><p>{copy.description}</p><Link className="button" href="/">{copy.back}</Link></main>;
}
