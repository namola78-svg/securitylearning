"use client";

import Link from "next/link";
import { useEffect, useRef } from "react";
import { withSearchReturn } from "@/lib/search-navigation";
import { listExams, listQuizQuestions } from "@/lib/data";
import { useLearningState } from "@/lib/learning-state";

const attemptIdPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;
const submittedDate = new Intl.DateTimeFormat("ko-KR", { dateStyle: "medium", timeStyle: "short", timeZone: "UTC" });

export function DemoHistoryList({ canonicalQuestionIds, searchHref }: { canonicalQuestionIds: readonly string[]; searchHref?: string }) {
  const [state] = useLearningState();
  const heading = useRef<HTMLHeadingElement | null>(null);
  useEffect(() => {
    const focusHistory = () => {
      if (window.location.hash === "#demo-history-title") heading.current?.focus({ preventScroll: true });
    };
    // Next's hash navigation scrolls without moving keyboard focus.
    focusHistory();
    window.addEventListener("hashchange", focusHistory);
    return () => window.removeEventListener("hashchange", focusHistory);
  }, []);
  const titles = new Map([
    ...listExams().map(exam => [exam.id, exam.title] as const),
    ...listQuizQuestions().filter(question => canonicalQuestionIds.includes(`question:demo.${question.id}`))
      .map(question => [`quiz-${question.id}`, `쪽지시험 · 문제 ${question.id.slice(2)}`] as const),
  ]);
  const seen = new Set<string>();
  const records = (state.demoHistory ?? []).filter(record => {
    const time = new Date(record.submittedAt);
    if (!attemptIdPattern.test(record.attemptId) || !titles.has(record.assessmentId)
      || !Number.isFinite(time.getTime()) || time.toISOString() !== record.submittedAt || seen.has(record.attemptId)) return false;
    seen.add(record.attemptId);
    return true;
  });

  return <section className="section-block" aria-labelledby="demo-history-title">
    <div className="section-heading"><div><p className="eyebrow">SYNTHETIC · DEMO</p><h2 id="demo-history-title" ref={heading} tabIndex={-1}>최근 제출 기록</h2></div><span className="muted small">최대 20건</span></div>
    <p className="muted small">이 브라우저에 저장된 조회 목록입니다. 점수와 해설은 서버에서 다시 확인합니다. 서버 결과는 시도 생성 후 30분에 만료되며 서버 재시작 시 사라집니다.</p>
    {records.length ? <ol className="demo-history-list">{records.map(record => <li className="card demo-history-item" key={record.attemptId}>
      <div><h3>{titles.get(record.assessmentId)}</h3><p className="muted small"><time dateTime={record.submittedAt}>{submittedDate.format(new Date(record.submittedAt))}</time> UTC · 로컬 기록</p></div>
      <Link className="text-link" href={withSearchReturn(`/exams/results/${record.attemptId}`, searchHref)} prefetch={false} aria-label={`${titles.get(record.assessmentId)} 서버 결과 다시 확인`}>서버 결과 다시 확인</Link>
    </li>)}</ol> : <p className="muted">아직 제출한 데모 기록이 없습니다.</p>}
  </section>;
}
