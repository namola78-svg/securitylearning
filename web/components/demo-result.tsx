"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { readDemoAttempt } from "@/lib/demo-assessment-client";
import type { DemoResult } from "@/lib/demo-assessment";
import { saveDemoResult } from "@/lib/learning-state";

export function DemoResultReview({ attemptId }: { attemptId: string }) {
  return <AttemptResult key={attemptId} attemptId={attemptId}/>;
}

function AttemptResult({ attemptId }: { attemptId: string }) {
  const [result, setResult] = useState<DemoResult | null>(null);
  const [error, setError] = useState("");
  const [index, setIndex] = useState(0);
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    readDemoAttempt(attemptId, controller.signal).then(value => {
      if (controller.signal.aborted) return;
      if (value.status !== "submitted") { setError("아직 제출하지 않은 시도입니다. 모의고사에서 답안을 제출해 주세요."); return; }
      saveDemoResult(value); setResult(value); setError("");
    }).catch(cause => {
      if (!controller.signal.aborted) setError(cause instanceof Error ? cause.message : "결과를 조회하지 못했습니다.");
    });
    return () => controller.abort();
  }, [attemptId, retry]);
  if (!result) return <div className="result-panel">{error ? <><p role="alert">{error}</p><Button variant="secondary" onClick={() => setRetry(value => value + 1)}>다시 조회</Button></> : <p>서버의 제출 결과를 확인하고 있습니다…</p>}<p><Link href="/exams" className="text-link">모의고사로 이동</Link></p></div>;
  const item = result.items[index];
  const labels = { correct: "정답", incorrect: "오답", unanswered: "미응답" };
  return <div className="stack-lg">
    <div className="result-panel"><p className="eyebrow">SYNTHETIC · DEMO RESULT</p><h2>연습을 마쳤어요</h2><p>{result.title} · {result.total}문항 중 {result.correct}개 정답</p>
      <p>오답 {result.items.filter(item => item.outcome === "incorrect").length}개 · 미응답 {result.items.filter(item => item.outcome === "unanswered").length}개</p>
      <p className="muted small">자격·실무 역량을 증명하지 않는 합성 연습입니다. 권리 UNKNOWN · 검토 PROPOSED · 공개 HOLD. 결과는 시도 생성 후 30분에 만료되며 서버 재시작 시 사라집니다.</p>
      <Link href="/exams" className="button button-primary">새 데모 시작</Link>
    </div>
    <section className="quiz-panel" aria-labelledby="result-item-title" data-canonical-question={item.canonicalQuestionId}>
      <nav className="question-jump" aria-label="제출 문항 검토">{result.items.map((entry, number) => <button key={entry.itemId} className={index === number ? "current" : ""} onClick={() => setIndex(number)} aria-current={index === number ? "step" : undefined} aria-label={`${number + 1}번 문항 검토 · ${labels[entry.outcome]}`}>{number + 1}</button>)}</nav>
      <p className="eyebrow">문제 {index + 1} / {result.total} · {labels[item.outcome]}</p><h2 id="result-item-title" className="question-title">{item.prompt}</h2>
      <ol className="result-options">{item.options.map((option, choice) => <li key={choice} className={`option ${choice === item.correctChoice ? "correct" : ""}`}>
        <span>{String.fromCharCode(65 + choice)}. {option}{choice === item.selectedChoice ? " · 선택한 답" : ""}{choice === item.correctChoice ? " · 정답" : ""}</span>
      </li>)}</ol>
      {item.selectedChoice === null && <p>선택한 답: 미응답</p>}
      <div className="feedback feedback-correct"><strong>합성 문항 해설</strong><p>{item.explanation}</p></div>
      <div className="row-actions"><Button variant="secondary" disabled={index === 0} onClick={() => setIndex(index - 1)}>이전 문항</Button><Button disabled={index === result.items.length - 1} onClick={() => setIndex(index + 1)}>다음 문항</Button><Link className="text-link" href={`/concepts/${item.conceptId}`}>관련 개념 보기</Link></div>
    </section>
  </div>;
}
