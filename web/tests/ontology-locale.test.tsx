import { afterEach, describe, expect, it } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import { OntologyExplorer } from "@/components/ontology-explorer";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";

afterEach(cleanup);

function demoData() {
  const data = loadCanonicalUiData();
  if (data.status !== "ready") throw new Error("Synthetic DTO data should validate.");
  return data;
}

describe("ontology label language presentation", () => {
  it("renders a selected English label with its actual language in Korean UI", () => {
    const data = demoData();
    const concepts = data.concepts.map((concept) => concept.routeId === "least-privilege"
      ? { ...concept, label: { kind: "translated" as const, text: "Least privilege", language: "en" } }
      : concept);
    render(<OntologyExplorer data={{ ...data, concepts }} uiLocale="ko"/>);
    expect(screen.getByRole("heading", { name: "Least privilege" }).closest("h2")?.querySelector('[lang="en"]')?.textContent)
      .toBe("Least privilege");
    expect(data.concepts.find(({ routeId }) => routeId === "least-privilege")?.canonicalId)
      .toBe("concept:demo.least_privilege");
  });

  it("renders regional label fallback with the original tag", () => {
    const data = demoData();
    const concepts = data.concepts.map((concept) => concept.routeId === "least-privilege"
      ? { ...concept, label: { kind: "translated" as const, text: "Least privilege", language: "en-US" } }
      : concept);
    render(<OntologyExplorer data={{ ...data, concepts }} uiLocale="ko"/>);
    expect(document.querySelector('.graph-heading [lang="en-US"]')?.textContent).toBe("Least privilege");
  });

  it("shows localized UI-owned untranslated text without assigning ontology language", () => {
    const data = demoData();
    const concepts = data.concepts.map((concept) => concept.routeId === "least-privilege"
      ? { ...concept, label: { kind: "untranslated" as const, messageKey: "concept.labelUnavailable" as const } }
      : concept);
    render(<OntologyExplorer data={{ ...data, concepts }} uiLocale="en"/>);
    const unavailable = screen.getAllByText("Concept label unavailable.");
    expect(unavailable.length).toBeGreaterThan(0);
    expect(unavailable.every((element) => element.getAttribute("lang") === "en")).toBe(true);
    expect(unavailable.every((element) => element.getAttribute("data-label-state") === "untranslated")).toBe(true);
    expect(document.querySelector('[data-concept-id="concept:demo.least_privilege"]')?.textContent)
      .toContain("Concept label unavailable.");
  });
});
