import { Suspense } from "react";
import { JournalList } from "@/features/journal-list/JournalList";

type Props = PageProps<"/journals">;

async function Content({ searchParams }: Props) {
  const page = Math.max(1, Math.floor(Number((await searchParams).page)) || 1);
  return <JournalList key={page} page={page} />;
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
