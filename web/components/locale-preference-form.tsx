import type { UiLocale } from "@/lib/locale";

export function LocalePreferenceForm({ locale }: { locale: UiLocale }) {
  const english = locale === "en";
  return <form action="/locale" method="post" className="locale-preference-form flex items-center gap-2 text-sm" aria-label={english ? "Display language preference" : "화면 언어 설정"}>
    <label htmlFor="ui-locale">{english ? "Language" : "표시 언어"}</label>
    <select id="ui-locale" name="locale" defaultValue={locale} aria-label={english ? "Display language" : "표시 언어"} className="rounded-md border border-slate-300 bg-white px-2 py-1 text-slate-900">
      <option value="ko">한국어</option>
      <option value="en">English</option>
    </select>
    <button type="submit" className="rounded-md border border-slate-300 px-2 py-1">{english ? "Save" : "적용"}</button>
  </form>;
}
