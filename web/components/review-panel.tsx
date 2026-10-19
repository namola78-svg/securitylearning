"use client";

import { useState } from "react";
import Link from "next/link";
import { useLearningState, useLearningStateReady } from "@/lib/learning-state";
import { buildReviewQueue } from "@/lib/review-queue";
import { PageIntro } from "@/components/page-intro";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { listConcepts } from "@/lib/data";

type ReviewFilter = "all" | "due" | "completed";

const filters: { id: ReviewFilter; label: string }[] = [
  { id: "all", label: "전체" },
  { id: "due", label: "복습 필요" },
  { id: "completed", label: "복습 완료" },
];

export function ReviewPanel({ canonicalConceptIdsByRoute }: { canonicalConceptIdsByRoute: Record<string, string> }) {
  const [state, update] = useLearningState();
  const stateReady = useLearningStateReady();
  const [filter, setFilter] = useState<ReviewFilter>("due");
  const [announcement, setAnnouncement] = useState("");
  if (!stateReady) return <div className="page-wrap"><PageIntro eyebrow="LOCAL REVIEW QUEUE" title="스마트 복습" description="저장된 복습 상태를 기준으로 미완료 개념을 표시합니다."/><Card className="empty-state" role="status">이 기기의 복습 상태를 불러오는 중입니다.</Card></div>;
  const queue = buildReviewQueue(listConcepts(), canonicalConceptIdsByRoute, state);
  const displayed = filter === "all" ? queue.all : filter === "completed" ? queue.completed : queue.due;
  const filterLabel = filters.find((item) => item.id === filter)?.label ?? "복습 필요";

  function markReviewed(conceptId: string, title: string) {
    update({ ...state, reviewed: [...new Set([...state.reviewed, conceptId])] });
    setAnnouncement(`${title} 개념을 복습 완료로 표시했습니다. 저장된 오답 목록은 유지됩니다.`);
  }

  return <div className="page-wrap">
    <PageIntro eyebrow="LOCAL REVIEW QUEUE" title="스마트 복습" description="저장된 복습 상태를 기준으로 미완료 개념을 표시합니다. 간격 반복이나 학습 능력 평가는 적용하지 않습니다." />
    <Card className="review-summary">
      <span className="review-summary-icon icon-[lucide--calendar-clock]" aria-hidden="true" />
      <div>
        <p className="eyebrow">REVIEW STATUS · DEMO</p>
        <h2>전체 {queue.all.length}개 · 복습 필요 {queue.due.length}개 · 복습 완료 {queue.completed.length}개</h2>
        <p className="muted small">오답 기록은 우선순위에만 사용합니다. 복습 완료는 기존 로컬 reviewed 상태에 저장됩니다.</p>
      </div>
    </Card>
    <div className="section-heading page-section-heading review-section-heading">
      <div><p className="eyebrow">{filter === "due" ? "UP NEXT" : "REVIEW ITEMS"}</p><h2>{filterLabel} 개념</h2></div>
      <span className="muted small">전체 대상 {queue.all.length}개 · 현재 표시 {displayed.length}개</span>
    </div>
    <div className="review-filters" role="group" aria-label="복습 목록 필터">
      {filters.map((item) => <Button key={item.id} type="button" variant={filter === item.id ? "primary" : "secondary"} aria-label={`${item.label} 개념 필터`} aria-pressed={filter === item.id} onClick={() => setFilter(item.id)}>{item.label} <span className="filter-count">{item.id === "all" ? queue.all.length : item.id === "due" ? queue.due.length : queue.completed.length}</span></Button>)}
    </div>
    <p className="sr-only" role="status" aria-live="polite">{announcement}</p>
    {displayed.length ? <div className="review-cards">{displayed.map((concept, index) => {
      const isWrong = state.wrong.includes(concept.id);
      const isReviewed = state.reviewed.includes(concept.id);
      const canonicalId = canonicalConceptIdsByRoute[concept.id];
      return <Card className="review-concept" key={concept.id} data-review-state={isReviewed ? "completed" : "due"} data-canonical-concept={canonicalId}>
        <span className="review-rank">{String(index + 1).padStart(2, "0")}</span>
        <div className="review-concept-copy">
          <span className="eyebrow canonical-id">{concept.unit} · {isWrong ? "저장된 오답" : "학습 개념"} · {isReviewed ? "복습 완료" : "복습 필요"} · {canonicalId}</span>
          <h3>{concept.title}</h3>
          <p>{concept.summary}</p>
        </div>
        <div className="review-concept-actions">
          <Link className="button button-secondary" data-canonical-concept={canonicalId} href={`/concepts/${concept.id}`}>개념 보기 <span className="icon-[lucide--arrow-right]" aria-hidden="true" /></Link>
          {isReviewed ? <span className="review-complete-label" aria-label={`${concept.title} 복습 완료`}>복습 완료</span> : <Button type="button" aria-label={`${concept.title} 복습 완료로 표시`} onClick={() => markReviewed(concept.id, concept.title)}>복습 완료로 표시</Button>}
        </div>
      </Card>;
    })}</div> : <Card className="empty-state review-empty"><span className="empty-icon icon-[lucide--sparkles]" aria-hidden="true"/><strong>{filter === "due" ? "복습이 필요한 개념이 없습니다" : filter === "completed" ? "아직 복습 완료한 개념이 없습니다" : "표시할 개념이 없습니다"}</strong><span>{filter === "due" ? "전체 필터에서 저장된 복습 상태를 확인할 수 있습니다." : "쪽지시험이나 플래시카드에서 학습을 시작할 수 있습니다."}</span>{filter !== "due" && <Link href="/quiz" className="text-link">쪽지시험 시작</Link>}</Card>}
    <div className="demo-footer"><span className="icon-[lucide--info]" aria-hidden="true"/><span>복습 완료 표시는 학습 활동 기록이며 숙련도, 자격 취득 또는 합격 가능성을 나타내지 않습니다.</span></div>
  </div>;
}
