"use client";

import { useEffect, useId, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { DemoCapacityNotice } from "@/components/demo-capacity-notice";
import { DemoRecoveryHelp } from "@/components/demo-recovery-help";
import type { Question } from "@/lib/canonical/adapter";
import { listExams } from "@/lib/data";
import type { DemoAttempt, DemoResult } from "@/lib/demo-assessment";
import { activeDemoId, DemoAttemptUnavailableError, DemoCapacityError, forgetDemo, readDemoAnswers, readDemoAttempt, readDemoMarks, readDemoPosition, rememberDemo, rememberDemoAnswers, rememberDemoMarks, rememberDemoPosition, startDemoAttempt, submitDemoAttempt } from "@/lib/demo-assessment-client";
import { withSearchReturn } from "@/lib/search-navigation";
import { saveDemoResult } from "@/lib/learning-state";
import { newDemoCreation, type DemoCreation } from "@/lib/demo-creation";

const exams = listExams();
export function ExamSession({ canonicalQuestions, searchHref }: { canonicalQuestions: readonly Question[]; searchHref?: string }) {
  const router = useRouter();
  const [selectedId, setSelectedId] = useState("");
  const [attempt, setAttempt] = useState<DemoAttempt | null>(null);
  const [index, setIndex] = useState(0);
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [busy, setBusy] = useState(false);
  const [recovering, setRecovering] = useState(true);
  const [error, setError] = useState("");
  const [capacityReached, setCapacityReached] = useState(false);
  const [recoveryError, setRecoveryError] = useState("");
  const [recoveryUnavailable, setRecoveryUnavailable] = useState(false);
  const [recoveryVersion, setRecoveryVersion] = useState(0);
  const [seconds, setSeconds] = useState(0);
  const [checking, setChecking] = useState(false);
  const [leaving, setLeaving] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [draftSaved, setDraftSaved] = useState(true);
  const [marks, setMarks] = useState<string[]>([]);
  const [marksSaved, setMarksSaved] = useState(true);
  const checkId = useId();
  const submitting = useRef(false);
  const creation = useRef<DemoCreation | null>(null);
  const attemptedTimeout = useRef<string | null>(null);
  const leaveNotice = useRef<HTMLElement | null>(null);
  const leaveTrigger = useRef<HTMLButtonElement | null>(null);
  const submitNotice = useRef<HTMLElement | null>(null);
  const submitTrigger = useRef<HTMLButtonElement | null>(null);
  const questionTitle = useRef<HTMLHeadingElement | null>(null);
  const focusReview = useRef(false);
  const chooserTitle = useRef<HTMLHeadingElement | null>(null);
  const selected = exams.find(exam => exam.id === selectedId);

  useEffect(() => {
    if (leaving) leaveNotice.current?.focus();
    else if (!attempt && leaveTrigger.current) {
      chooserTitle.current?.focus(); leaveTrigger.current = null;
    }
  }, [leaving, attempt]);
  useEffect(() => { if (confirming) submitNotice.current?.focus(); }, [confirming]);
  useEffect(() => {
    if (!confirming && focusReview.current) {
      focusReview.current = false;
      questionTitle.current?.focus({ preventScroll: true });
      questionTitle.current?.scrollIntoView?.({ block: "center", behavior: "instant" });
    }
  }, [confirming, checking, index]);

  function showResult(result: DemoResult) {
    saveDemoResult(result); forgetDemo(result.attemptId);
    router.push(withSearchReturn(`/exams/results/${result.attemptId}`, searchHref));
  }
  useEffect(() => {
    const id = activeDemoId();
    const controller = new AbortController();
    async function recover() {
      try {
        if (id) {
          const restored = await readDemoAttempt(id, controller.signal);
          if (controller.signal.aborted) return;
          if (restored.status === "submitted") {
            saveDemoResult(restored); forgetDemo(id); router.replace(withSearchReturn(`/exams/results/${id}`, searchHref)); return;
          }
          setSelectedId(restored.assessmentId); setAttempt(restored); setAnswers(readDemoAnswers(restored));
          setIndex(readDemoPosition(restored));
          setMarks(readDemoMarks(restored)); setMarksSaved(true);
        }
      } catch (cause) {
        if (!controller.signal.aborted) { setRecoveryUnavailable(cause instanceof DemoAttemptUnavailableError); setRecoveryError(cause instanceof Error ? cause.message : "데모를 복구하지 못했습니다."); }
      } finally { if (!controller.signal.aborted) setRecovering(false); }
    }
    void recover();
    return () => controller.abort();
  }, [router, recoveryVersion, searchHref]);
  useEffect(() => {
    if (!attempt) return;
    function tick() {
      setSeconds(Math.max(0, Math.ceil((Date.parse(attempt!.createdAt) + attempt!.durationSeconds * 1000 - Date.now()) / 1000)));
    }
    tick();
    const timer = window.setInterval(tick, 1000);
    return () => window.clearInterval(timer);
  }, [attempt]);
  useEffect(() => {
    if (!attempt || seconds !== 0 || attemptedTimeout.current === attempt.attemptId || Date.now() < Date.parse(attempt.createdAt) + attempt.durationSeconds * 1000) return;
    attemptedTimeout.current = attempt.attemptId;
    // Submit through the same server boundary; a failed request retains the draft for a manual retry.
    void submit();
    // The current draft is intentionally captured at the timer boundary.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [attempt, seconds]);

  async function start() {
    if (!selected || busy) return;
    setBusy(true); setError(""); setCapacityReached(false);
    try {
      if (creation.current?.assessmentId !== selected.id) creation.current = newDemoCreation(selected.id);
      const created = await startDemoAttempt(selected.id, creation.current);
      if (created.items.some(item => !canonicalQuestions.some(question => question.id === item.canonicalQuestionId))) {
        throw new Error("검증된 합성 문항 집합과 데모 구성이 일치하지 않습니다.");
      }
      creation.current = null;
      const old = activeDemoId(); if (old) forgetDemo(old);
      rememberDemo(created.attemptId); setAnswers({}); setIndex(0); setChecking(false); setConfirming(false); setDraftSaved(true); setMarks([]); setMarksSaved(true); setRecoveryError(""); setAttempt(created);
    } catch (cause) { setCapacityReached(cause instanceof DemoCapacityError); setError(cause instanceof Error ? cause.message : "데모를 시작하지 못했습니다."); }
    finally { setBusy(false); }
  }
  function requestSubmission(trigger: HTMLButtonElement) {
    if (!attempt || busy || submitting.current) return;
    submitTrigger.current = trigger; setLeaving(false); setConfirming(true);
    submitNotice.current?.focus();
  }
  async function submit() {
    if (!attempt || submitting.current) return;
    submitting.current = true; setBusy(true); setError("");
    try {
      const result = await submitDemoAttempt(attempt, attempt.items.map(item => ({ itemId: item.itemId, choice: answers[item.itemId] ?? null })));
      showResult(result);
    } catch (cause) { setError(cause instanceof Error ? cause.message : "채점 요청을 처리하지 못했습니다."); }
    finally { submitting.current = false; setBusy(false); }
  }
  function choose(choice: number) {
    if (!attempt || busy || submitting.current) return;
    const next = { ...answers, [attempt.items[index].itemId]: choice };
    setAnswers(next); setDraftSaved(rememberDemoAnswers(attempt.attemptId, next));
  }
  function clearChoice() {
    if (!attempt || busy || submitting.current) return;
    const next = { ...answers };
    delete next[attempt.items[index].itemId];
    setAnswers(next); setDraftSaved(rememberDemoAnswers(attempt.attemptId, next));
  }
  function goToItem(number: number) {
    if (!attempt || busy || submitting.current || !Number.isInteger(number) || !attempt.items[number]) return;
    setIndex(number); rememberDemoPosition(attempt.attemptId, attempt.items[number].itemId);
  }
  function goToNextUnanswered() {
    if (!attempt || busy || submitting.current) return;
    for (let offset = 1; offset <= attempt.items.length; offset++) {
      const number = (index + offset) % attempt.items.length;
      if (answers[attempt.items[number].itemId] === undefined) { goToItem(number); return; }
    }
  }
  function toggleMark() {
    if (!attempt || busy || submitting.current) return;
    const itemId = attempt.items[index].itemId;
    const next = marks.includes(itemId) ? marks.filter(id => id !== itemId) : [...marks, itemId];
    setMarks(next); setMarksSaved(rememberDemoMarks(attempt.attemptId, next));
  }
  function goToNextMarked() {
    if (!attempt || busy || submitting.current) return;
    for (let offset = 1; offset <= attempt.items.length; offset++) {
      const number = (index + offset) % attempt.items.length;
      if (marks.includes(attempt.items[number].itemId)) { goToItem(number); return; }
    }
  }
  function returnToReview(target: "unanswered" | "marked") {
    if (!attempt || !confirming || busy || submitting.current) return;
    if (!attempt.items.some(item => target === "unanswered" ? answers[item.itemId] === undefined : marks.includes(item.itemId))) return;
    focusReview.current = true;
    if (target === "unanswered") goToNextUnanswered(); else goToNextMarked();
    setChecking(true); setConfirming(false);
  }
  function retryRecovery() {
    setRecovering(true); setRecoveryError(""); setError(""); setCapacityReached(false); setRecoveryVersion(value => value + 1);
  }
  function discardAttempt() {
    if (!attempt || !leaving || busy || submitting.current) return;
    forgetDemo(attempt.attemptId); setAttempt(null); setSelectedId(""); setAnswers({}); setIndex(0);
    setChecking(false); setConfirming(false); setDraftSaved(true); setMarks([]); setMarksSaved(true); setError(""); setLeaving(false);
  }
  const recoveryNotice = recoveryError && !capacityReached ? <section className="demo-recovery-notice" aria-labelledby={`${checkId}-recovery-title`}>
    <h2 id={`${checkId}-recovery-title`}>저장된 시도 복구</h2><p role="alert">{recoveryError}</p>
    <Button variant="secondary" onClick={retryRecovery}>저장된 시도 다시 확인</Button>
    {recoveryUnavailable ? <DemoRecoveryHelp searchHref={searchHref} historyOnPage/>
      : <p className="muted small">기존 답안을 이어가려면 다시 확인하세요. 새 데모는 빈 답안으로 시작합니다.</p>}
  </section> : null;
  const alert = capacityReached ? <DemoCapacityNotice onResume={recoveryError ? retryRecovery : undefined} historyHref="#demo-history-title" showSavedLink={false} searchHref={searchHref}/>
    : error ? <div><p role="alert">{error}</p>{attempt && <p><Link className="text-link" href={withSearchReturn(`/exams/results/${attempt.attemptId}`, searchHref)}>서버의 제출 결과 확인</Link></p>}</div> : null;
  if (recovering) return <p>이 탭의 데모 기록을 확인하고 있습니다…</p>;
  if (!selectedId) return <div className="exam-picker">{recoveryNotice}{alert}<p className="eyebrow">CHOOSE A DEMO</p><h2 ref={chooserTitle} tabIndex={-1}>연습 유형을 선택하세요</h2>
    <div className="exam-choice-list">{exams.map(exam => <button key={exam.id} className="exam-choice" onClick={() => { setSelectedId(exam.id); setError(""); setCapacityReached(false); }}>
      <span className="exam-choice-icon icon-[lucide--clipboard-list]" aria-hidden="true"/><span><strong>{exam.title}</strong><small>{exam.label} · {exam.questions}문항 · {exam.duration}분 · DEMO ONLY</small></span>
    </button>)}</div><p className="muted small">합성 문항을 반복 사용하는 연습입니다. 실제 시험 체계와 무관합니다.</p></div>;
  if (!attempt) return <div className="exam-start" aria-busy={busy}>{recoveryNotice}{alert}<h2>{selected?.title}</h2>
    <p>서버가 합성 데모를 채점합니다. 시도와 결과는 30분 뒤 만료되며 서버 재시작 시 사라집니다.</p>
    <div className="exam-facts"><span>문제 <strong>{selected?.questions}문항</strong></span><span>시간 <strong>{selected?.duration}분</strong></span><span>기록 <strong>이 브라우저의 데모</strong></span></div>
    <div className="row-actions exam-start-actions"><Button variant="secondary" disabled={busy} onClick={() => setSelectedId("")}>다른 시험 선택</Button><Button onClick={start} disabled={busy}>{busy ? "준비 중…" : "데모 시작"}</Button></div>
  </div>;
  const item = attempt.items[index];
  if (!item || !canonicalQuestions.some(question => question.id === item.canonicalQuestionId)) return <p role="alert">검증된 합성 문항을 사용할 수 없습니다.</p>;
  const answered = attempt.items.filter(entry => answers[entry.itemId] !== undefined).length;
  const unanswered = attempt.items.length - answered;
  return <div className="quiz-panel" data-canonical-question={item.canonicalQuestionId} aria-busy={busy}>{alert}
    <div className="exam-toolbar"><span>문제 {index + 1} / {attempt.items.length}</span><span className="timer">남은 시간 {Math.floor(seconds / 60)}:{String(seconds % 60).padStart(2, "0")}</span><div className="exam-toolbar-actions"><Button variant="secondary" disabled={busy} aria-expanded={checking} aria-controls={checking ? checkId : undefined} onClick={() => setChecking(value => !value)}>{checking ? "점검 닫기" : "답안 점검"}</Button><Button variant="secondary" disabled={busy} aria-expanded={confirming} aria-controls={confirming ? `${checkId}-submit` : undefined} onClick={event => requestSubmission(event.currentTarget)}>시험 제출</Button></div></div>
    <p className="exam-progress muted small" aria-live="polite" aria-atomic="true">응답 {answered} / {attempt.items.length} · 미응답 {unanswered}</p>
    {confirming && <section className="demo-recovery-notice" id={`${checkId}-submit`} ref={submitNotice} tabIndex={-1} aria-labelledby={`${checkId}-submit-title`} aria-describedby={`${checkId}-submit-counts ${checkId}-submit-description`}>
      <h2 id={`${checkId}-submit-title`}>현재 답안을 제출할까요?</h2>
      <p id={`${checkId}-submit-counts`} aria-live="polite" aria-atomic="true">응답 {answered}개 · 미응답 {unanswered}개 · 검토 표시 {marks.length}개</p>
      <p id={`${checkId}-submit-description`}>제출하면 답안을 바꿀 수 없습니다. 미응답 문항도 제출할 수 있습니다. 확인 중에도 시간이 끝나면 현재 답안이 자동 제출됩니다.</p>
      <div className="row-actions"><Button variant="secondary" disabled={busy} onClick={() => {
        if (busy || submitting.current) return;
        setConfirming(false); submitTrigger.current?.focus();
      }}>답안 다시 확인</Button><Button disabled={busy} onClick={submit}>제출하고 결과 보기</Button></div>
      <div className="row-actions"><Button variant="secondary" disabled={busy || unanswered === 0} onClick={() => returnToReview("unanswered")}>미응답 문항 확인</Button><Button variant="secondary" disabled={busy || marks.length === 0} onClick={() => returnToReview("marked")}>검토 표시 문항 확인</Button></div>
    </section>}
    {checking && <section className="exam-answer-check" id={checkId} aria-labelledby={`${checkId}-title`}>
      <h2 id={`${checkId}-title`}>제출 전 답안 점검</h2><p className="muted small">응답 여부를 확인하고 문항으로 이동하세요. 답안은 제출 전까지 바꿀 수 있으며 미응답 문항도 제출할 수 있습니다.</p>
      {unanswered === 0 && <p className="muted small">미응답 문항이 없습니다.</p>}
      <p className="muted small" aria-live="polite" aria-atomic="true">검토 표시 {marks.length}개</p>
      <p className="sr-only" id={`${checkId}-marked`}>나중에 검토할 문항입니다.</p>
      <div className="row-actions"><Button variant="secondary" disabled={busy || unanswered === 0} onClick={goToNextUnanswered}>다음 미응답 문제로 이동</Button><Button variant="secondary" disabled={busy || marks.length === 0} onClick={goToNextMarked}>다음 검토 표시로 이동</Button></div>
      <div className="answer-check-grid">{attempt.items.map((entry, number) => <Button key={entry.itemId} variant="secondary" disabled={busy} aria-current={index === number ? "step" : undefined} aria-describedby={marks.includes(entry.itemId) ? `${checkId}-marked` : undefined} aria-label={`${number + 1}번 문제 보기 · ${answers[entry.itemId] === undefined ? "미응답" : "응답"}${marks.includes(entry.itemId) ? " · 검토 표시" : ""}`} onClick={() => goToItem(number)}>{number + 1}번 · {answers[entry.itemId] === undefined ? "미응답" : "응답"}{marks.includes(entry.itemId) ? " · 검토" : ""}</Button>)}</div>
    </section>}
    <h2 className="question-title" ref={questionTitle} tabIndex={-1}>{item.prompt}</h2>
    <fieldset className="options" disabled={busy}><legend className="sr-only">답을 선택하세요</legend>{item.options.map((option, choice) => <label key={choice} className={`option ${answers[item.itemId] === choice ? "selected" : ""}`}>
      <input type="radio" name={item.itemId} checked={answers[item.itemId] === choice} onChange={() => choose(choice)}/><span className="option-index">{String.fromCharCode(65 + choice)}</span><span>{option}</span>
    </label>)}</fieldset>
    <div className="row-actions"><Button variant="secondary" disabled={busy || answers[item.itemId] === undefined} onClick={clearChoice}>선택 지우기</Button><Button variant={marks.includes(item.itemId) ? "primary" : "secondary"} disabled={busy} aria-pressed={marks.includes(item.itemId)} onClick={toggleMark}>{marks.includes(item.itemId) && <span aria-hidden="true">✓ </span>}나중에 검토</Button></div>
    {!marksSaved && <p className="muted small" role="status">검토 표시는 이 탭에서 유지됩니다. 새로고침하면 마지막 표시 변경을 잃을 수 있습니다.</p>}
    {!draftSaved && <p className="muted small" role="status">이 탭의 답안은 유지됩니다. 브라우저 저장을 확인할 수 없어 새로고침하면 마지막 변경을 잃을 수 있습니다.</p>}
    <p className="muted small">미응답 문항도 제출할 수 있습니다. {draftSaved ? "새로고침하면 이 탭에 저장된 답안을 복구합니다." : "현재 탭에서 계속 풀거나 답안을 제출할 수 있습니다."}</p>
    <div className="exam-bottom"><div className="question-jump" aria-label="문제 이동">{attempt.items.map((item, number) => <button key={item.itemId} disabled={busy} aria-current={index === number ? "step" : undefined} className={index === number ? "current" : answers[item.itemId] !== undefined ? "answered" : ""} onClick={() => goToItem(number)} aria-label={`${number + 1}번 문제로 이동`}>{number + 1}</button>)}</div>
      <div className="row-actions"><Button variant="secondary" disabled={index === 0 || busy} onClick={() => goToItem(index - 1)}>이전</Button><Button disabled={busy} aria-expanded={index === attempt.items.length - 1 ? confirming : undefined} aria-controls={index === attempt.items.length - 1 && confirming ? `${checkId}-submit` : undefined} onClick={event => index === attempt.items.length - 1 ? requestSubmission(event.currentTarget) : goToItem(index + 1)}>{index === attempt.items.length - 1 ? "결과 보기" : "다음"}</Button></div>
    </div>
    <div className="row-actions"><Button variant="secondary" disabled={busy} aria-expanded={leaving} aria-controls={leaving ? `${checkId}-leave` : undefined} onClick={event => {
      if (busy || submitting.current) return;
      leaveTrigger.current = event.currentTarget; setConfirming(false); setLeaving(true);
    }}>이 시도 나가기</Button></div>
    {leaving && <section className="demo-recovery-notice" id={`${checkId}-leave`} ref={leaveNotice} tabIndex={-1} aria-labelledby={`${checkId}-leave-title`} aria-describedby={`${checkId}-leave-description`}>
      <h2 id={`${checkId}-leave-title`}>답안을 지우고 나갈까요?</h2>
      <p id={`${checkId}-leave-description`}>나가면 이 탭의 답안과 문제 위치가 지워져 이어 풀 수 없습니다. 시간이 끝나면 현재 답안이 자동 제출됩니다.</p>
      <div className="row-actions"><Button variant="secondary" disabled={busy} onClick={() => {
        if (busy || submitting.current) return;
        setLeaving(false); leaveTrigger.current?.focus();
      }}>계속 풀기</Button><Button variant="danger" disabled={busy} onClick={discardAttempt}>답안 지우고 나가기</Button></div>
    </section>}
  </div>;
}
