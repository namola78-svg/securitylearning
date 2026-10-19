"use client";

import { useLearningStorageMode } from "@/lib/learning-state";

export function LearningStorageIndicator() {
  const mode = useLearningStorageMode();
  const message = mode === "loading"
    ? "학습 기록 저장 상태 확인 중"
    : mode === "memory"
      ? "브라우저 저장소를 사용할 수 없어 현재 탭 메모리에만 보관됩니다. 탭을 닫으면 사라질 수 있습니다."
      : "학습 기록은 이 기기에 저장됩니다";

  return <div className="topbar-note" aria-live="polite" data-storage-mode={mode}>
    <span className={`status-dot${mode === "memory" ? " status-dot-memory" : ""}`} aria-hidden="true" />
    {message}
  </div>;
}
