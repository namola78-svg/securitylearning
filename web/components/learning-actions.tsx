"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { listFlashcards } from "@/lib/data";
import { useLearningState } from "@/lib/learning-state";
const flashcards = listFlashcards();

export function FlashcardSession({ canonicalConceptIds = {} }: { canonicalConceptIds?: Record<string, string> }) {
  const [state, update] = useLearningState();
  const [index, setIndex] = useState(0);
  const [flipped, setFlipped] = useState(false);
  const card = flashcards[index];
  const mark = (known: boolean) => { const reviewed = [...new Set([...state.reviewed, card.conceptId])]; const wrong = known ? state.wrong.filter((id) => id !== card.conceptId) : [...new Set([...state.wrong, card.conceptId])]; update({ ...state, reviewed, wrong }); setFlipped(false); setIndex((index + 1) % flashcards.length); };
  return <div className="stack-lg"><div className="session-meta"><span>카드 {index + 1} / {flashcards.length}</span><span>진행 중 · 자동 저장</span></div><button className={`flashcard ${flipped ? "is-flipped" : ""}`} data-canonical-concept={canonicalConceptIds[card.conceptId] ?? "unmapped-demo-concept"} onClick={() => setFlipped(!flipped)} aria-label={flipped ? "카드 앞면 보기" : "정답 보기"}><span className="eyebrow">{flipped ? "ANSWER" : "QUESTION"}</span><span className="flashcard-copy">{flipped ? card.back : card.front}</span><span className="flash-hint">{flipped ? "다시 누르면 질문이 보여요" : "카드를 눌러 정답 확인"}</span></button><div className="row-actions"><Button variant="secondary" onClick={() => setFlipped(!flipped)}>{flipped ? "앞면 보기" : "정답 확인"}</Button>{flipped && <><Button variant="danger" onClick={() => mark(false)}>다시 복습</Button><Button onClick={() => mark(true)}>알고 있어요</Button></>}</div><p className="muted small">평가 결과는 개인 학습 상태이며 자격 취득이나 실무 역량을 증명하지 않습니다.</p></div>;
}

export { QuizSession } from "./demo-quiz";
export { ExamSession } from "./demo-exam";

export function ReviewAction({ conceptId }: { conceptId: string }) {
  const [state, update] = useLearningState();
  const done = state.reviewed.includes(conceptId);
  return <Button variant={done ? "secondary" : "primary"} onClick={() => update({ ...state, reviewed: [...new Set([...state.reviewed, conceptId])] })}>{done ? "오늘 복습 완료" : "복습 완료로 표시"}</Button>;
}

export function LearningStatus() {
  const [state] = useLearningState();
  return <span className="local-status">{state.completed.length + state.reviewed.length}개 학습 기록 · 이 기기에 저장</span>;
}
