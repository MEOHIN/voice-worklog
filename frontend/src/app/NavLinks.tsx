"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const LINKS = [
  { href: "/today", label: "오늘" },
  { href: "/journals", label: "지난 일지" },
];

export function Tabs({ path }: { path?: string }) {
  return LINKS.map(({ href, label }) => {
    const active = path?.startsWith(href);
    return (
      <Link
        key={href}
        href={href}
        aria-current={active ? "page" : undefined}
        className={`flex h-14 items-center border-b-[2.5px] pt-[2.5px] text-body font-semibold transition-colors ${
          active ? "border-brand text-ink" : "border-transparent text-ink-muted hover:text-ink"
        }`}
      >
        {label}
      </Link>
    );
  });
}

export function NavLinks() {
  return <Tabs path={usePathname()} />;
}
