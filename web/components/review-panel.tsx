"use client";

import Link from "next/link";
import { useLearningState } from "@/lib/learning-state";
import { PageIntro } from "@/components/page-intro";
import { Card } from "@/components/ui/card";
import { listConcepts } from "@/lib/data";

export function ReviewPanel({ canonicalConceptIdsByRoute }: { canonicalConceptIdsByRoute: Record<string, string> }) {
  const [state] = useLearningState();
  const wrong = new Set(state.wrong);
  const eligible = listConcepts().filter((concept) => canonicalConceptIdsByRoute[concept.id] && (wrong.has(concept.id) || !state.reviewed.includes(concept.id)));
  // Apply the displayed priority before limiting the queue; preserve source order within each group.
  const due = [...eligible.filter((concept) => wrong.has(concept.id)), ...eligible.filter((concept) => !wrong.has(concept.id))].slice(0, 5);
  return <div className="page-wrap"><PageIntro eyebrow="SPACED REVIEW" title="스마트 복습" description="오답과 미복습 개념을 기준으로 다음 학습 순서를 제안합니다."/><Card className="review-summary"><span className="review-summary-icon icon-[lucide--calendar-clock]" aria-hidden="true"/><div><p className="eyebrow">TODAY’S QUEUE</p><h2>{due.length}개 개념을 살펴볼 차례예요</h2><p className="muted small">우선순위는 이 데모의 학습 상태를 사용해 계산합니다. 간격 반복 알고리즘은 적용하지 않았습니다.</p></div></Card><div className="section-heading page-section-heading"><div><p className="eyebrow">UP NEXT</p><h2>복습 대기열</h2></div><span className="muted small">우선순위: 오답 → 미복습</span></div>{due.length ? <div className="review-cards">{due.map((concept, index) => <Card className="review-concept" key={concept.id}><span className="review-rank">{String(index + 1).padStart(2, "0")}</span><div><span className="eyebrow canonical-id">{concept.unit} · {state.wrong.includes(concept.id) ? "오답 개념" : "복습 대기"} · {canonicalConceptIdsByRoute[concept.id]}</span><h3>{concept.title}</h3><p>{concept.summary}</p></div><Link className="button button-secondary" data-canonical-concept={canonicalConceptIdsByRoute[concept.id]} href={`/concepts/${concept.id}`}>복습하기 <span className="icon-[lucide--arrow-right]" aria-hidden="true"/></Link></Card>)}</div> : <Card className="empty-state"><strong>복습할 항목이 없습니다</strong><span>쪽지시험으로 학습 기록을 만들어 보세요.</span><Link href="/quiz" className="text-link">쪽지시험 시작</Link></Card>}</div>;
}
