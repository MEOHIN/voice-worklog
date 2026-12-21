"""STT 포트: 녹음 파일 → 받아 적은 글. 어느 업체를 쓰는지는 모른다."""

from typing import Protocol

from worklog.transcription.domain.recording import Transcript


class SpeechToText(Protocol):
    def transcribe(self, audio: bytes, mime_type: str, terms: list[str]) -> Transcript: ...


class AudioStorage(Protocol):
    def save(self, data: bytes, suffix: str) -> str: ...

    def load(self, path: str) -> bytes: ...
