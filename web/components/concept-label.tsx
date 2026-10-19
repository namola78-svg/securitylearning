import type { ConceptLabelView } from "@/lib/canonical/adapter";
import type { UiLocale } from "@/lib/locale";

export function conceptLabelText(label: ConceptLabelView, uiLocale: UiLocale): string {
  if (label.kind === "translated") return label.text;
  return uiLocale === "en" ? "Concept label unavailable." : "개념 이름을 표시할 수 없습니다.";
}

export function ConceptLabel({
  label,
  uiLocale,
  className,
}: {
  label: ConceptLabelView;
  uiLocale: UiLocale;
  className?: string;
}) {
  if (label.kind === "translated") {
    return <span className={className} lang={label.language}>{label.text}</span>;
  }
  return <span className={className} lang={uiLocale} data-label-state="untranslated">{conceptLabelText(label, uiLocale)}</span>;
}
