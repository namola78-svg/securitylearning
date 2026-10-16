import type { Metadata } from "next";
import "./globals.css";
import { SiteShell } from "@/components/site-shell";

export const metadata: Metadata = { title: "Security Learning — 보안·IT 학습 대시보드", description: "7개 보안·IT 학습 과정을 위한 합성 데이터 기반 로컬 MVP" };

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="ko"><body><SiteShell>{children}</SiteShell></body></html>;
}
