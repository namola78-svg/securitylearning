// Transport for the local synthetic demo. This is not a canonical DTO or learning evidence.
export type DemoItem = {
  itemId: string;
  questionId: string;
  canonicalQuestionId: string;
  conceptId: string;
  prompt: string;
  options: string[];
};
export type DemoAnswer = { itemId: string; choice: number | null };
export type DemoAttempt = {
  attemptId: string;
  assessmentId: string;
  title: string;
  createdAt: string;
  expiresAt: string;
  durationSeconds: number;
  status: "in-progress";
  items: DemoItem[];
};
export type DemoResultItem = DemoItem & {
  selectedChoice: number | null;
  correctChoice: number;
  outcome: "correct" | "incorrect" | "unanswered";
  explanation: string;
};
export type DemoResult = {
  attemptId: string;
  assessmentId: string;
  title: string;
  submittedAt: string;
  expiresAt: string;
  status: "submitted";
  correct: number;
  total: number;
  items: DemoResultItem[];
  dataLane: "SYNTHETIC";
  publicationStatus: "HOLD";
  rightsStatus: "UNKNOWN";
  reviewState: "PROPOSED";
  competenceClaim: false;
};
