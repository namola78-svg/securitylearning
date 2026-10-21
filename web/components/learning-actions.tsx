"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { useLearningState } from "@/lib/learning-state";
import { flashcardHref, getFlashcardCatalog, type FlashcardCatalogItem, type FlashcardFilters, type SelectionIssue } from "@/lib/flashcard-catalog";
import type { UiLocale } from "@/lib/locale";

const defaultFlashcardCatalog = getFlashcardCatalog();
const defaultFlashcards = defaultFlashcardCatalog.status === "ready" ? defaultFlashcardCatalog.items : [];
const flashcardCopy: Record<UiLocale, {
  position: (current: number, total: number) => string;
  saved: string;
  flipLabel: string;
  answer: string;
  question: string;
  previous: string;
  next: string;
  showFront: string;
  showAnswer: string;
  reviewAgain: string;
  knowIt: string;
  scope: string;
  empty: string;
  choose: string;
  unavailable: string;
  noJsAnswer: string;
}> = {
  ko: {
    position: (current, total) => `카드 ${current} / ${total}`, saved: "복습 결과만 이 기기에 저장", flipLabel: "플래시카드 뒤집기", answer: "ANSWER", question: "QUESTION",
    previous: "이전 카드", next: "다음 카드", showFront: "앞면 보기", showAnswer: "정답 확인", reviewAgain: "다시 복습", knowIt: "알고 있어요",
    scope: "평가 결과는 개인 학습 상태이며 자격 취득이나 실무 역량을 증명하지 않습니다.", empty: "현재 필터와 일치하는 카드가 없습니다.", choose: "카드를 선택해 주세요.", unavailable: "선택한 카드를 사용할 수 없습니다.", noJsAnswer: "JavaScript 없이 정답 보기",
  },
  en: {
    position: (current, total) => `Card ${current} / ${total}`, saved: "Review state is saved on this device only", flipLabel: "Flip flashcard", answer: "ANSWER", question: "QUESTION",
    previous: "Previous card", next: "Next card", showFront: "Show question", showAnswer: "Show answer", reviewAgain: "Review again", knowIt: "I know this",
    scope: "This is personal learning state and does not prove a qualification or professional competence.", empty: "No cards match these filters.", choose: "Choose a card to continue.", unavailable: "The selected card is unavailable.", noJsAnswer: "Reveal answer without JavaScript",
  },
};

type FlashcardSessionProps = {
  cards?: readonly FlashcardCatalogItem[];
  selectedCardId?: string | null;
  selectionIssue?: SelectionIssue;
  filters?: FlashcardFilters;
  canonicalConceptIds?: Record<string, string>;
  uiLocale?: UiLocale;
  showCatalog?: boolean;
};

function cardIndex(cards: readonly FlashcardCatalogItem[], id: string | null | undefined): number {
  if (id === undefined) return cards.length > 0 ? 0 : -1;
  return id === null ? -1 : cards.findIndex(({ card }) => card.id === id);
}

export function FlashcardSession({ cards = defaultFlashcards, selectedCardId, selectionIssue = null, filters = { courseId: null, unit: null, search: "" }, canonicalConceptIds = {}, uiLocale = "ko", showCatalog = false }: FlashcardSessionProps) {
  const [state, update] = useLearningState();
  const [index, setIndex] = useState(() => cardIndex(cards, selectedCardId));
  const [flipped, setFlipped] = useState(false);
  const item = cards[index];
  const card = item?.card;
  const copy = flashcardCopy[uiLocale];

  useEffect(() => {
    function restoreFromUrl() {
      const cardIds = new URL(window.location.href).searchParams.getAll("card");
      const restoredIndex = cardIds.length === 1 ? cards.findIndex(({ card: candidate }) => candidate.id === cardIds[0]) : -1;
      setIndex(restoredIndex);
      setFlipped(false);
    }
    window.addEventListener("popstate", restoreFromUrl);
    return () => window.removeEventListener("popstate", restoreFromUrl);
  }, [cards]);

  const moveTo = (nextIndex: number) => {
    if (nextIndex < 0 || nextIndex >= cards.length) return;
    if (nextIndex === index) return;
    window.history.pushState(window.history.state, "", flashcardHref(filters, cards[nextIndex].card.id));
    setIndex(nextIndex);
    setFlipped(false);
  };
  const mark = (known: boolean) => {
    if (!card) return;
    const reviewed = [...new Set([...state.reviewed, card.conceptId])];
    const wrong = known
      ? state.wrong.filter((id) => id !== card.conceptId)
      : [...new Set([...state.wrong, card.conceptId])];
    update({ ...state, reviewed, wrong });
    setFlipped(false);
    moveTo(Math.min(index + 1, cards.length - 1));
  };

  if (cards.length === 0) return <p className="empty-state" role="status">{copy.empty}</p>;
  if (!card || !item) return <div className="stack-md" role="status">
    <p>{selectionIssue ? copy.unavailable : copy.choose}</p>
    {selectionIssue && <ul aria-label={uiLocale === "en" ? "Available cards" : "이용 가능한 카드"}>{cards.map(({ card: option, concept, course }) => <li key={option.id}><Link href={flashcardHref(filters, option.id)}><span lang="ko">{option.front}</span> · {course.shortName} · {concept.unit}</Link></li>)}</ul>}
  </div>;

  return <div className="stack-lg">
    <p className="demo-label">DEMO ONLY · {item.course.shortName} · {item.concept.unit}</p>
    {showCatalog && <nav aria-label={uiLocale === "en" ? "Matching flashcards" : "검색된 플래시카드"}><ul>{cards.map(({ card: option, concept, course }) => <li key={option.id}><Link href={flashcardHref(filters, option.id)} aria-current={option.id === card.id ? "page" : undefined}><span lang="ko">{option.front}</span> · {course.shortName} · {concept.unit}</Link></li>)}</ul></nav>}
    <div className="session-meta"><span id="flashcard-position" aria-current="step">{copy.position(index + 1, cards.length)}</span><span>{copy.saved}</span></div>
    <button type="button" className={`flashcard ${flipped ? "is-flipped" : ""}`} data-canonical-concept={canonicalConceptIds[card.conceptId] ?? "unmapped-demo-concept"} onClick={() => setFlipped((current) => !current)} aria-label={copy.flipLabel} aria-pressed={flipped} aria-describedby="flashcard-position flashcard-copy">
      <span className="eyebrow">{flipped ? copy.answer : copy.question}</span>
      <span className="flashcard-copy" id="flashcard-copy" lang="ko">{flipped ? card.back : card.front}</span>
      <span className="flash-hint">{flipped ? (uiLocale === "en" ? "Select again to show the question" : "다시 누르면 질문이 보여요") : (uiLocale === "en" ? "Select the card to reveal the answer" : "카드를 눌러 정답 확인")}</span>
    </button>
    <noscript><details className="flashcard-nojs-answer"><summary>{copy.noJsAnswer}</summary><p lang="ko">{card.back}</p></details></noscript>
    <nav className="flashcard-navigation" aria-label={uiLocale === "en" ? "Flashcard navigation" : "플래시카드 이동"}>
      <Button type="button" variant="secondary" onClick={() => moveTo(index - 1)} disabled={index === 0}>{copy.previous}</Button>
      <Button type="button" variant="secondary" onClick={() => moveTo(index + 1)} disabled={index === cards.length - 1}>{copy.next}</Button>
    </nav>
    <div className="row-actions">
      <Button type="button" variant="secondary" onClick={() => setFlipped((current) => !current)} aria-label={flipped ? (uiLocale === "en" ? "Show question" : "앞면 보기") : (uiLocale === "en" ? "Reveal answer" : "정답 보기")} aria-pressed={flipped}>{flipped ? copy.showFront : copy.showAnswer}</Button>
      {flipped && <><Button type="button" variant="danger" onClick={() => mark(false)}>{copy.reviewAgain}</Button><Button type="button" onClick={() => mark(true)}>{copy.knowIt}</Button></>}
    </div>
    <p className="muted small">{copy.scope}</p>
  </div>;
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
