"use client";

import { useState } from "react";
import { api } from "@/lib/api-client";

export function PdfButton({ date, onError }: { date: string; onError: (e: unknown) => void }) {
  const [busy, setBusy] = useState(false);

  const download = async () => {
    setBusy(true);
    try {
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
      className="rounded-lg border border-gray-300 bg-white px-4 py-2 font-semibold text-gray-800 hover:bg-gray-50 disabled:opacity-50"
      disabled={busy}
      onClick={download}
    >
      {busy ? "PDF 만드는 중…" : "PDF 받기"}
    </button>
  );
}
