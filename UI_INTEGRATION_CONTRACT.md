# UI integration contract (draft v1)

This contract is for a future independent Slot 03 demo. No files in another worktree are modified. Stack target: Next.js App Router, TypeScript, Tailwind CSS v4, shadcn/ui and bundled Iconify icons. Text-first; no audio, TTS, STT, voice or microphone APIs.

```ts
type ReviewState = 'PROPOSED' | 'SOURCE_VERIFIED' | 'EXPERT_APPROVED' | 'PUBLISHABLE' | 'REJECTED' | 'SUPERSEDED';
type ProgrammeRef = { id: string; kind: 'credential' | 'program'; name: string; versionId: string; versionLabel: string; validFrom: string | null; validTo: string | null };
type SourceRef = { title: string; url: string; version: string | null; locator: string | null; capturedAt: string };
type ConceptCard = { id: string; preferredLabel: string; language: string; definition: string; reviewState: ReviewState; sources: SourceRef[] };
type RelatedConcept = { concept: ConceptCard; relation: 'broader' | 'narrower' | 'related' | 'prerequisiteOf' | 'implements' | 'mitigates'; direction: 'outgoing' | 'incoming'; confidence: number | null; programmeContext?: ProgrammeRef };
type ContentCard = { id: string; kind: 'lesson' | 'question' | 'explanation' | 'practical_exercise'; title: string; programme?: ProgrammeRef; publicationStatus: 'PUBLISHABLE'; rightsStatus: 'AUTHORIZED'; source?: SourceRef };
type ConceptLearningResponseV1 = { schemaVersion: '1'; concept: ConceptCard; related: RelatedConcept[]; content: ContentCard[]; evidenceSummary?: { mastery: number | null; confidence: number | null; evidenceCount: number; computedAt: string; projectionVersion: string } };
```

The server filters to publishable mappings/relations and rights-cleared content. It returns explicit programme/version context for every official criterion or question. Proposed or synthetic records are excluded from production learner responses (synthetic demo mode must visibly label them). Do not aggregate programme grades or imply credential equivalence. Evidence summary is optional, learner-scoped and derived; it is not a competence claim. Missing provenance or stale versions result in omission/HOLD. DTOs contain no audio fields or endpoints.
