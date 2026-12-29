"""분류 포트: 받아 적은 글 + 양식 → 칸별 항목(+근거 문장). 어느 업체를 쓰는지는 모른다."""

from dataclasses import dataclass
from typing import Protocol

from worklog.template.domain.form_template import FormTemplate


@dataclass(frozen=True)
class ClassifiedItem:
    section_key: str
    content: str
    evidence_quote: str  # 받아 적은 글에서 그대로 옮긴 근거 문장
    same_as: int | None = None  # 이월된 항목과 같은 일이면 그 항목의 id


@dataclass(frozen=True)
class CarriedItem:
    id: int
    section_key: str
    content: str


class JournalClassifier(Protocol):
    def classify(
        self,
        transcript: str,
        template: FormTemplate,
        target_section: str | None,
        carried: list[CarriedItem],
    ) -> list[ClassifiedItem]:
        """target_section이 있으면 그 칸에만 넣는다(칸 선택 녹음, A1)."""
        ...
