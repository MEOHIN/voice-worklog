"use client";

import { useState } from "react";
import { button, Dots } from "@/components/ui";
import { api } from "@/lib/api-client";

type Props = {
  date: string;
  beforeDownload: () => Promise<void>; // 고치던 내용을 먼저 저장한다
  onError: (e: unknown) => void;
};

export function PdfButton({ date, beforeDownload, onError }: Props) {
  const [busy, setBusy] = useState(false);

  const download = async () => {
    setBusy(true);
    try {
      await beforeDownload();
      const url = URL.createObjectURL(await api.getPdf(date));
      const a = document.createElement("a");
      a.href = url;
      a.download = `업무일지_${date}.pdf`;
      a.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 60_000); // 폰은 저장을 늦게 시작하기도 한다
    } catch (e) {
      onError(e);
    } finally {
      setBusy(false);
    }
  };

  return (
    <button
      type="button"
      className={`${button("weak", "l")} max-sm:flex-1`}
      disabled={busy}
      // 누르는 순간 편집 칸이 닫히면 버튼이 밀려 클릭이 빗나간다
      onMouseDown={(e) => e.preventDefault()}
      onClick={download}
    >
      {busy ? "PDF 만드는 중…" : "PDF 받기"}
      {busy && <Dots />}
    </button>
  );
}
