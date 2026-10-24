"use client";

import Link from "next/link";
import { useLearningState } from "@/lib/learning-state";
import { PageIntro } from "@/components/page-intro";
import { Card } from "@/components/ui/card";
import { listConcepts, listQuizQuestions } from "@/lib/data";

export function WrongAnswersPanel({ canonicalConceptIdsByRoute, canonicalQuestionIds }: { canonicalConceptIdsByRoute: Record<string, string>; canonicalQuestionIds: readonly string[] }) {
  const [state] = useLearningState();
  const { wrong } = state;
  const retryQuestions = Object.fromEntries(listQuizQuestions().filter(question => canonicalQuestionIds.includes(`question:demo.${question.id}`)).map(question => [question.conceptId, question.id]));
  const items = wrong.map((id) => listConcepts().find((concept) => concept.id === id && canonicalConceptIdsByRoute[id])).filter((item) => item !== undefined);
  return <div className="page-wrap"><PageIntro eyebrow="LEARNING NOTES" title="오답노트" description="쪽지시험과 모의고사에서 다시 살펴볼 개념을 모아 복습하거나 합성 문항을 다시 풉니다."/><div className="section-heading page-section-heading"><div><p className="eyebrow">SAVED CONCEPTS</p><h2>다시 확인할 항목</h2></div><span className="muted small">{items.length}개</span></div>{items.length ? <div className="review-cards">{items.map((concept) => <Card className="wrong-card" key={concept.id}><span className="wrong-icon icon-[lucide--bookmark]" aria-hidden="true"/><div className="wrong-copy"><span className="eyebrow canonical-id">{concept.unit} · {canonicalConceptIdsByRoute[concept.id]}</span><h3>{concept.title}</h3><p>{concept.summary}</p><div className="wrong-related"><span>연결 개념</span>{concept.related.slice(0, 2).map((id) => { const related = listConcepts().find((item) => item.id === id && canonicalConceptIdsByRoute[id]); return related ? <Link key={id} data-canonical-concept={canonicalConceptIdsByRoute[id]} href={`/concepts/${id}`}>{related.title}</Link> : null; })}</div></div><Link className="button button-secondary" data-canonical-concept={canonicalConceptIdsByRoute[concept.id]} data-canonical-question={retryQuestions[concept.id] ? `question:demo.${retryQuestions[concept.id]}` : undefined} href={retryQuestions[concept.id] ? `/quiz?question=${encodeURIComponent(retryQuestions[concept.id])}` : `/concepts/${concept.id}`}>{retryQuestions[concept.id] ? "다시 풀기" : "개념 복습"}</Link></Card>)}</div> : <Card className="empty-state"><span className="empty-icon icon-[lucide--notebook-pen]" aria-hidden="true"/><strong>저장된 오답이 없습니다</strong><span>쪽지시험에서 복습이 필요한 개념을 이곳에 모아둘 수 있어요.</span><Link href="/quiz" className="button button-secondary">쪽지시험 풀기</Link></Card>}<div className="demo-footer"><span className="icon-[lucide--info]" aria-hidden="true"/><span>오답노트는 로컬 브라우저 학습 기록이며 evidence 또는 mastery projection은 아닙니다.</span></div></div>;
}
