import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { NavLinks, Tabs } from "./NavLinks";
import { TopBarScroll } from "./TopBarScroll";
import "./globals.css";

export const metadata: Metadata = {
  title: "음성 업무일지",
  description: "말로 기록하면 업무일지 칸에 채워 주는 도구",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="ko" className="h-full antialiased">
      <body className="flex min-h-full flex-col">
        <TopBarScroll />
        <nav className="topbar sticky top-0 z-20 border-b border-line bg-surface">
          <div className="mx-auto flex max-w-6xl items-center gap-6 px-4 sm:px-6">
            <Link href="/today" className="flex h-14 items-center text-title font-bold">
              음성 업무일지
            </Link>
            <Suspense fallback={<Tabs />}>
              <NavLinks />
            </Suspense>
          </div>
        </nav>
        {children}
      </body>
    </html>
  );
}
