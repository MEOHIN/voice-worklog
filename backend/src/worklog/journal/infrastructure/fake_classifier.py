"""Fake 분류 어댑터: LLM을 부르지 않고 간단한 규칙으로 항목을 만든다.

진짜 어댑터와 같은 모양(칸, 내용, 근거 문장)을 돌려줘야
12/22에 바꿔 끼울 때 화면·저장이 깨지지 않는다.
"""

import re

from worklog.journal.domain.ports import CarriedItem, ClassifiedItem
from worklog.template.domain.form_template import FormTemplate

# 자유 녹음일 때 쓰는 단순 규칙 (앞에 있는 것이 우선)
_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    ("tomorrow_todo", ("내일",)),
    ("in_progress", ("아직", "하고 있", "만들고 있", "진행 중")),
    ("today_done", ("했어", "고쳤", "끝냈", "완료")),
    ("today_todo", ("예정", "할 거", "하려고")),
]


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?。])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def _guess_section(sentence: str, allowed: list[str]) -> str:
    for key, words in _KEYWORDS:
        if key in allowed and any(w in sentence for w in words):
            return key
    return allowed[0]


class FakeJournalClassifier:
    def classify(
        self,
        transcript: str,
        template: FormTemplate,
        target_section: str | None,
        carried: list[CarriedItem],
    ) -> list[ClassifiedItem]:
        allowed = template.section_keys()
        items = []
        for sentence in split_sentences(transcript):
            section = target_section or _guess_section(sentence, allowed)
            items.append(
                ClassifiedItem(
                    section_key=section,
                    content=sentence.rstrip(".!? "),
                    evidence_quote=sentence,
                    same_as=next((c.id for c in carried if c.content in sentence), None),
                )
            )
        return items
