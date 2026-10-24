"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { DemoAttemptUnavailableError, readDemoAttempt } from "@/lib/demo-assessment-client";
import { DemoRecoveryHelp } from "@/components/demo-recovery-help";
import type { DemoResult } from "@/lib/demo-assessment";
import { saveDemoResult } from "@/lib/learning-state";
import { withSearchReturn } from "@/lib/search-navigation";
import { listQuizQuestions } from "@/lib/data";
import { readReviewPosition, rememberReviewPosition, type ReviewFilter } from "@/lib/demo-review-position";

type ReviewProps = { attemptId: string; searchHref?: string; canonicalQuestionIds?: readonly string[] };
const filterLabels: Record<ReviewFilter, string> = { all: "전체", incorrect: "오답", unanswered: "미응답" };

export function DemoResultReview({ attemptId, canonicalQuestionIds = [], searchHref }: ReviewProps) {
  return <AttemptResult key={attemptId} attemptId={attemptId} canonicalQuestionIds={canonicalQuestionIds} searchHref={searchHref}/>;
}

function AttemptResult({ attemptId, canonicalQuestionIds, searchHref }: ReviewProps & { canonicalQuestionIds: readonly string[] }) {
  const [result, setResult] = useState<DemoResult | null>(null);
  const [error, setError] = useState("");
  const [unavailable, setUnavailable] = useState(false);
  const [index, setIndex] = useState(0);
  const [retry, setRetry] = useState(0);
  const [filter, setFilter] = useState<ReviewFilter>("all");
  useEffect(() => {
    const controller = new AbortController();
    readDemoAttempt(attemptId, controller.signal).then(value => {
      if (controller.signal.aborted) return;
      setUnavailable(false);
      if (value.status !== "submitted") { setError("아직 제출하지 않은 시도입니다. 모의고사에서 답안을 제출해 주세요."); return; }
      const position = readReviewPosition(value);
      saveDemoResult(value); setResult(value); setFilter(position.filter); setIndex(position.index); setError("");
    }).catch(cause => {
      if (!controller.signal.aborted) { setUnavailable(cause instanceof DemoAttemptUnavailableError); setError(cause instanceof Error ? cause.message : "결과를 조회하지 못했습니다."); }
    });
    return () => controller.abort();
  }, [attemptId, retry]);
  if (!result) return <div className="result-panel" aria-busy={!error}>{error ? <><p role="alert">{error}</p><Button variant="secondary" onClick={() => { setError(""); setRetry(value => value + 1); }}>다시 조회</Button>{unavailable && <DemoRecoveryHelp searchHref={searchHref}/>}</> : <p role="status">서버의 제출 결과를 확인하고 있습니다…</p>}<p><Link href={withSearchReturn("/exams", searchHref)} className="text-link">모의고사로 이동</Link></p></div>;
  const counts = { all: result.items.length, incorrect: result.items.filter(item => item.outcome === "incorrect").length, unanswered: result.items.filter(item => item.outcome === "unanswered").length };
  const visible = result.items.map((entry, number) => ({ entry, number })).filter(({ entry }) => filter === "all" || entry.outcome === filter);
  const current = visible[index];
  const item = current?.entry;
  const retryQuestion = item && listQuizQuestions().find(question => question.id === item.questionId
    && item.canonicalQuestionId === `question:demo.${question.id}` && question.conceptId === item.conceptId
    && canonicalQuestionIds.includes(item.canonicalQuestionId));
  function selectFilter(value: ReviewFilter) {
    const first = result!.items.find(item => value === "all" || item.outcome === value);
    setFilter(value); setIndex(0); rememberReviewPosition(result!, value, first?.itemId ?? null);
  }
  function selectItem(position: number) {
    const entry = visible[position]?.entry;
    if (!entry || !Number.isInteger(position)) return;
    setIndex(position); rememberReviewPosition(result!, filter, entry.itemId);
  }
  const labels = { correct: "정답", incorrect: "오답", unanswered: "미응답" };
  return <div className="stack-lg">
    <div className="result-panel"><p className="eyebrow">SYNTHETIC · DEMO RESULT</p><h2>연습을 마쳤어요</h2><p>{result.title} · {result.total}문항 중 {result.correct}개 정답</p>
      <p>오답 {counts.incorrect}개 · 미응답 {counts.unanswered}개</p>
      <p className="muted small">자격·실무 역량을 증명하지 않는 합성 연습입니다. 권리 UNKNOWN · 검토 PROPOSED · 공개 HOLD. 결과는 시도 생성 후 30분에 만료되며 서버 재시작 시 사라집니다.</p>
      <Link href={withSearchReturn("/exams", searchHref)} className="button button-primary">새 데모 시작</Link>
    </div>
    <section className="result-review-controls" aria-labelledby="result-review-title">
      <h2 id="result-review-title">문항별 복습</h2>
      <div className="row-actions" role="group" aria-label="검토할 문항 유형">{(Object.keys(filterLabels) as ReviewFilter[]).map(value => <Button key={value} variant={filter === value ? "primary" : "secondary"} aria-pressed={filter === value} onClick={() => selectFilter(value)}>{filterLabels[value]} {counts[value]}문항</Button>)}</div>
      <p className="muted small" role="status">{filterLabels[filter]} {visible.length}문항을 검토합니다. 문항 번호는 제출 당시 순서입니다.</p>
    </section>
    {item && current ? <section className="quiz-panel" aria-labelledby="result-item-title" data-canonical-question={item.canonicalQuestionId}>
      <nav className="question-jump" aria-label="제출 문항 검토">{visible.map(({ entry, number }, position) => <button key={entry.itemId} className={index === position ? "current" : ""} onClick={() => selectItem(position)} aria-current={index === position ? "step" : undefined} aria-label={`${number + 1}번 문항 검토 · ${labels[entry.outcome]}`}>{number + 1}</button>)}</nav>
      <p className="eyebrow">문제 {current.number + 1} / {result.total} · {labels[item.outcome]}</p><h2 id="result-item-title" className="question-title">{item.prompt}</h2>
      <ol className="result-options">{item.options.map((option, choice) => <li key={choice} className={`option ${choice === item.correctChoice ? "correct" : ""}`}>
        <span>{String.fromCharCode(65 + choice)}. {option}{choice === item.selectedChoice ? " · 선택한 답" : ""}{choice === item.correctChoice ? " · 정답" : ""}</span>
      </li>)}</ol>
      {item.selectedChoice === null && <p>선택한 답: 미응답</p>}
      <div className="feedback feedback-correct"><strong>합성 문항 해설</strong><p>{item.explanation}</p></div>
      <div className="row-actions"><Button variant="secondary" disabled={index === 0} onClick={() => selectItem(index - 1)}>이전 문항</Button><Button disabled={index === visible.length - 1} onClick={() => selectItem(index + 1)}>다음 문항</Button><Link className="text-link" href={withSearchReturn(`/concepts/${item.conceptId}`, searchHref)}>관련 개념 보기</Link>
        {retryQuestion && <Link className="text-link" href={withSearchReturn(`/quiz?question=${retryQuestion.id}`, searchHref)}>새 시도로 다시 풀기</Link>}
      </div>
      {retryQuestion && <p className="muted small">다시 풀기는 새 시도를 만들며 이전 제출 결과는 바뀌지 않습니다.</p>}
    </section> : <div className="result-panel"><p>{filterLabels[filter]} 문항이 없습니다.</p><Button variant="secondary" onClick={() => selectFilter("all")}>전체 문항 보기</Button></div>}
  </div>;
}
