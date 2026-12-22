"""Journal 애그리거트: 하루 일지와 그 안의 항목들.

바깥에서는 Journal의 메서드로만 항목을 바꾼다. 그래야 규칙(마감된 일지는 바꿀 수 없음,
양식에 없는 칸은 거부)이 한곳에서 지켜진다.
"""

from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum

from worklog.journal.domain.evidence import Evidence
from worklog.shared.domain.errors import DomainError, JournalClosed, NotFound


class JournalStatus(StrEnum):
    OPEN = "OPEN"  # 작성 중
    CLOSED = "CLOSED"  # 마감


class ItemSource(StrEnum):
    AI = "AI"
    USER = "USER"


class UnknownSection(DomainError):
    code = "UNKNOWN_SECTION"


@dataclass
class JournalItem:
    section_key: str
    content: str
    position: int
    source: ItemSource
    id: int | None = None
    evidence: Evidence | None = None
    evidence_acknowledged: bool = False  # 사용자가 확인했거나 내용을 고침
    recording_id: int | None = None
    user_edited: bool = False


@dataclass
class Journal:
    journal_date: date
    template_code: str
    template_version: int
    section_keys: tuple[str, ...]
    status: JournalStatus = JournalStatus.OPEN
    items: list[JournalItem] = field(default_factory=list)
    id: int | None = None
    user_id: int = 1  # MVP는 단일 사용자 (ADR-008)

    # --- 규칙 확인 ---
    def _ensure_open(self) -> None:
        if self.status is JournalStatus.CLOSED:
            raise JournalClosed("마감한 일지는 바꿀 수 없어요.")

    def _ensure_section(self, key: str) -> None:
        if key not in self.section_keys:
            raise UnknownSection(f"양식에 없는 칸이에요: {key}")

    def _next_position(self, section_key: str) -> int:
        return 1 + max((i.position for i in self.items if i.section_key == section_key), default=0)

    def _find(self, item_id: int) -> JournalItem:
        for i in self.items:
            if i.id == item_id:
                return i
        raise NotFound(f"항목을 찾을 수 없어요: {item_id}")

    # --- 바꾸는 동작 ---
    def add_ai_item(
        self, section_key: str, content: str, evidence: Evidence, recording_id: int
    ) -> JournalItem:
        """새 AI 항목은 그 칸의 기존 항목 뒤에 덧붙인다(사용자가 고친 항목은 건드리지 않음)."""
        self._ensure_open()
        self._ensure_section(section_key)
        item = JournalItem(
            section_key=section_key,
            content=content,
            position=self._next_position(section_key),
            source=ItemSource.AI,
            evidence=evidence,
            recording_id=recording_id,
        )
        self.items.append(item)
        return item

    def add_user_item(self, section_key: str, content: str) -> JournalItem:
        self._ensure_open()
        self._ensure_section(section_key)
        item = JournalItem(
            section_key=section_key,
            content=content,
            position=self._next_position(section_key),
            source=ItemSource.USER,
        )
        self.items.append(item)
        return item

    def edit_item(self, item_id: int, content: str) -> None:
        self._ensure_open()
        item = self._find(item_id)
        if item.content != content:
            item.content = content
            item.user_edited = True
            item.evidence_acknowledged = True  # 이제 사용자가 쓴 내용이므로 근거 배지를 내린다

    def acknowledge_evidence(self, item_id: int) -> None:
        self._ensure_open()
        self._find(item_id).evidence_acknowledged = True

    def move_item(self, item_id: int, section_key: str) -> None:
        self._ensure_open()
        self._ensure_section(section_key)
        item = self._find(item_id)
        if item.section_key != section_key:
            item.position = self._next_position(section_key)
            item.section_key = section_key
            item.user_edited = True

    def delete_item(self, item_id: int) -> None:
        self._ensure_open()
        self.items.remove(self._find(item_id))
