"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { getConcept, listExams, listQuizQuestions } from "@/lib/data";
import { routeConceptId, routeCredentialId, type Question } from "@/lib/canonical/adapter";
import { useLearningState } from "@/lib/learning-state";
import { flashcardHref, getFlashcardCatalog, type FlashcardCatalogItem, type FlashcardFilters, type SelectionIssue } from "@/lib/flashcard-catalog";
import type { UiLocale } from "@/lib/locale";
const exams = listExams();
const defaultFlashcardCatalog = getFlashcardCatalog();
const defaultFlashcards = defaultFlashcardCatalog.status === "ready" ? defaultFlashcardCatalog.items : [];
const quizQuestions = listQuizQuestions();

export type DemoExamQuestion = { canonical: Question; answerFixture: typeof quizQuestions[number] };
export type DemoExamQuestionSet = { status: "ready"; questions: DemoExamQuestion[] } | { status: "unavailable"; reason: string };

export function resolveDemoExamQuestions(canonicalQuestions: readonly Question[]): DemoExamQuestionSet {
  if (canonicalQuestions.length === 0) return { status: "unavailable", reason: "검증된 합성 데모 문항이 없습니다." };
  const canonicalIds = new Set(canonicalQuestions.map(({ id }) => id));
  if (canonicalIds.size !== canonicalQuestions.length) {
    return { status: "unavailable", reason: "문항 ID가 중복되어 모의고사를 시작할 수 없습니다." };
  }
  const fixtureIds = new Set(quizQuestions.map(({ id }) => id));
  if (fixtureIds.size !== quizQuestions.length) {
    return { status: "unavailable", reason: "합성 채점 문항 ID가 중복되어 모의고사를 시작할 수 없습니다." };
  }
  const fixturesByCanonicalId = new Map(quizQuestions.map((question) => [`question:demo.${question.id}`, question]));
  const resolved: DemoExamQuestion[] = [];
  for (const canonical of canonicalQuestions) {
    const answerFixture = fixturesByCanonicalId.get(canonical.id);
    const routeConceptIds = canonical.conceptIds.map(routeConceptId);
    const routeConcept = answerFixture ? getConcept(answerFixture.conceptId) : undefined;
    const expectedProgramme = routeConcept ? routeCredentialId(routeConcept.courseId) : undefined;
    const contentMatches = answerFixture !== undefined
      && canonical.learningContentId === `content:demo.question.${answerFixture.id}`
      && canonical.prompt === answerFixture.prompt
      && canonical.choices.length === answerFixture.options.length
      && canonical.choices.every((choice, index) => choice === answerFixture.options[index])
      && routeConceptIds.length === 1
      && routeConceptIds[0] === answerFixture.conceptId
      && canonical.programmeId === expectedProgramme?.canonicalId
      && canonical.dataLane === "SYNTHETIC"
      && canonical.demoLabel === true
      && canonical.publicationStatus === "HOLD"
      && canonical.rightsStatus === "UNKNOWN";
    if (!answerFixture || !contentMatches) {
      return { status: "unavailable", reason: "일치하는 합성 채점 데이터가 없는 문항이 있어 모의고사를 시작할 수 없습니다." };
    }
    resolved.push({ canonical, answerFixture });
  }
  return { status: "ready", questions: resolved };
}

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
      <Button type="button" variant="secondary" onClick={() => setFlipped((current) => !current)} aria-label={uiLocale === "en" ? "Toggle question and answer" : "카드 앞면·뒷면 전환"} aria-pressed={flipped}>{flipped ? copy.showFront : copy.showAnswer}</Button>
      {flipped && <><Button type="button" variant="danger" onClick={() => mark(false)}>{copy.reviewAgain}</Button><Button type="button" onClick={() => mark(true)}>{copy.knowIt}</Button></>}
    </div>
    <p className="muted small">{copy.scope}</p>
  </div>;
}

type QuizResponse = { choice: number; submitted: boolean };

export function QuizSession({ canonicalQuestions }: { canonicalQuestions: readonly Question[] }) {
  const [state, update] = useLearningState();
  const [index, setIndex] = useState(0);
  const [responses, setResponses] = useState<Record<string, QuizResponse>>({});
  const questionSet = resolveDemoExamQuestions(canonicalQuestions);
  if (questionSet.status !== "ready") return <p role="alert">쪽지시험을 시작할 수 없습니다. {questionSet.reason}</p>;
  const questions = questionSet.questions;
  const current = questions[index];
  if (!current) return <p role="alert">선택한 문항을 찾을 수 없습니다.</p>;
  const { canonical: canonicalQuestion, answerFixture: question } = current;
  const response = responses[canonicalQuestion.id];
  const choice = response?.choice ?? null;
  const submitted = response?.submitted ?? false;
  const renderedQuestion = { prompt: canonicalQuestion.prompt, options: canonicalQuestion.choices };
  function submit() {
    if (choice === null || submitted) return;
    setResponses((current) => ({ ...current, [canonicalQuestion.id]: { choice, submitted: true } }));
    const wrong = choice === question.answer
      ? state.wrong.filter((id) => id !== question.conceptId)
      : [...new Set([...state.wrong, question.conceptId])];
    update({ ...state, wrong, completed: [...new Set([...state.completed, question.id])] });
  }
  function moveTo(nextIndex: number) {
    if (nextIndex < 0 || nextIndex >= questions.length) return;
    setIndex(nextIndex);
  }
  return <div className="quiz-panel" data-canonical-question={canonicalQuestion.id}>
    <div className="session-meta"><span aria-current="step">문제 {index + 1} / {questions.length}</span><span className="demo-label">DEMO ONLY · 합성 문항</span></div>
    <h2 className="question-title" aria-live="polite" aria-atomic="true">{renderedQuestion.prompt}</h2>
    <fieldset className="options"><legend className="sr-only">답을 선택하세요</legend>{renderedQuestion.options.map((option, optionIndex) => <label key={option} className={`option ${choice === optionIndex ? "selected" : ""} ${submitted && optionIndex === question.answer ? "correct" : ""} ${submitted && choice === optionIndex && choice !== question.answer ? "incorrect" : ""}`}><input type="radio" name={canonicalQuestion.id} value={optionIndex} checked={choice === optionIndex} onChange={() => !submitted && setResponses((current) => ({ ...current, [canonicalQuestion.id]: { choice: optionIndex, submitted: false } }))} disabled={submitted} /><span className="option-index">{String.fromCharCode(65 + optionIndex)}</span><span>{option}</span></label>)}</fieldset>
    {submitted && <div className={`feedback ${choice === question.answer ? "feedback-correct" : "feedback-wrong"}`} role="status"><strong>{choice === question.answer ? "정답이에요" : "다시 살펴볼까요?"}</strong><p>{question.explanation}</p></div>}
    <nav className="quiz-question-nav" aria-label="문제 이동">
      <div className="quiz-question-list" role="group" aria-label="문제별 상태">
        {questions.map(({ canonical }, itemIndex) => {
          const itemSubmitted = responses[canonical.id]?.submitted === true;
          return <button type="button" key={canonical.id} className={`quiz-question-number ${itemIndex === index ? "current" : ""} ${itemSubmitted ? "completed" : "incomplete"}`} onClick={() => moveTo(itemIndex)} aria-label={`${itemIndex + 1}번 문제, 이번 세션 ${itemSubmitted ? "제출 완료" : "미제출"}`} aria-current={itemIndex === index ? "step" : undefined}>{itemIndex + 1}</button>;
        })}
      </div>
      <div className="quiz-step-controls">
        <Button type="button" variant="secondary" onClick={() => moveTo(index - 1)} disabled={index === 0}>이전 문제</Button>
        {!submitted && <Button type="button" onClick={submit} disabled={choice === null}>답안 제출</Button>}
        <Button type="button" variant="secondary" onClick={() => moveTo(index + 1)} disabled={index === questions.length - 1}>다음 문제</Button>
      </div>
    </nav>
    <p className="quiz-session-scope muted small">현재 답변과 제출 상태는 이 세션에서만 유지됩니다. 제출된 합성 문항 ID는 누적 학습 완료 이력에 저장되며, 새로고침하면 현재 세션 응답은 초기화됩니다.</p>
    <div className="row-actions"><Link className="text-link" href={`/concepts/${question.conceptId}`}>관련 개념 보기</Link></div>
  </div>;
}

export function ExamSession({ canonicalQuestions }: { canonicalQuestions: readonly Question[] }) {
  const [selectedExamId, setSelectedExamId] = useState("");
  const [started, setStarted] = useState(false);
  const [finished, setFinished] = useState(false);
  const [index, setIndex] = useState(0);
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [seconds, setSeconds] = useState(600);
  const questionSet = resolveDemoExamQuestions(canonicalQuestions);
  const availableQuestions = questionSet.status === "ready" ? questionSet.questions : [];
  const availableExams = exams.map((exam) => ({
    ...exam,
    title: exam.id === "demo-foundations" ? "종합 데모 모의고사" : `${availableQuestions.length}문항 반복 연습`,
    questions: availableQuestions.length,
  }));
  const selectedExam = availableExams.find((exam) => exam.id === selectedExamId);
  useEffect(() => { if (!started || finished) return; const timer = window.setInterval(() => setSeconds((s) => { if (s <= 1) { setFinished(true); return 0; } return s - 1; }), 1000); return () => window.clearInterval(timer); }, [started, finished]);
  if (questionSet.status !== "ready") return <div className="exam-empty" role="alert"><span className="exam-icon icon-[lucide--clipboard-x]" aria-hidden="true"/><h2>모의고사를 시작할 수 없습니다</h2><p>{questionSet.reason}</p><p className="muted small">문항 수가 부족하거나 채점용 합성 데이터가 일치하지 않습니다. 문항을 추가하거나 복제하지 않았습니다.</p></div>;
  if (!selectedExamId) return <div className="exam-picker"><p className="eyebrow">CHOOSE A DEMO</p><h2>연습 유형을 선택하세요</h2><div className="exam-choice-list">{availableExams.map((exam) => <button type="button" key={exam.id} className="exam-choice" onClick={() => setSelectedExamId(exam.id)}><span className="exam-choice-icon icon-[lucide--clipboard-list]" aria-hidden="true"/><span><strong>{exam.title}</strong><small>검증된 합성 문항 {exam.questions}개 · {exam.duration}분 · DEMO ONLY</small></span><span className="icon-[lucide--chevron-right]" aria-hidden="true"/></button>)}</div><p className="muted small">두 선택지는 동일한 검증된 합성 문항 {availableQuestions.length}개를 사용합니다. 제한 시간만 다르며, 부족한 문항을 복제하지 않습니다.</p></div>;
  if (!started) return <div className="exam-start"><span className="exam-icon icon-[lucide--clipboard-check]" aria-hidden="true" /><h2>{selectedExam?.title}</h2><p>채점은 자체 제작한 합성 답안 fixture를 사용합니다. 공식 출제 기준, 시험 점수 또는 합격 가능성을 나타내지 않습니다.</p><div className="exam-facts"><span>제공 문항 <strong>{availableQuestions.length}개</strong></span><span>시간 <strong>{selectedExam?.duration}분</strong></span><span>학습 기록 <strong>자동 저장 안 함</strong></span></div><div className="row-actions exam-start-actions"><Button type="button" variant="secondary" onClick={() => setSelectedExamId("")}>다른 유형 선택</Button><Button type="button" onClick={() => { setSeconds((selectedExam?.duration ?? 10) * 60); setAnswers({}); setIndex(0); setStarted(true); }}>데모 모의고사 시작</Button></div></div>;
  if (finished) {
    const answeredCount = Object.keys(answers).length;
    const correctCount = availableQuestions.filter(({ canonical, answerFixture }) => answers[canonical.id] === answerFixture.answer).length;
    return <div className="result-panel"><span className="result-check icon-[lucide--circle-check]" aria-hidden="true" /><span className="eyebrow">DEMO RESULT · SYNTHETIC ANSWER KEY</span><h2>데모 모의고사를 마쳤어요</h2><p>응답 {answeredCount} / {availableQuestions.length}개 · 정답 {correctCount}개</p><p className="muted small">응답한 서로 다른 문항 ID별로 합성 답안과 비교했습니다. 공식 시험 점수나 합격 예측이 아니며 학습 기록에 저장되지 않았습니다.</p><Button type="button" onClick={() => { setStarted(false); setFinished(false); setSelectedExamId(""); setIndex(0); setAnswers({}); setSeconds(600); }}>데모 모의고사 다시 선택</Button></div>;
  }
  const currentQuestion = availableQuestions[index];
  if (!currentQuestion) return <p role="alert">선택한 합성 문항을 찾을 수 없습니다.</p>;
  const { canonical: canonicalQuestion } = currentQuestion;
  const questionCount = availableQuestions.length;
  const questionIds = new Set(availableQuestions.map(({ canonical }) => canonical.id));
  const answeredIds = new Set(Object.keys(answers).filter((id) => questionIds.has(id)));
  return <div className="quiz-panel" data-canonical-question={canonicalQuestion.id}>
    <div className="exam-toolbar"><span aria-current="step">문제 {index + 1} / {questionCount}</span><span className="timer" role="timer" aria-label={`${Math.floor(seconds / 60)}분 ${seconds % 60}초 남음`}><span className="icon-[lucide--timer]" aria-hidden="true" /> 남은 시간 {Math.floor(seconds / 60)}:{String(seconds % 60).padStart(2, "0")}</span><Button type="button" variant="secondary" onClick={() => setFinished(true)}>데모 모의고사 제출</Button></div>
    <h2 className="question-title" id="exam-question-prompt" aria-live="polite" aria-atomic="true">{canonicalQuestion.prompt}</h2>
    <fieldset className="options" aria-labelledby="exam-question-prompt"><legend className="sr-only">답을 선택하세요</legend>{canonicalQuestion.choices.map((option, optionIndex) => <label key={option} className={`option ${answers[canonicalQuestion.id] === optionIndex ? "selected" : ""}`}><input type="radio" name={`exam-${canonicalQuestion.id}`} checked={answers[canonicalQuestion.id] === optionIndex} onChange={() => setAnswers((current) => ({ ...current, [canonicalQuestion.id]: optionIndex }))} /><span className="option-index">{String.fromCharCode(65 + optionIndex)}</span><span>{option}</span></label>)}</fieldset>
    <div className="exam-bottom"><nav className="question-jump" aria-label="모의고사 문제 이동">{availableQuestions.map(({ canonical }, questionIndex) => { const answered = answeredIds.has(canonical.id); return <button type="button" key={canonical.id} className={`${index === questionIndex ? "current" : ""} ${answered ? "answered" : "unanswered"}`} onClick={() => setIndex(questionIndex)} aria-label={`${questionIndex + 1}번 문제, ${answered ? "답변 완료" : "미응답"}`} aria-current={index === questionIndex ? "step" : undefined}>{questionIndex + 1}</button>; })}</nav><div className="row-actions"><Button type="button" variant="secondary" onClick={() => setIndex(Math.max(0, index - 1))} disabled={index === 0}>이전 문제</Button><Button type="button" onClick={() => index === questionCount - 1 ? setFinished(true) : setIndex(index + 1)}>{index === questionCount - 1 ? "결과 보기" : "다음 문제"}</Button></div></div>
  </div>;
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
