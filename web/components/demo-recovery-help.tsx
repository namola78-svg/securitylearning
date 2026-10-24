import Link from "next/link";
import { withSearchReturn } from "@/lib/search-navigation";

// Context comes from the server-validated search return; links stay on fixed routes.
export function DemoRecoveryHelp({ searchHref, historyOnPage = false }: { searchHref?: string; historyOnPage?: boolean }) {
  const examsHref = withSearchReturn("/exams", searchHref);
  return <div>
    <p>시도와 결과는 생성 후 30분이 지나면 만료되며, 조회해도 유효시간은 늘어나지 않습니다.</p>
    <p>서버에서 사라진 답안과 결과는 이 화면에서 복원할 수 없습니다. 새 데모는 빈 답안으로 시작하며 이전 제출 결과를 바꾸지 않습니다.</p>
    <div className="row-actions">
      {!historyOnPage && <Link className="text-link" href={examsHref} prefetch={false}>새 데모 선택</Link>}
      {historyOnPage ? <a className="text-link" href="#demo-history-title">최근 제출 기록 보기</a>
        : <Link className="text-link" href={`${examsHref}#demo-history-title`} prefetch={false}>최근 제출 기록 보기</Link>}
    </div>
    <p className="muted small">다시 확인해도 새 데모를 만들지는 않습니다. 최근 기록에 남아 있어도 서버 결과가 만료됐다면 열 수 없습니다.</p>
  </div>;
}
