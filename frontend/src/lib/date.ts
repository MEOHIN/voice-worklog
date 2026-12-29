// 사용자의 현지 날짜를 YYYY-MM-DD로 (toISOString은 UTC라 한국 시간 오전에 하루 밀린다)
export function todayLocal(now = new Date()): string {
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

// 서버의 현지 시각(시간대 표시 없음) → 12월 22일 (화) 18:34
export function formatKoreanDateTime(iso: string): string {
  const [date, time] = iso.split("T");
  return `${formatKoreanDate(date)} ${time.slice(0, 5)}`;
}

export function formatKoreanDate(iso: string): string {
  const [y, m, d] = iso.split("-").map(Number);
  const day = "일월화수목금토"[new Date(y, m - 1, d).getDay()];
  return `${m}월 ${d}일 (${day})`;
}
