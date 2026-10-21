"use client";

import { useRef, useState } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { DemoCapacityNotice } from "@/components/demo-capacity-notice";
import type { Question } from "@/lib/canonical/adapter";
import { withSearchReturn } from "@/lib/search-navigation";
import { listQuizQuestions } from "@/lib/data";
import type { DemoAttempt, DemoResult } from "@/lib/demo-assessment";
import { DemoCapacityError, startDemoAttempt, submitDemoAttempt } from "@/lib/demo-assessment-client";
import { saveDemoResult } from "@/lib/learning-state";
import { newDemoCreation, type DemoCreation } from "@/lib/demo-creation";

const questions = listQuizQuestions();
export function QuizSession({ canonicalQuestions, initialQuestionId = questions[0].id, searchHref }: { canonicalQuestions: readonly Question[]; initialQuestionId?: string; searchHref?: string }) {
  const [index, setIndex] = useState(() => Math.max(0, questions.findIndex(question => question.id === initialQuestionId)));
  const [choice, setChoice] = useState<number | null>(null);
  const [attempt, setAttempt] = useState<DemoAttempt | null>(null);
  const [result, setResult] = useState<DemoResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [capacityReached, setCapacityReached] = useState(false);
  const creation = useRef<DemoCreation | null>(null);
  const question = questions[index];
  const canonical = canonicalQuestions.find(item => item.id === `question:demo.${question.id}`);
  if (!canonical) return <p role="alert">검증된 합성 문항을 사용할 수 없습니다.</p>;
  const reviewed = result?.items[0];

  async function submit() {
    if (busy || choice === null || result) return;
    setBusy(true); setError(""); setCapacityReached(false);
    try {
      const assessmentId = `quiz-${question.id}`;
      if (!attempt && creation.current?.assessmentId !== assessmentId) creation.current = newDemoCreation(assessmentId);
      const current = attempt ?? await startDemoAttempt(assessmentId, creation.current!);
      const item = current.items[0];
      if (!canonical || current.assessmentId !== `quiz-${question.id}` || current.items.length !== 1
        || !item || item.questionId !== question.id || item.canonicalQuestionId !== canonical.id
        || item.conceptId !== question.conceptId || item.prompt !== canonical.prompt
        || item.options.length !== canonical.choices.length || item.options.some((option, i) => option !== canonical.choices[i])) {
        throw new Error("화면의 문항과 현재 서버 구성이 다릅니다. 새로고침한 뒤 다시 풀어 주세요.");
      }
      creation.current = null; setAttempt(current);
      const graded = await submitDemoAttempt(current, [{ itemId: current.items[0].itemId, choice }]);
      saveDemoResult(graded); setChoice(graded.items[0].selectedChoice); setResult(graded);
    } catch (cause) { setCapacityReached(cause instanceof DemoCapacityError); setError(cause instanceof Error ? cause.message : "채점 요청을 처리하지 못했습니다."); }
    finally { setBusy(false); }
  }
  function next() {
    creation.current = null;
    setIndex((index + 1) % questions.length); setChoice(null); setAttempt(null); setResult(null); setError(""); setCapacityReached(false);
  }
  return <div className="quiz-panel" data-canonical-question={canonical.id} aria-busy={busy}>
    <div className="session-meta"><span>문제 {index + 1} / {questions.length}</span><span className="demo-label">DEMO ONLY · 합성 문항</span></div>
    <h2 className="question-title">{canonical.prompt}</h2>
    <fieldset className="options" disabled={busy || !!result}><legend className="sr-only">답을 선택하세요</legend>
      {canonical.choices.map((option, optionIndex) => <label key={option} className={`option ${choice === optionIndex ? "selected" : ""} ${reviewed?.correctChoice === optionIndex ? "correct" : ""} ${reviewed && choice === optionIndex && reviewed.outcome !== "correct" ? "incorrect" : ""}`}>
        <input type="radio" name={question.id} checked={choice === optionIndex} onChange={() => setChoice(optionIndex)} />
        <span className="option-index">{String.fromCharCode(65 + optionIndex)}</span><span>{option}</span>
      </label>)}
    </fieldset>
    {capacityReached ? <DemoCapacityNotice searchHref={searchHref}/> : error && <div><p role="alert">{error}</p><div className="row-actions">
      <Button variant="secondary" disabled={busy} onClick={() => { creation.current = null; setAttempt(null); setChoice(null); setError(""); }}>새 문항 시도</Button>
      {attempt && <Link href={withSearchReturn(`/exams/results/${attempt.attemptId}`, searchHref)} className="text-link">제출 결과 다시 확인</Link>}
    </div></div>}
    {reviewed && <div className={`feedback ${reviewed.outcome === "correct" ? "feedback-correct" : "feedback-wrong"}`} role="status">
      <strong>{reviewed.outcome === "correct" ? "정답이에요" : "다시 살펴볼까요?"}</strong><p>{reviewed.explanation}</p>
    </div>}
    <div className="row-actions">{!result ? <Button onClick={submit} disabled={choice === null || busy}>{busy ? "서버 채점 중…" : "답안 제출"}</Button> : <Button onClick={next}>다음 문제</Button>}
      <Link className="text-link" href={withSearchReturn(`/concepts/${question.conceptId}`, searchHref)}>관련 개념 보기</Link>
      {result && <Link className="text-link" href={withSearchReturn(`/exams/results/${result.attemptId}`, searchHref)}>제출 결과 보기</Link>}
    </div>
  </div>;
}
