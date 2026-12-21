"""녹음과 받아 적은 글. 처리 상태는 녹음마다 따로 가진다 (ADR-011)."""

from dataclasses import dataclass
from enum import StrEnum


class RecordingStatus(StrEnum):
    UPLOADED = "UPLOADED"
    TRANSCRIBING = "TRANSCRIBING"  # 화면 문구: 듣고 있어요…
    CLASSIFYING = "CLASSIFYING"  # 화면 문구: 정리하고 있어요…
    DONE = "DONE"
    FAILED = "FAILED"

    @property
    def in_progress(self) -> bool:
        return self in (self.UPLOADED, self.TRANSCRIBING, self.CLASSIFYING)


@dataclass(frozen=True)
class Transcript:
    text: str
    model: str
    language: str = "ko"
