import Link from "next/link";
export default function NotFound() { return <main className="error-state"><span className="icon-[lucide--map-pin-off]" aria-hidden="true"/><p className="eyebrow">NOT FOUND</p><h1>학습 자료를 찾을 수 없어요</h1><p>주소를 확인하거나 대시보드에서 이용 가능한 과정을 선택해 주세요.</p><Link className="button" href="/">대시보드로 돌아가기</Link></main>; }
