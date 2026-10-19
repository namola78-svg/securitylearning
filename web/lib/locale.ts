export const SUPPORTED_UI_LOCALES = ["ko", "en"] as const;
export type UiLocale = (typeof SUPPORTED_UI_LOCALES)[number];
export const DEFAULT_UI_LOCALE = "ko" satisfies UiLocale;

export type NegotiationOutcome =
  | "SUPPORTED_LOCALE_SELECTED"
  | "PRODUCT_DEFAULT_SELECTED"
  | "NO_ACCEPTABLE_LOCALE";
export type LocaleNegotiationResult =
  | { outcome: "SUPPORTED_LOCALE_SELECTED"; locale: UiLocale; reason: string }
  | { outcome: "PRODUCT_DEFAULT_SELECTED"; locale: typeof DEFAULT_UI_LOCALE; reason: string }
  | { outcome: "NO_ACCEPTABLE_LOCALE"; locale: null; reason: string };

export type LocalizedLabel = { text: string; language: string };
type LanguageRange = { range: string; quality: number; order: number; sourceMember: string };
type CandidateExclusion = "ALLOWED" | "EXCLUDED" | "UNRESOLVED_OVERLAP";

const BASIC_LANGUAGE_RANGE = /^(?:\*|[A-Za-z]{1,8}(?:-[A-Za-z0-9]{1,8})*)$/;
const Q_VALUE = /^(?:0(?:\.[0-9]{0,3})?|1(?:\.0{0,3})?)$/;
const GRANDFATHERED_LANGUAGE_TAGS = new Set([
  "en-gb-oed", "i-ami", "i-bnn", "i-default", "i-enochian", "i-hak", "i-klingon", "i-lux",
  "i-mingo", "i-navajo", "i-pwn", "i-tao", "i-tay", "i-tsu", "sgn-be-fr", "sgn-be-nl",
  "sgn-ch-de", "art-lojban", "cel-gaulish", "no-bok", "no-nyn", "zh-guoyu", "zh-hakka",
  "zh-min", "zh-min-nan", "zh-xiang",
]);

function isAscii(value: string): boolean {
  for (const character of value) {
    if (character.codePointAt(0)! > 0x7f) return false;
  }
  return true;
}

function asciiAlpha(value: string): boolean { return value.length > 0 && /^[A-Za-z]+$/.test(value); }
function asciiDigit(value: string): boolean { return value.length > 0 && /^[0-9]+$/.test(value); }
function asciiAlphanum(value: string): boolean { return value.length > 0 && /^[A-Za-z0-9]+$/.test(value); }

/** RFC 5646 syntax validation only. Registry membership remains deferred. */
export function isWellFormedLanguageTag(tag: unknown): tag is string {
  if (typeof tag !== "string" || !tag || !isAscii(tag)) return false;
  const parts = tag.split("-");
  if (parts.some((part) => !part || part.length > 8 || !asciiAlphanum(part))) return false;
  const normalized = parts.map((part) => part.toLowerCase());
  if (GRANDFATHERED_LANGUAGE_TAGS.has(normalized.join("-"))) return true;
  if (normalized[0] === "x") return normalized.length > 1;

  const primary = normalized[0];
  let index = 1;
  if (asciiAlpha(primary) && primary.length >= 2 && primary.length <= 3) {
    let extlangCount = 0;
    while (index < normalized.length && normalized[index].length === 3 && asciiAlpha(normalized[index]) && extlangCount < 3) {
      index += 1; extlangCount += 1;
    }
  } else if (!(asciiAlpha(primary) && primary.length >= 4 && primary.length <= 8)) return false;

  if (index < normalized.length && normalized[index].length === 4 && asciiAlpha(normalized[index])) index += 1;
  if (index < normalized.length && ((normalized[index].length === 2 && asciiAlpha(normalized[index])) || (normalized[index].length === 3 && asciiDigit(normalized[index])))) index += 1;

  const variants = new Set<string>();
  while (index < normalized.length) {
    const part = normalized[index];
    const variant = (part.length >= 5 && part.length <= 8) || (part.length === 4 && asciiDigit(part[0]));
    if (!variant) break;
    if (variants.has(part)) return false;
    variants.add(part); index += 1;
  }

  const singletons = new Set<string>();
  while (index < normalized.length && normalized[index].length === 1 && normalized[index] !== "x") {
    const singleton = normalized[index];
    if (singletons.has(singleton)) return false;
    singletons.add(singleton); index += 1;
    const start = index;
    while (index < normalized.length && normalized[index].length >= 2 && normalized[index].length <= 8) index += 1;
    if (index === start) return false;
  }
  if (index < normalized.length && normalized[index] === "x") {
    index += 1;
    if (index === normalized.length) return false;
    index = normalized.length;
  }
  return index === normalized.length;
}

function parseRange(value: string): string | undefined {
  const range = value.trim();
  return BASIC_LANGUAGE_RANGE.test(range) ? range : undefined;
}

function truncateLookupRange(range: string): string | undefined {
  const parts = range.split("-");
  parts.pop();
  if (parts.length > 0 && parts[parts.length - 1].length === 1) parts.pop();
  return parts.length > 0 ? parts.join("-") : undefined;
}

/** RFC 4647 Lookup over an ordered, finite set of available language tags. */
export function lookupLanguageRange(range: string, available: readonly string[]): string | undefined {
  const parsed = parseRange(range);
  if (!parsed || parsed === "*") return undefined;
  let candidate = parsed.toLowerCase();
  while (candidate) {
    const match = available.find((tag) => tag.toLowerCase() === candidate);
    if (match) return match;
    const truncated = truncateLookupRange(candidate);
    if (!truncated) return undefined;
    candidate = truncated;
  }
  return undefined;
}

function parseAcceptLanguage(value: string | null | undefined): LanguageRange[] {
  if (!value?.trim()) return [];
  const ranges: LanguageRange[] = [];
  value.split(",").forEach((entry, order) => {
    const [rawRange, ...parameters] = entry.split(";");
    const range = parseRange(rawRange ?? "");
    if (!range || parameters.length > 1) return;
    let quality = 1;
    if (parameters.length === 1) {
      const parameter = parameters[0].trim();
      const match = /^q=(.*)$/i.exec(parameter);
      if (!match || !Q_VALUE.test(match[1])) return;
      quality = Number(match[1]);
    }
    ranges.push({ range: range.toLowerCase(), quality, order, sourceMember: entry });
  });
  return ranges.sort((left, right) => right.quality - left.quality || left.order - right.order);
}

export class LocalePolicyUnresolvedError extends Error {
  readonly code = "OVERLAPPING_LANGUAGE_RANGES_UNRESOLVED";
  constructor(message: string) { super(`${"OVERLAPPING_LANGUAGE_RANGES_UNRESOLVED"}: ${message}`); this.name = "LocalePolicyUnresolvedError"; }
}

function lookupSupported(languageRange: string): UiLocale | undefined {
  return lookupLanguageRange(languageRange, SUPPORTED_UI_LOCALES) as UiLocale | undefined;
}

/** Product exclusion rule: map q=0 ranges through Lookup against ko/en. */
export function classifyCandidateExclusion(
  candidateLocale: UiLocale,
  positiveRanges: readonly LanguageRange[],
  zeroQualityRanges: readonly LanguageRange[],
): CandidateExclusion {
  const zeroMatches = zeroQualityRanges.some(({ range }) => range === "*" || lookupSupported(range) === candidateLocale);
  if (!zeroMatches) return "ALLOWED";
  const positiveMatches = positiveRanges.some(({ range }) => range !== "*" && lookupSupported(range) === candidateLocale);
  return positiveMatches ? "UNRESOLVED_OVERLAP" : "EXCLUDED";
}

function selected(locale: UiLocale, reason: string): LocaleNegotiationResult {
  return { outcome: "SUPPORTED_LOCALE_SELECTED", locale, reason };
}
function defaulted(reason: string): LocaleNegotiationResult {
  return { outcome: "PRODUCT_DEFAULT_SELECTED", locale: DEFAULT_UI_LOCALE, reason };
}
function unacceptable(reason: string): LocaleNegotiationResult {
  return { outcome: "NO_ACCEPTABLE_LOCALE", locale: null, reason };
}

function checkOverlaps(positiveRanges: readonly LanguageRange[], zeroQualityRanges: readonly LanguageRange[]): void {
  for (const candidate of SUPPORTED_UI_LOCALES) {
    if (classifyCandidateExclusion(candidate, positiveRanges, zeroQualityRanges) !== "UNRESOLVED_OVERLAP") continue;
    const positive = positiveRanges.find(({ range }) => range !== "*" && lookupSupported(range) === candidate)!;
    const denied = zeroQualityRanges.find(({ range }) => range === "*" || lookupSupported(range) === candidate)!;
    throw new LocalePolicyUnresolvedError(`candidate '${candidate}'; positive header member '${positive.sourceMember}'; q=0 header member '${denied.sourceMember}'`);
  }
}

function lookupHeader(positiveRanges: readonly LanguageRange[], excluded: ReadonlySet<UiLocale>): UiLocale | undefined {
  for (const [index, entry] of positiveRanges.entries()) {
    if (entry.range === "*") {
      if (index !== positiveRanges.length - 1) continue;
      const candidates: readonly UiLocale[] = [DEFAULT_UI_LOCALE, ...SUPPORTED_UI_LOCALES];
      return candidates.find((locale) => !excluded.has(locale));
    }
    const match = lookupSupported(entry.range);
    if (match && !excluded.has(match)) return match;
  }
  return undefined;
}

export function negotiateUiLocale(
  explicitPreference: string | null | undefined,
  acceptLanguage: string | null | undefined,
): LocaleNegotiationResult {
  if (explicitPreference != null && typeof explicitPreference !== "string") throw new TypeError("explicit preference must be a string or null");
  let malformedExplicit = false;
  if (explicitPreference != null) {
    if (isWellFormedLanguageTag(explicitPreference)) {
      const normalized = explicitPreference.toLowerCase();
      if ((SUPPORTED_UI_LOCALES as readonly string[]).includes(normalized)) return selected(normalized as UiLocale, "EXPLICIT_SUPPORTED");
      return defaulted("EXPLICIT_UNSUPPORTED_DEFAULT");
    }
    malformedExplicit = true;
  }

  const ranges = parseAcceptLanguage(acceptLanguage);
  const positiveRanges = ranges.filter(({ quality }) => quality > 0);
  const zeroQualityRanges = ranges.filter(({ quality }) => quality === 0);
  const hasQ0 = zeroQualityRanges.length > 0;
  const exclusions = new Set(SUPPORTED_UI_LOCALES.filter((locale) => classifyCandidateExclusion(locale, [], zeroQualityRanges) === "EXCLUDED"));
  if (hasQ0) checkOverlaps(positiveRanges, zeroQualityRanges);
  if (hasQ0 && positiveRanges.length === 0) {
    return unacceptable(ranges.some(({ range }) => range === "*") ? "Q0_WILDCARD_EXCLUDES_ALL" : "NO_POSITIVE_LANGUAGE_RANGE");
  }

  const match = lookupHeader(positiveRanges, hasQ0 ? exclusions : new Set());
  if (match) return selected(match, malformedExplicit ? "MALFORMED_EXPLICIT_ACCEPT_LANGUAGE_LOOKUP" : "ACCEPT_LANGUAGE_LOOKUP");
  if (hasQ0) return unacceptable("NO_PERMITTED_SUPPORTED_LOCALE");
  if (malformedExplicit) return defaulted("MALFORMED_EXPLICIT_DEFAULT");
  if (acceptLanguage == null) return defaulted("DEFAULT_NO_HEADER");
  return defaulted("DEFAULT_NO_MATCH");
}

export class LocaleNegotiationBoundaryError extends Error {
  constructor(readonly code: "NO_ACCEPTABLE_LOCALE" | "OVERLAPPING_LANGUAGE_RANGES_UNRESOLVED") {
    super(code); this.name = "LocaleNegotiationBoundaryError";
  }
}

/** Compatibility guard for existing non-null render APIs; never invents a locale. */
export function requireNegotiatedUiLocale(result: LocaleNegotiationResult): UiLocale {
  if (result.outcome === "NO_ACCEPTABLE_LOCALE") throw new LocaleNegotiationBoundaryError(result.outcome);
  return result.locale;
}

function regionalTagForBase(tag: string, base: UiLocale): boolean {
  const parts = tag.split("-");
  if (parts[0].toLowerCase() !== base) return false;
  for (const part of parts.slice(1)) {
    if (part.length === 1) return false;
    if ((part.length === 2 && asciiAlpha(part)) || (part.length === 3 && asciiDigit(part))) return true;
  }
  return false;
}

function selectForLocale(labels: readonly LocalizedLabel[], locale: UiLocale): LocalizedLabel | undefined {
  const exact = labels.find(({ language }) => language.toLowerCase() === locale);
  if (exact) return exact;
  return labels.filter(({ language }) => regionalTagForBase(language, locale)).slice().sort((left, right) => {
    const a = left.language.toLowerCase(); const b = right.language.toLowerCase();
    return a < b ? -1 : a > b ? 1 : 0;
  })[0];
}

export type LabelSelectionReason = "PREFERRED_LOCALE_LOOKUP" | "PREFERRED_LOCALE_REGIONAL" | "OTHER_LOCALE_LOOKUP" | "OTHER_LOCALE_REGIONAL" | "NO_ELIGIBLE_LABEL" | "NO_SUPPORTED_LANGUAGE_LABEL";
export type LabelSelection = { selectedLabel: LocalizedLabel | null; reason: LabelSelectionReason };

export function selectConceptLabel(labels: readonly LocalizedLabel[], effectiveLocale: UiLocale): LabelSelection {
  const seen = new Set<string>();
  for (const label of labels) {
    if (typeof label.text !== "string" || !label.text.trim()) throw new TypeError("eligible label text must be non-empty");
    if (!isWellFormedLanguageTag(label.language)) throw new TypeError("eligible label language tag is not well-formed");
    const normalized = label.language.toLowerCase();
    if (seen.has(normalized)) throw new TypeError(`duplicate language tags are not allowed: ${label.language}`);
    seen.add(normalized);
  }
  if (labels.length === 0) return { selectedLabel: null, reason: "NO_ELIGIBLE_LABEL" };
  const otherLocale = effectiveLocale === "ko" ? "en" : "ko";
  for (const locale of [effectiveLocale, otherLocale] as const) {
    const exactOrLookup = selectForLocale(labels, locale);
    if (exactOrLookup) {
      const regional = exactOrLookup.language.toLowerCase() !== locale;
      return { selectedLabel: exactOrLookup, reason: locale === effectiveLocale
        ? (regional ? "PREFERRED_LOCALE_REGIONAL" : "PREFERRED_LOCALE_LOOKUP")
        : (regional ? "OTHER_LOCALE_REGIONAL" : "OTHER_LOCALE_LOOKUP") };
    }
  }
  return { selectedLabel: null, reason: "NO_SUPPORTED_LANGUAGE_LABEL" };
}
