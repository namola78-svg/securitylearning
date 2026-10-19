"use client";

import Link from "next/link";
import { useLearningState, useLearningStateReady } from "@/lib/learning-state";
import { buildReviewQueue } from "@/lib/review-queue";
import { PageIntro } from "@/components/page-intro";
import { Card } from "@/components/ui/card";
import { listConcepts } from "@/lib/data";

export function WrongAnswersPanel({ canonicalConceptIdsByRoute }: { canonicalConceptIdsByRoute: Record<string, string> }) {
  const [state] = useLearningState();
  const stateReady = useLearningStateReady();
  if (!stateReady) return <div className="page-wrap"><PageIntro eyebrow="LEARNING NOTES" title="오답노트" description="이 기기에 저장된 오답 개념을 표시합니다."/><Card className="empty-state" role="status">이 기기의 오답 상태를 불러오는 중입니다.</Card></div>;
  const concepts = listConcepts();
  const conceptsById = new Map(concepts.map((concept) => [concept.id, concept]));
  const queue = buildReviewQueue(concepts, canonicalConceptIdsByRoute, state);
  const reviewedIds = new Set(state.reviewed);
  const items = [...new Set(state.wrong)]
    .map((id) => conceptsById.get(id))
    .filter((concept): concept is NonNullable<typeof concept> => concept !== undefined && Boolean(canonicalConceptIdsByRoute[concept.id]));

  return <div className="page-wrap">
    <PageIntro eyebrow="LEARNING NOTES" title="오답노트" description="저장된 오답 개념 목록입니다. 복습 완료 상태는 별도로 관리되며 이 목록을 삭제하지 않습니다." />
    <div className="section-heading page-section-heading">
      <div><p className="eyebrow">SAVED WRONG CONCEPTS · DEMO</p><h2>다시 확인할 항목</h2></div>
      <span className="muted small">중복 제외 {items.length}개</span>
    </div>
    {items.length ? <div className="review-cards">{items.map((concept) => {
      const canonicalId = canonicalConceptIdsByRoute[concept.id];
      const isReviewed = reviewedIds.has(concept.id);
      return <Card className="wrong-card" key={concept.id} data-canonical-concept={canonicalId} data-review-state={isReviewed ? "completed" : "due"}>
        <span className="wrong-icon icon-[lucide--bookmark]" aria-hidden="true" />
        <div className="wrong-copy">
          <span className="eyebrow canonical-id">{concept.unit} · {canonicalId}</span>
          <h3>{concept.title}</h3>
          <p>{concept.summary}</p>
          <span className="wrong-review-state">{isReviewed ? "현재 복습 상태: 완료" : "현재 복습 상태: 필요"}</span>
          <div className="wrong-related"><span>연결 개념</span>{concept.related.slice(0, 2).map((id) => {
            const related = conceptsById.get(id);
            return related && canonicalConceptIdsByRoute[id]
              ? <Link key={id} data-canonical-concept={canonicalConceptIdsByRoute[id]} href={`/concepts/${id}`}>{related.title}</Link>
              : null;
          })}</div>
        </div>
        <Link className="button button-secondary" data-canonical-concept={canonicalId} href={`/concepts/${concept.id}`}>다시 살펴보기</Link>
      </Card>;
    })}</div> : <Card className="empty-state">
      <span className="empty-icon icon-[lucide--notebook-pen]" aria-hidden="true" />
      <strong>저장된 오답이 없습니다</strong>
      <span>쪽지시험에서 다시 확인할 개념이 생기면 이곳에 표시됩니다.</span>
      <Link href="/quiz" className="button button-secondary">쪽지시험 풀기</Link>
    </Card>}
    <p className="wrong-review-summary">현재 복습 대기 {queue.due.length}개 · 복습 완료 {queue.completed.length}개. 오답 목록은 이 복습 상태와 별도로 표시됩니다.</p>
    <div className="demo-footer"><span className="icon-[lucide--info]" aria-hidden="true"/><span>오답노트는 이 기기의 학습 기록이며 evidence 또는 mastery projection은 아닙니다.</span></div>
  </div>;
}
