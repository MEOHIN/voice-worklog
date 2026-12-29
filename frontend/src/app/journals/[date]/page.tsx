import { Suspense } from "react";
import { JournalDay } from "@/features/journal-day/JournalDay";

type Props = PageProps<"/journals/[date]">;

async function Content({ params }: Props) {
  const { date } = await params;
  return <JournalDay key={date} pastDate={date} readOnly />;
}

export default function JournalPage(props: Props) {
  return (
    <Suspense>
      <Content {...props} />
    </Suspense>
  );
}
