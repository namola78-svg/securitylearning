import { describe, expect, it } from "vitest";
import {
  isWellFormedLanguageTag,
  LocaleNegotiationBoundaryError,
  LocalePolicyUnresolvedError,
  lookupLanguageRange,
  negotiateUiLocale,
  requireNegotiatedUiLocale,
  selectConceptLabel,
} from "@/lib/locale";
import { isSameOriginReferer, safeRelativeReturnPath, safeSameOriginRefererPath } from "@/lib/safe-return-path";

describe("presentation locale negotiation parity vectors", () => {
  it.each([
    ["ko", "en", "ko", "SUPPORTED_LOCALE_SELECTED", "EXPLICIT_SUPPORTED"],
    ["en", "ko", "en", "SUPPORTED_LOCALE_SELECTED", "EXPLICIT_SUPPORTED"],
    ["en-US", "en", "ko", "PRODUCT_DEFAULT_SELECTED", "EXPLICIT_UNSUPPORTED_DEFAULT"],
    ["ko-KR", "en", "ko", "PRODUCT_DEFAULT_SELECTED", "EXPLICIT_UNSUPPORTED_DEFAULT"],
    ["*", "en", "en", "SUPPORTED_LOCALE_SELECTED", "MALFORMED_EXPLICIT_ACCEPT_LANGUAGE_LOOKUP"],
    ["en_US", "en", "en", "SUPPORTED_LOCALE_SELECTED", "MALFORMED_EXPLICIT_ACCEPT_LANGUAGE_LOOKUP"],
    ["fr-CA", "en", "ko", "PRODUCT_DEFAULT_SELECTED", "EXPLICIT_UNSUPPORTED_DEFAULT"],
  ] as const)("negotiates explicit %s with header %s as %s", (preference, header, locale, outcome, reason) => {
    expect(negotiateUiLocale(preference, header)).toEqual({ outcome, locale, reason });
  });

  it.each([
    ["ko;q=0.4,en-US;q=0.9,en;q=0.9", "en"],
    ["ko;q=0.8,en;q=0.8", "ko"],
    ["en;q=0,ko;q=0.7", "ko"],
    ["ko-KR;q=0,*", "en"],
    ["en-US;q=0,*", "ko"],
    ["ko-KR;q=0,en;q=1", "en"],
    ["en-US;q=0,ko;q=1", "ko"],
    ["*;q=0,en;q=1", "OVERLAP"],
    ["en;q=1,*;q=0", "OVERLAP"],
    ["ko-KR;q=0,ko;q=1", "OVERLAP"],
    ["en-US;q=1,en;q=0", "OVERLAP"],
    ["en;q=1,en;q=0", "OVERLAP"],
    ["ko;q=0,*", "en"],
    ["en;q=0,*", "ko"],
    ["*;q=0", "NO_ACCEPTABLE_LOCALE"],
    ["fr;q=1,en;q=0", "NO_ACCEPTABLE_LOCALE"],
    ["en;q=0", "NO_ACCEPTABLE_LOCALE"],
    ["malformed;q=invalid,en;q=1", "en"],
  ] as const)("applies approved D1-S q=0 Lookup exclusion to %s", (header, expected) => {
    if (expected === "OVERLAP") {
      expect(() => negotiateUiLocale(undefined, header)).toThrowError(LocalePolicyUnresolvedError);
      try { negotiateUiLocale(undefined, header); } catch (error) {
        expect((error as LocalePolicyUnresolvedError).code).toBe("OVERLAPPING_LANGUAGE_RANGES_UNRESOLVED");
      }
    } else if (expected === "NO_ACCEPTABLE_LOCALE") {
      expect(negotiateUiLocale(undefined, header)).toMatchObject({ outcome: expected, locale: null });
    } else {
      expect(negotiateUiLocale(undefined, header)).toMatchObject({ outcome: "SUPPORTED_LOCALE_SELECTED", locale: expected });
    }
  });

  it("preserves exact q=0 evidence in conflict errors and detects overlaps independent of order", () => {
    for (const header of ["en-US;q=1,en;q=0", "en;q=0,en-US;q=1", "EN-us;q=1,EN;q=0"]) {
      expect(() => negotiateUiLocale(undefined, header)).toThrow("OVERLAPPING_LANGUAGE_RANGES_UNRESOLVED");
    }
    expect(() => negotiateUiLocale(undefined, "en;q=1,en;q=1")).not.toThrow();
    expect(() => negotiateUiLocale(undefined, "en;q=1,en;q=0")).toThrow(LocalePolicyUnresolvedError);
  });

  it("uses a valid unsupported explicit preference without consulting an excluding header", () => {
    expect(negotiateUiLocale("fr-CA", "*;q=0")).toEqual({ outcome: "PRODUCT_DEFAULT_SELECTED", locale: "ko", reason: "EXPLICIT_UNSUPPORTED_DEFAULT" });
  });

  it("keeps no-acceptable distinct at the existing non-null rendering boundary", () => {
    const result = negotiateUiLocale(undefined, "*;q=0");
    expect(result.locale).toBeNull();
    expect(() => requireNegotiatedUiLocale(result)).toThrowError(new LocaleNegotiationBoundaryError("NO_ACCEPTABLE_LOCALE"));
  });

  it("uses default for absent header and valid input without an acceptable header match", () => {
    expect(negotiateUiLocale(undefined, undefined)).toMatchObject({ outcome: "PRODUCT_DEFAULT_SELECTED", locale: "ko", reason: "DEFAULT_NO_HEADER" });
    expect(negotiateUiLocale(undefined, "fr")).toMatchObject({ outcome: "PRODUCT_DEFAULT_SELECTED", locale: "ko", reason: "DEFAULT_NO_MATCH" });
  });

  it("recovers per malformed header member, enforces q-value bounds, and parses private-use ranges", () => {
    expect(negotiateUiLocale(undefined, "malformed;q=invalid,en;q=1")).toMatchObject({ locale: "en", outcome: "SUPPORTED_LOCALE_SELECTED" });
    expect(negotiateUiLocale(undefined, "en;q=1.001,ko;q=0.9")).toMatchObject({ locale: "ko", outcome: "SUPPORTED_LOCALE_SELECTED" });
    expect(negotiateUiLocale(undefined, "en;q=.5,ko;q=0.4")).toMatchObject({ locale: "ko", outcome: "SUPPORTED_LOCALE_SELECTED" });
    expect(negotiateUiLocale(undefined, "EN-x-private;q=1")).toMatchObject({ locale: "en", outcome: "SUPPORTED_LOCALE_SELECTED" });
    expect(negotiateUiLocale("en-x-private", "en")).toMatchObject({ locale: "ko", outcome: "PRODUCT_DEFAULT_SELECTED", reason: "EXPLICIT_UNSUPPORTED_DEFAULT" });
  });

  it("is deterministic across repeated identical negotiation calls", () => {
    const first = negotiateUiLocale(undefined, "ko;q=0.8,en;q=0.8");
    for (let count = 0; count < 20; count += 1) expect(negotiateUiLocale(undefined, "ko;q=0.8,en;q=0.8")).toEqual(first);
  });

  it("performs case-insensitive RFC 4647 Lookup", () => {
    expect(lookupLanguageRange("EN-us", ["en", "ko"])).toBe("en");
    expect(lookupLanguageRange("en-x-private", ["EN"])).toBe("EN");
    expect(lookupLanguageRange("x-private", ["en", "ko"])).toBeUndefined();
  });
});

describe("concept label contract vectors", () => {
  it("preserves selected text and the actual source language", () => {
    expect(selectConceptLabel([
      { text: "Korean", language: "ko" }, { text: "US English", language: "en-US" },
    ], "en")).toEqual({ selectedLabel: { text: "US English", language: "en-US" }, reason: "PREFERRED_LOCALE_REGIONAL" });
  });

  it("applies preferred exact/regional before alternate exact/regional with stable regional ordering", () => {
    expect(selectConceptLabel([
      { text: "UK", language: "en-GB" }, { text: "US", language: "en-US" }, { text: "Korean", language: "ko" },
    ], "en")).toMatchObject({ selectedLabel: { text: "UK", language: "en-GB" }, reason: "PREFERRED_LOCALE_REGIONAL" });
    expect(selectConceptLabel([
      { text: "ko-KR", language: "ko-KR" }, { text: "en-US private", language: "en-US-x-private" },
    ], "en")).toMatchObject({ selectedLabel: { text: "en-US private", language: "en-US-x-private" }, reason: "PREFERRED_LOCALE_REGIONAL" });
  });

  it("returns an explicit no-label result for missing eligible labels or unsupported languages", () => {
    expect(selectConceptLabel([], "ko")).toEqual({ selectedLabel: null, reason: "NO_ELIGIBLE_LABEL" });
    expect(selectConceptLabel([{ text: "French", language: "fr" }], "ko")).toEqual({ selectedLabel: null, reason: "NO_SUPPORTED_LANGUAGE_LABEL" });
  });

  it("rejects malformed tags, duplicate tags, and blank text without rewriting valid source tags", () => {
    expect(isWellFormedLanguageTag("en-US-x-private")).toBe(true);
    expect(isWellFormedLanguageTag("en-a")).toBe(false);
    expect(() => selectConceptLabel([{ text: "bad", language: "en_US" }], "en")).toThrow(/not well-formed/);
    expect(() => selectConceptLabel([{ text: "English", language: "en" }, { text: "dup", language: "EN" }], "en")).toThrow(/duplicate language tags/);
    expect(() => selectConceptLabel([{ text: "  ", language: "en" }], "en")).toThrow(/non-empty/);
  });
});

describe("ASCII and safe return path input boundaries", () => {
  it.each(["en\u0000", "en\u001f", "en\u007f", "ko-한"]) ("rejects non-ASCII or control-containing locale tags: %s", (tag) => {
    expect(isWellFormedLanguageTag(tag)).toBe(false);
  });

  it("uses the Accept-Language header after a malformed control-containing preference", () => {
    expect(negotiateUiLocale("en\u0000", "en")).toMatchObject({
      outcome: "SUPPORTED_LOCALE_SELECTED",
      locale: "en",
      reason: "MALFORMED_EXPLICIT_ACCEPT_LANGUAGE_LOOKUP",
    });
  });

  it.each(["\u0000", "\u001f", "\u007f"]) ("rejects control characters in return paths and Referer values: %s", (control) => {
    const origin = "https://securitylearning.test";
    expect(safeRelativeReturnPath(`/courses/isms-p${control}`)).toBeUndefined();
    expect(safeSameOriginRefererPath(`${origin}/courses/isms-p${control}`, origin)).toBeUndefined();
    expect(isSameOriginReferer(`${origin}/courses/isms-p${control}`, origin)).toBe(false);
  });

  it("rejects percent-encoded control characters in return paths", () => {
    expect(safeRelativeReturnPath("/courses/%00")).toBeUndefined();
  });
});
