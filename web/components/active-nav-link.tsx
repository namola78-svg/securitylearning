"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

export function ActiveNavLink({ href, label, icon, count, className }: {
  href: string;
  label: string;
  icon: string;
  count?: string;
  className?: string;
}) {
  const pathname = usePathname();
  const active = href === "/" ? pathname === href : pathname === href || pathname.startsWith(`${href}/`);

  return <Link href={href} className={className ?? "nav-link"} aria-current={active ? "page" : undefined}>
    <span className={icon} aria-hidden="true" />
    <span>{label}</span>
    {count && <span className="nav-count">{count}</span>}
  </Link>;
}
