import "server-only";
import { loadCanonicalUiData } from "@/lib/canonical/adapter";
import { exams, quizQuestions } from "@/lib/data";
import type { DemoItem } from "@/lib/demo-assessment";

// Existing synthetic demo keys; rights and provenance remain unverified. Never import this module from a client boundary.
const keys: Record<string, { correctChoice: number; explanation: string }> = {
  "q-1": { correctChoice: 1, explanation: "최소 권한 원칙은 업무에 필요한 범위만 권한을 부여하고 불필요한 권한을 제한합니다." },
  "q-2": { correctChoice: 1, explanation: "식별은 주체의 식별자를 제시하는 단계입니다. 인증은 그 신원을 확인합니다." },
  "q-3": { correctChoice: 0, explanation: "입력값은 형식과 범위를 확인하고 안전한 질의 작성 방식 등 문맥에 맞는 통제를 함께 적용합니다." },
  "q-4": { correctChoice: 0, explanation: "이 합성 예시에서는 통제 목적과 함께 책임, 범위, 확인 방법을 정리합니다." },
  "q-5": { correctChoice: 0, explanation: "기본 키는 테이블의 각 행을 식별하는 데 사용합니다." },
};

export type DemoDefinition = {
  assessmentId: string; title: string; durationSeconds: number;
  items: (DemoItem & { correctChoice: number; explanation: string })[];
};

export function getDemoDefinition(assessmentId: string): DemoDefinition | undefined {
  const exam = exams.find(item => item.id === assessmentId);
  const single = quizQuestions.find(item => `quiz-${item.id}` === assessmentId);
  if (!exam && !single) return undefined;
  // Reuse the existing DTO/rights checks. There is no operational fallback.
  const data = loadCanonicalUiData("DEMO_SYNTHETIC");
  if (data.status !== "ready") throw new Error("Synthetic canonical data unavailable");
  const selected = single ? [single] : Array.from({ length: exam!.questions }, (_, i) => quizQuestions[i % quizQuestions.length]);
  const items = selected.map((question, index) => {
    const canonical = data.questions.find(item => item.id === `question:demo.${question.id}`);
    const key = keys[question.id];
    if (!canonical || canonical.dataLane !== "SYNTHETIC" || canonical.publicationStatus !== "HOLD"
      || canonical.rightsStatus !== "UNKNOWN" || canonical.reviewState !== "PROPOSED" || !canonical.demoLabel
      || !key || !Number.isInteger(key.correctChoice) || key.correctChoice < 0 || key.correctChoice >= canonical.choices.length) {
      throw new Error("Synthetic assessment registry mismatch");
    }
    return {
      itemId: `item-${index + 1}`, questionId: question.id, canonicalQuestionId: canonical.id,
      conceptId: question.conceptId, prompt: canonical.prompt, options: [...canonical.choices], ...key,
    };
  });
  return { assessmentId, title: exam?.title ?? "쪽지시험", durationSeconds: (exam?.duration ?? 10) * 60, items };
}
