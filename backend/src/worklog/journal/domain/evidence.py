"""근거: AI 항목을 뒷받침하는, 받아 적은 글 속 원문 인용과 그 검증 결과."""

from dataclasses import dataclass
from enum import StrEnum


class EvidenceStatus(StrEnum):
    VERIFIED = "VERIFIED"  # 원문에 그대로 있음
    FUZZY = "FUZZY"  # 비슷한 문장이 있음
    NOT_FOUND = "NOT_FOUND"  # 원문에서 찾지 못함


@dataclass(frozen=True)
class Evidence:
    quote: str
    status: EvidenceStatus
    score: float  # 유사도 0~100. NOT_FOUND도 남겨 기준값 조정에 쓴다
    start: int | None = None  # 받아 적은 글(NFC)에서의 위치. NOT_FOUND면 없음
    end: int | None = None
