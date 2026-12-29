import Form from "next/form";
import { Suspense } from "react";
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
          className="min-w-0 flex-1 rounded-lg border border-gray-300 bg-white px-3 py-2 outline-none focus:border-blue-400"
        />
        <button
          type="submit"
          className="shrink-0 rounded-lg bg-gray-900 px-4 py-2 font-semibold text-white hover:bg-gray-700"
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
    <main className="mx-auto w-full max-w-6xl space-y-6 p-6">
      <h1 className="text-2xl font-bold text-gray-900">지난 일지</h1>
      <Suspense fallback={<p className="text-gray-500">목록을 불러오고 있어요…</p>}>
        <Content {...props} />
      </Suspense>
    </main>
  );
}
