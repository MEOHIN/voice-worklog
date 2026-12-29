// fetch 래퍼: 백엔드 주소 붙이기, JSON 변환, 오류 응답을 ApiError로 통일한다.
// 응답 타입은 백엔드 OpenAPI에서 자동 생성한 api-types.ts를 쓴다(npm run gen:api).
import type { components } from "./api-types";

export type Journal = components["schemas"]["JournalOut"];
export type JournalList = components["schemas"]["JournalListOut"];
export type Item = components["schemas"]["ItemOut"];
export type Section = components["schemas"]["SectionOut"];
export type Recording = components["schemas"]["RecordingOut"];
export type JournalStatus = components["schemas"]["StatusOut"];
export type ItemOp = components["schemas"]["ItemOpIn"];
export type Transcript = components["schemas"]["TranscriptOut"];
export type UploadResult = components["schemas"]["UploadOut"];

const BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public details?: { items: { id: number; content: string }[] },
  ) {
    super(message);
  }
}

async function send(path: string, init?: RequestInit): Promise<Response> {
  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, init);
  } catch {
    throw new ApiError(0, "NETWORK", "서버에 연결할 수 없어요. 백엔드가 켜져 있는지 확인해 주세요.");
  }
  if (!res.ok) {
    const err = (await res.json().catch(() => null))?.error;
    throw new ApiError(res.status, err?.code ?? "UNKNOWN", err?.message ?? "요청에 실패했어요.", err?.details);
  }
  return res;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  return (await send(path, init)).json();
}

const json = (method: string, data: unknown): RequestInit => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(data),
});

export const api = {
  getJournal: (date: string) => request<Journal>(`/api/journals/${date}`),
  listJournals: (page: number, size: number, q: string) =>
    request<JournalList>(`/api/journals?page=${page}&size=${size}&q=${encodeURIComponent(q)}`),
  getPdf: async (date: string) => (await send(`/api/journals/${date}/pdf`)).blob(),
  getStatus: (date: string) => request<JournalStatus>(`/api/journals/${date}/status`),
  patchItems: (date: string, ops: ItemOp[]) =>
    request<Journal>(`/api/journals/${date}/items`, json("PATCH", { ops })),
  closeJournal: (date: string, confirm_unverified: boolean) =>
    request<Journal>(`/api/journals/${date}/close`, json("POST", { confirm_unverified })),
  uploadRecording: (date: string, audio: Blob, section: string | null) => {
    const form = new FormData();
    const ext = audio.type.includes("mp4") ? "m4a" : "webm";
    form.append("file", audio, `recording.${ext}`);
    if (section) form.append("section", section);
    return request<UploadResult>(`/api/journals/${date}/recordings`, { method: "POST", body: form });
  },
  getTranscript: (id: number) => request<Transcript>(`/api/recordings/${id}/transcript`),
  putTranscript: (id: number, text: string) =>
    request<Transcript>(`/api/recordings/${id}/transcript`, json("PUT", { text })),
  reclassify: (id: number) =>
    request<UploadResult>(`/api/recordings/${id}/reclassify`, { method: "POST" }),
  retryRecording: (id: number) =>
    request<UploadResult>(`/api/recordings/${id}/retry`, { method: "POST" }),
};
