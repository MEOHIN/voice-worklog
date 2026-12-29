import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "음성 업무일지",
  description: "말로 기록하면 업무일지 칸에 채워 주는 도구",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="ko" className="h-full antialiased">
      <body className="flex min-h-full flex-col">
        <nav className="border-b border-gray-200 bg-white">
          <div className="mx-auto flex max-w-6xl items-center gap-6 px-6 py-3">
            <Link href="/today" className="font-bold text-gray-900">
              음성 업무일지
            </Link>
            <Link href="/today" className="text-sm text-gray-600 hover:text-gray-900">
              오늘
            </Link>
            <Link href="/journals" className="text-sm text-gray-600 hover:text-gray-900">
              지난 일지
            </Link>
          </div>
        </nav>
        {children}
      </body>
    </html>
  );
}
