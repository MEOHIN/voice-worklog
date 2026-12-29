import Form from "next/form";
import { Suspense } from "react";
import { button, field } from "@/components/ui";
import { JournalList } from "@/features/journal-list/JournalList";

type Props = PageProps<"/journals">;

async function Content({ searchParams }: Props) {
  const params = await searchParams;
  const page = Math.max(1, Math.floor(Number(params.page)) || 1);
  const q = typeof params.q === "string" ? params.q.trim() : "";
  return (
    <>
      <Form action="/journals" role="search" className="flex gap-2">
        <input
          key={q}
          type="search"
          name="q"
          defaultValue={q}
          maxLength={100}
          aria-label="지난 일지 검색"
          placeholder="찾을 단어"
          className={`h-12 min-w-0 flex-1 bg-surface px-4 ${field}`}
        />
        <button
          type="submit"
          className={button("dark", "l")}
        >
          찾기
        </button>
      </Form>
      <JournalList key={`${page} ${q}`} page={page} q={q} />
    </>
  );
}

export default function JournalsPage(props: Props) {
  return (
    <main className="mx-auto w-full max-w-6xl space-y-5 px-4 pt-7 pb-12 sm:px-6">
      <h1 className="text-heading-s sm:text-heading">지난 일지</h1>
      <Suspense fallback={<p className="text-ink-sub">목록을 불러오고 있어요…</p>}>
        <Content {...props} />
      </Suspense>
    </main>
  );
}
