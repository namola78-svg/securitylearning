import type { AdapterFailure, CanonicalUiData } from "./canonical/adapter";
import { listQuizQuestions } from "./data";

// Navigation only: use the existing public fixture and its validated canonical identity.
export function getConceptQuizLink(data: CanonicalUiData | AdapterFailure, conceptId: string) {
  if (data.status !== "ready") return undefined;
  const concept = data.concepts.find(item => item.routeId === conceptId);
  if (!concept) return undefined;
  const programme = data.credentials.find(item => item.routeId === concept.courseId);
  if (!programme) return undefined;
  const question = listQuizQuestions().find(item => item.conceptId === concept.routeId
    && data.questions.some(dto => dto.id === `question:demo.${item.id}`
      && dto.conceptIds.includes(concept.canonicalId) && dto.programmeId === programme.canonicalId
      && dto.prompt === item.prompt && dto.choices.length === item.options.length
      && dto.choices.every((choice, index) => choice === item.options[index])));
  return question ? { href: `/quiz?question=${encodeURIComponent(question.id)}`, canonicalQuestionId: `question:demo.${question.id}` } : undefined;
}
