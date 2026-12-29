"""양식(FormTemplate): 일지의 칸 구성을 코드가 아니라 데이터로 정의한다."""

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class SectionDefinition:
    key: str
    label: str
    order: int
    llm_hint: str = ""
    carry_over_from: str | None = None


@dataclass(frozen=True)
class FormTemplate:
    code: str
    version: int
    name: str
    sections: tuple[SectionDefinition, ...]
    stt_terms: tuple[str, ...] = field(default_factory=tuple)
    pdf_title: str = "업무일지"

    @classmethod
    def from_definition(cls, d: dict[str, Any]) -> "FormTemplate":
        sections = tuple(
            sorted(
                (
                    SectionDefinition(
                        key=s["key"],
                        label=s["label"],
                        order=s["order"],
                        llm_hint=s.get("llm_hint", ""),
                        carry_over_from=s.get("carry_over_from"),
                    )
                    for s in d["sections"]
                ),
                key=lambda s: s.order,
            )
        )
        return cls(
            code=d["code"],
            version=d["version"],
            name=d["name"],
            sections=sections,
            stt_terms=tuple(d.get("stt_terms", [])),
            pdf_title=d.get("pdf", {}).get("title", "업무일지"),
        )

    def section_keys(self) -> list[str]:
        return [s.key for s in self.sections]

    def has_section(self, key: str) -> bool:
        return key in self.section_keys()
