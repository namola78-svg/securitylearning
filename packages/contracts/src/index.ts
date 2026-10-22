// Portable view contracts. These do not replace canonical DTO V1 or grant publication authority.
export type Course = {
  id: string; name: string; shortName: string; category: string; description: string;
  progress: number; lessons: number; studied: number; color: string;
};
export type Concept = {
  id: string; title: string; courseId: string; unit: string; summary: string;
  definition: string; example: string; related: string[]; prerequisites: string[];
};
export type Flashcard = { id: string; conceptId: string; front: string; back: string };
export type AdapterFailure = { status: "error"; code: string; message: string };
export type CredentialView = {
  routeId: string; canonicalId: string; name: string; kind: "credential" | "program";
};
export type ProgrammeView = CredentialView & { description: string };
export type SearchData = {
  status: "ready"; credentials: readonly CredentialView[];
  concepts: readonly {
    routeId: string; canonicalId: string; title: string; definition: string; courseId: string;
    label: { kind: "translated"; text: string; language: string } |
      { kind: "untranslated"; messageKey: "concept.labelUnavailable" };
  }[];
};
