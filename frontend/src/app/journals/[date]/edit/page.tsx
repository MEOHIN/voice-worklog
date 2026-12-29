import { Suspense } from "react";
import { JournalDay } from "@/features/journal-day/JournalDay";

type Props = PageProps<"/journals/[date]/edit">;

async function Content({ params }: Props) {
  const { date } = await params;
  return <JournalDay key={date} pastDate={date} />;
}

export default function JournalEditPage(props: Props) {
  return (
    <Suspense>
      <Content {...props} />
    </Suspense>
  );
}
