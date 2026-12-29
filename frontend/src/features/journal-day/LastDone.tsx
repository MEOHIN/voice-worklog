// 지난 일지 요약: 평소에는 한 줄이고, 누르면 그날 한 일이 펼쳐진다.
import Link from "next/link";
import { Icon, link } from "@/components/ui";
import type { Journal } from "@/lib/api-client";
import { formatKoreanDate } from "@/lib/date";

export function LastDone({ journal }: { journal: Journal }) {
  const last = journal.last_done;
  if (!last) return null;
  const carried = journal.items.filter((i) => i.source === "CARRIED_OVER").length;
  return (
    <details className="group rounded-2xl bg-surface">
      <summary className="flex min-h-12 cursor-pointer list-none items-center gap-3 rounded-2xl px-5 py-3 [&::-webkit-details-marker]:hidden">
        <span className="flex flex-1 flex-wrap gap-x-3">
          <span className="font-semibold">
            {formatKoreanDate(last.date)}에 한 일 {last.contents.length}개
          </span>
          <span className="text-ink-sub">이어 온 일 {carried}개</span>
        </span>
        <span className="text-ink-muted transition-transform group-open:rotate-180">
          <Icon name="down" size={20} />
        </span>
      </summary>
      <div className="max-h-[40vh] overflow-y-auto px-5 pb-4">
        <ul className="mb-3 list-disc space-y-1 pl-5 text-ink-sub">
          {last.contents.map((content, i) => (
            <li key={i}>{content}</li>
          ))}
        </ul>
        <Link href={`/journals/${last.date}`} className={link}>
          지난 일지 보기
          <Icon name="right" />
        </Link>
      </div>
    </details>
  );
}
