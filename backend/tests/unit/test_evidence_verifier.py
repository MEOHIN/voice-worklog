import unicodedata

import pytest

from worklog.journal.domain.evidence import EvidenceStatus
from worklog.journal.domain.evidence_verifier import verify_evidence

TEXT = "네. 오늘은  로그인 API 버그를 고쳤어요! 내일은 테스트 코드를 쓸 거예요."


@pytest.mark.parametrize(
    "quote",
    [
        "오늘은 로그인 API 버그를 고쳤어요.",  # 공백·문장부호 차이
        unicodedata.normalize("NFD", "오늘은 로그인 API 버그를 고쳤어요"),  # 자모 분리형
    ],
)
def test_exact_quote_is_verified_with_original_position(quote: str) -> None:
    ev = verify_evidence(quote, TEXT)
    assert ev.status is EvidenceStatus.VERIFIED
    assert TEXT[ev.start : ev.end] == "오늘은  로그인 API 버그를 고쳤어요"


def test_similar_quote_is_fuzzy_with_position() -> None:
    ev = verify_evidence("오늘은 로그인 API 버그를 고쳤어여", TEXT)
    assert ev.status is EvidenceStatus.FUZZY
    assert 90 <= ev.score < 100
    assert "로그인 API 버그" in TEXT[ev.start : ev.end]


@pytest.mark.parametrize(
    ("quote", "transcript"),
    [
        ("배포 일정을 확정했어요", TEXT),
        ("네. 배포 일정을 확정하고 회의록도 공유했어요", "네."),  # 인용이 원문보다 김
        ("", TEXT),
        ("...", TEXT),  # 문장부호만 있는 인용
        ("아무 말", ""),
    ],
)
def test_quote_not_in_transcript_is_not_found(quote: str, transcript: str) -> None:
    ev = verify_evidence(quote, transcript)
    assert ev.status is EvidenceStatus.NOT_FOUND
    assert ev.start is None and ev.end is None
