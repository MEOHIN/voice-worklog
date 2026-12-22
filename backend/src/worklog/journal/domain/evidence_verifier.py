"""근거 검증: 모델이 쓴 인용이 받아 적은 글에 실제로 있는지 대조한다.

한계(ADR-005): 인용이 원문에 있는지만 본다. 항목 내용이 그 인용에서 나왔는지는 보지 않는다.
"""

import unicodedata

from rapidfuzz import fuzz

from worklog.journal.domain.evidence import Evidence, EvidenceStatus

FUZZY_THRESHOLD = 90  # 초기값. 실제 녹음 점수로 조정한다


def _normalize(text: str) -> tuple[str, list[int]]:
    """문장부호를 빼고 공백을 하나로 줄인다. 글자마다 원문 위치를 함께 돌려준다."""
    chars: list[str] = []
    positions: list[int] = []
    for pos, ch in enumerate(text):
        if unicodedata.category(ch).startswith("P"):
            continue
        if ch.isspace():
            if not chars or chars[-1] == " ":
                continue
            ch = " "
        chars.append(ch)
        positions.append(pos)
    if chars and chars[-1] == " ":
        chars.pop()
        positions.pop()
    return "".join(chars), positions


def verify_evidence(quote: str, transcript: str) -> Evidence:
    source, positions = _normalize(unicodedata.normalize("NFC", transcript))
    target, _ = _normalize(unicodedata.normalize("NFC", quote))
    if not source or not target:
        return Evidence(quote, EvidenceStatus.NOT_FOUND, 0)

    start = source.find(target)
    if start >= 0:
        status, score, end = EvidenceStatus.VERIFIED, 100.0, start + len(target)
    else:
        if len(target) > len(source):
            # partial_ratio는 짧은 쪽을 긴 쪽에서 찾으므로, 인용이 더 길면 지어낸 부분을 놓친다
            score, start, end = fuzz.ratio(target, source), 0, len(source)
        else:
            match = fuzz.partial_ratio_alignment(target, source)
            score, start, end = match.score, match.dest_start, match.dest_end
        if score < FUZZY_THRESHOLD:
            return Evidence(quote, EvidenceStatus.NOT_FOUND, score)
        status = EvidenceStatus.FUZZY
    return Evidence(quote, status, score, positions[start], positions[end - 1] + 1)
