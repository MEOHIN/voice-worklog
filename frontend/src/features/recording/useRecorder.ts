"use client";

// 브라우저 녹음 훅 (MediaRecorder). 정지하면 녹음 파일(Blob)을 onStop으로 넘긴다. 너무 짧으면 null.
import { useCallback, useEffect, useRef, useState } from "react";

const MIN_MS = 1000; // 이보다 짧으면 말이 담기지 않아 보내지 않는다
const MAX_SECONDS = 15 * 60; // 최대 15분 자동 정지

function pickMimeType(): string {
  const candidates = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4"];
  return candidates.find((t) => MediaRecorder.isTypeSupported(t)) ?? "";
}

export function useRecorder(onStop: (audio: Blob | null) => void) {
  const [recording, setRecording] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const timerRef = useRef<number | null>(null);
  const onStopRef = useRef(onStop);

  useEffect(() => {
    onStopRef.current = onStop;
  }, [onStop]);

  const stop = useCallback(() => {
    recorderRef.current?.stop();
  }, []);

  const start = useCallback(async () => {
    setError(null);
    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      setError("마이크를 사용할 수 없어요. 브라우저의 마이크 권한을 확인해 주세요.");
      return;
    }
    // 녹음 중 폰 화면이 꺼지지 않게 한다. 안 되는 브라우저에서는 그냥 녹음한다
    const wakeLock = navigator.wakeLock?.request("screen").catch(() => null);
    const mimeType = pickMimeType();
    const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined);
    chunksRef.current = [];
    recorder.ondataavailable = (e) => {
      if (e.data.size > 0) chunksRef.current.push(e.data);
    };
    recorder.onstop = () => {
      stream.getTracks().forEach((t) => t.stop());
      void wakeLock?.then((lock) => lock?.release());
      if (timerRef.current) window.clearInterval(timerRef.current);
      setRecording(false);
      const blob = new Blob(chunksRef.current, { type: recorder.mimeType || "audio/webm" });
      onStopRef.current(performance.now() - startedAt < MIN_MS || blob.size === 0 ? null : blob);
    };
    recorderRef.current = recorder;
    recorder.start();
    const startedAt = performance.now();
    setSeconds(0);
    setRecording(true);
    timerRef.current = window.setInterval(() => {
      setSeconds((s) => {
        if (s + 1 >= MAX_SECONDS) recorder.stop();
        return s + 1;
      });
    }, 1000);
  }, []);

  useEffect(
    () => () => {
      if (timerRef.current) window.clearInterval(timerRef.current);
      if (recorderRef.current?.state === "recording") recorderRef.current.stop();
    },
    [],
  );

  return { recording, seconds, error, start, stop };
}
