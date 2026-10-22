"use client";

import { useEffect, useId, useRef } from "react";
import Link from "next/link";
import { withSearchReturn } from "@/lib/search-navigation";
import { Button } from "@/components/ui/button";

export function DemoCapacityNotice({ onResume, historyHref = "/exams#demo-history-title", showSavedLink = true, searchHref }: {
  onResume?: () => void; historyHref?: "#demo-history-title" | "/exams#demo-history-title"; showSavedLink?: boolean; searchHref?: string;
}) {
  const title = useId();
  const notice = useRef<HTMLElement | null>(null);
  useEffect(() => { notice.current?.focus(); }, []);
  return <section className="demo-recovery-notice" ref={notice} tabIndex={-1} aria-labelledby={title}>
    <h2 id={title}>새 데모를 잠시 시작할 수 없습니다</h2>
    <p role="alert">새 데모를 만들 수 있는 한도에 도달했습니다. 기존 시도나 최근 제출 기록을 확인해 주세요.</p>
    <p>시도는 생성 후 30분에 만료됩니다. 제출하거나 화면을 나가도 한도가 바로 비워지지는 않습니다.</p>
    <div className="row-actions">
      {onResume ? <Button variant="secondary" onClick={onResume}>저장된 시도 다시 확인</Button>
        : showSavedLink ? <Link className="text-link" href={withSearchReturn("/exams", searchHref)} prefetch={false}>저장된 시도 확인</Link> : null}
      {historyHref === "#demo-history-title" ? <a className="text-link" href={historyHref}>최근 제출 기록 보기</a>
        : <Link className="text-link" href={`${withSearchReturn("/exams", searchHref)}#demo-history-title`} prefetch={false}>최근 제출 기록 보기</Link>}
    </div>
    <p className="muted small">조회할 때 접근 가능 여부를 서버에서 다시 확인합니다. 새 데모는 원할 때 다시 시도할 수 있습니다.</p>
  </section>;
}
