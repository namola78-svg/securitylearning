import Link from "next/link";
import type { ReactNode } from "react";
import { ActiveNavLink } from "@/components/active-nav-link";
import { LearningStorageIndicator } from "@/components/learning-storage-indicator";
import { LocalePreferenceForm } from "@/components/locale-preference-form";
import type { UiLocale } from "@/lib/locale";

const nav = [
  ["/", "홈", "icon-[lucide--layout-dashboard]"],
  ["/review", "스마트 복습", "icon-[lucide--rotate-ccw]"],
  ["/flashcards", "플래시카드", "icon-[lucide--layers-2]"],
  ["/quiz", "쪽지시험", "icon-[lucide--list-checks]"],
  ["/exams", "모의고사", "icon-[lucide--clipboard-check]"],
  ["/wrong-answers", "오답노트", "icon-[lucide--notebook-pen]"],
  ["/ontology", "지식지도", "icon-[lucide--network]"],
];

export function SiteShell({ children, canonicalConceptIdsByRoute, uiLocale }: { children: ReactNode; canonicalConceptIdsByRoute: Record<string, string> | null; uiLocale: UiLocale }) {
  return <div className="app-shell">
    <a className="skip-link" href="#main-content">본문으로 건너뛰기</a>
    <aside className="sidebar" aria-label="주요 메뉴">
      <Link href="/" className="brand"><span className="brand-mark icon-[lucide--shield-check]" aria-hidden="true" /><span>SECURITY<span className="brand-light">LEARNING</span></span></Link>
      <div className="sidebar-label">LEARNING SPACE</div>
      <nav className="side-nav" aria-label="학습 메뉴">{nav.map(([href, label, icon]) => <ActiveNavLink key={href} href={href} label={label} icon={icon} canonicalConceptIdsByRoute={href === "/review" ? canonicalConceptIdsByRoute : undefined} />)}</nav>
      <div className="sidebar-bottom"><div className="avatar">학</div><div><strong>학습자</strong><span>로컬 데모 계정</span></div><span className="icon-[lucide--more-horizontal] sidebar-more" aria-hidden="true" /></div>
    </aside>
    <div className="main-column">
      <header className="topbar"><div className="mobile-brand"><span className="brand-mark icon-[lucide--shield-check]" aria-hidden="true" /> SECURITY LEARNING</div><LearningStorageIndicator /><LocalePreferenceForm locale={uiLocale}/><button className="profile-button" aria-label="프로필 메뉴"><span className="avatar avatar-small">학</span><span>내 학습</span><span className="icon-[lucide--chevron-down]" aria-hidden="true" /></button></header>
      <main id="main-content" tabIndex={-1} className="main-content">{children}</main>
      <nav className="mobile-nav" aria-label="모바일 주요 메뉴">{nav.map(([href, label, icon]) => <ActiveNavLink key={href} href={href} label={label} icon={icon} className="mobile-nav-link" />)}</nav>
    </div>
  </div>;
}
