"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { listExams, listFlashcards, listQuizQuestions } from "@/lib/data";
import type { Question } from "@/lib/canonical/adapter";
import { useLearningState } from "@/lib/learning-state";
const exams = listExams();
const flashcards = listFlashcards();
const quizQuestions = listQuizQuestions();

export function FlashcardSession({ canonicalConceptIds = {} }: { canonicalConceptIds?: Record<string, string> }) {
  const [state, update] = useLearningState();
  const [index, setIndex] = useState(0);
  const [flipped, setFlipped] = useState(false);
  const card = flashcards[index];
  const mark = (known: boolean) => { const reviewed = [...new Set([...state.reviewed, card.conceptId])]; const wrong = known ? state.wrong.filter((id) => id !== card.conceptId) : [...new Set([...state.wrong, card.conceptId])]; update({ ...state, reviewed, wrong }); setFlipped(false); setIndex((index + 1) % flashcards.length); };
  return <div className="stack-lg"><div className="session-meta"><span>카드 {index + 1} / {flashcards.length}</span><span>진행 중 · 자동 저장</span></div><button className={`flashcard ${flipped ? "is-flipped" : ""}`} data-canonical-concept={canonicalConceptIds[card.conceptId] ?? "unmapped-demo-concept"} onClick={() => setFlipped(!flipped)} aria-label={flipped ? "카드 앞면 보기" : "정답 보기"}><span className="eyebrow">{flipped ? "ANSWER" : "QUESTION"}</span><span className="flashcard-copy">{flipped ? card.back : card.front}</span><span className="flash-hint">{flipped ? "다시 누르면 질문이 보여요" : "카드를 눌러 정답 확인"}</span></button><div className="row-actions"><Button variant="secondary" onClick={() => setFlipped(!flipped)}>{flipped ? "앞면 보기" : "정답 확인"}</Button>{flipped && <><Button variant="danger" onClick={() => mark(false)}>다시 복습</Button><Button onClick={() => mark(true)}>알고 있어요</Button></>}</div><p className="muted small">평가 결과는 개인 학습 상태이며 자격 취득이나 실무 역량을 증명하지 않습니다.</p></div>;
}

export function QuizSession({ canonicalQuestions }: { canonicalQuestions: readonly Question[] }) {
  const [state, update] = useLearningState();
  const [index, setIndex] = useState(0);
  const [choice, setChoice] = useState<number | null>(null);
  const [submitted, setSubmitted] = useState(false);
  const question = quizQuestions[index];
  const canonicalQuestion = canonicalQuestions[index];
  if (!canonicalQuestion) return <p role="alert">The selected question is not available in the validated DTO set.</p>;
  const renderedQuestion = canonicalQuestion ? { ...question, prompt: canonicalQuestion.prompt, options: canonicalQuestion.choices } : question;
  function submit() { if (choice === null) return; setSubmitted(true); const wrong = choice === question.answer ? state.wrong.filter((id) => id !== question.conceptId) : [...new Set([...state.wrong, question.conceptId])]; update({ ...state, wrong, completed: [...new Set([...state.completed, question.id])] }); }
  function next() { setIndex((index + 1) % quizQuestions.length); setChoice(null); setSubmitted(false); }
  return <div className="quiz-panel" data-canonical-question={canonicalQuestion?.id ?? "unavailable"}><div className="session-meta"><span>문제 {index + 1} / {quizQuestions.length}</span><span className="demo-label">DEMO ONLY · 합성 문항</span></div><h2 className="question-title">{renderedQuestion.prompt}</h2><fieldset className="options"><legend className="sr-only">답을 선택하세요</legend>{renderedQuestion.options.map((option, optionIndex) => <label key={option} className={`option ${choice === optionIndex ? "selected" : ""} ${submitted && optionIndex === question.answer ? "correct" : ""} ${submitted && choice === optionIndex && choice !== question.answer ? "incorrect" : ""}`}><input type="radio" name={question.id} value={optionIndex} checked={choice === optionIndex} onChange={() => !submitted && setChoice(optionIndex)} disabled={submitted} /><span className="option-index">{String.fromCharCode(65 + optionIndex)}</span><span>{option}</span></label>)}</fieldset>{submitted && <div className={`feedback ${choice === question.answer ? "feedback-correct" : "feedback-wrong"}`} role="status"><strong>{choice === question.answer ? "정답이에요" : "다시 살펴볼까요?"}</strong><p>{question.explanation}</p></div>}<div className="row-actions">{!submitted ? <Button onClick={submit} disabled={choice === null}>답안 제출</Button> : <Button onClick={next}>다음 문제 <span className="icon-[lucide--arrow-right]" aria-hidden="true" /></Button>}<Link className="text-link" href={`/concepts/${question.conceptId}`}>관련 개념 보기</Link></div></div>;
}

export function ExamSession({ canonicalQuestions }: { canonicalQuestions: readonly Question[] }) {
  const [selectedExamId, setSelectedExamId] = useState("");
  const [started, setStarted] = useState(false);
  const [finished, setFinished] = useState(false);
  const [index, setIndex] = useState(0);
  const [answers, setAnswers] = useState<Record<number, number>>({});
  const [seconds, setSeconds] = useState(600);
  const selectedExam = exams.find((exam) => exam.id === selectedExamId);
  useEffect(() => { if (!started || finished) return; const timer = window.setInterval(() => setSeconds((s) => { if (s <= 1) { setFinished(true); return 0; } return s - 1; }), 1000); return () => window.clearInterval(timer); }, [started, finished]);
  if (!selectedExamId) return <div className="exam-picker"><p className="eyebrow">CHOOSE A DEMO</p><h2>연습 유형을 선택하세요</h2><div className="exam-choice-list">{exams.map((exam) => <button key={exam.id} className="exam-choice" onClick={() => setSelectedExamId(exam.id)}><span className="exam-choice-icon icon-[lucide--clipboard-list]" aria-hidden="true"/><span><strong>{exam.title}</strong><small>{exam.label} · {exam.questions}문항 · {exam.duration}분 · DEMO ONLY</small></span><span className="icon-[lucide--chevron-right]" aria-hidden="true"/></button>)}</div><p className="muted small">모든 보기와 문항은 합성 데모입니다. 실제 시험 체계와 무관합니다.</p></div>;
  if (!started) return <div className="exam-start"><span className="exam-icon icon-[lucide--clipboard-check]" aria-hidden="true" /><h2>{selectedExam?.title}</h2><p>합성 데이터로 구성된 데모입니다. 실제 시험의 출제 기준이나 난이도를 나타내지 않습니다.</p><div className="exam-facts"><span>문제 <strong>{selectedExam?.questions}문항</strong></span><span>시간 <strong>{selectedExam?.duration}분</strong></span><span>기록 <strong>로컬 저장</strong></span></div><div className="row-actions exam-start-actions"><Button variant="secondary" onClick={() => setSelectedExamId("")}>다른 시험 선택</Button><Button onClick={() => { setSeconds((selectedExam?.duration ?? 10) * 60); setStarted(true); }}>데모 시작</Button></div></div>;
  if (finished) { const score = Object.entries(answers).filter(([i, a]) => quizQuestions[Number(i) % quizQuestions.length].answer === a).length; return <div className="result-panel"><span className="result-check icon-[lucide--circle-check]" aria-hidden="true" /><span className="eyebrow">DEMO RESULT</span><h2>연습을 마쳤어요</h2><p>응답 {Object.keys(answers).length}개 중 {score}개가 정답입니다.</p><p className="muted small">이 결과는 학습 연습 기록이며 자격·역량을 증명하지 않습니다.</p><Button onClick={() => { setStarted(false); setFinished(false); setSelectedExamId(""); setIndex(0); setAnswers({}); setSeconds(600); }}>다시 시작</Button></div>; }
  const canonicalQuestion = canonicalQuestions[index % canonicalQuestions.length];
  if (!canonicalQuestion) return <p role="alert">Exam question data is unavailable in the validated DTO set.</p>;
  const questionCount = selectedExam?.questions ?? 5;
  return <div className="quiz-panel" data-canonical-question={canonicalQuestion.id}><div className="exam-toolbar"><span>문제 {index + 1} / {questionCount}</span><span className="timer"><span className="icon-[lucide--timer]" aria-hidden="true" /> 남은 시간 {Math.floor(seconds / 60)}:{String(seconds % 60).padStart(2, "0")}</span><Button variant="secondary" onClick={() => setFinished(true)}>시험 제출</Button></div><h2 className="question-title">{canonicalQuestion.prompt}</h2><fieldset className="options"><legend className="sr-only">답을 선택하세요</legend>{canonicalQuestion.choices.map((option, i) => <label key={option} className={`option ${answers[index] === i ? "selected" : ""}`}><input type="radio" name={`exam-${index}`} checked={answers[index] === i} onChange={() => setAnswers({ ...answers, [index]: i })} /><span className="option-index">{String.fromCharCode(65 + i)}</span><span>{option}</span></label>)}</fieldset><div className="exam-bottom"><div className="question-jump" aria-label="문제 이동">{Array.from({ length: questionCount }, (_, i) => <button key={i} className={index === i ? "current" : answers[i] !== undefined ? "answered" : ""} onClick={() => setIndex(i)} aria-label={`${i + 1}번 문제로 이동`}>{i + 1}</button>)}</div><div className="row-actions"><Button variant="secondary" onClick={() => setIndex(Math.max(0, index - 1))} disabled={index === 0}>이전</Button><Button onClick={() => index === questionCount - 1 ? setFinished(true) : setIndex(index + 1)}>{index === questionCount - 1 ? "결과 보기" : "다음"}</Button></div></div></div>;
}

export function ReviewAction({ conceptId }: { conceptId: string }) {
  const [state, update] = useLearningState();
  const done = state.reviewed.includes(conceptId);
  return <Button variant={done ? "secondary" : "primary"} onClick={() => update({ ...state, reviewed: [...new Set([...state.reviewed, conceptId])] })}>{done ? "오늘 복습 완료" : "복습 완료로 표시"}</Button>;
}

export function LearningStatus() {
  const [state] = useLearningState();
  return <span className="local-status">{state.completed.length + state.reviewed.length}개 학습 기록 · 이 기기에 저장</span>;
}
