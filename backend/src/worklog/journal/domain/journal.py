"""Journal 애그리거트: 하루 일지와 그 안의 항목들.

바깥에서는 Journal의 메서드로만 항목을 바꾼다. 그래야 규칙(양식에 없는 칸은 거부,
할 일만 완료)이 한곳에서 지켜진다.
"""

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import StrEnum

from worklog.journal.domain.evidence import Evidence
from worklog.shared.domain.errors import DomainError, NotFound

COMPLETABLE = ("today_todo", "in_progress")
TODAY_DONE = "today_done"


class ItemSource(StrEnum):
    AI = "AI"
    USER = "USER"
    CARRIED_OVER = "CARRIED_OVER"  # 직전 일지에서 이월


class UnknownSection(DomainError):
    code = "UNKNOWN_SECTION"


class NotCompletable(DomainError):
    code = "NOT_COMPLETABLE"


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
    carried_from_item_id: int | None = None
    completed_at: datetime | None = None  # 할 일을 완료한 시각. 있으면 이월하지 않는다


@dataclass
class Journal:
    journal_date: date
    template_code: str
    template_version: int
    section_keys: tuple[str, ...]
    items: list[JournalItem] = field(default_factory=list)
    id: int | None = None
    user_id: int = 1  # MVP는 단일 사용자 (ADR-008)

    # --- 규칙 확인 ---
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

    def discard_ai_items(self, recording_id: int) -> None:
        """다시 정리하기 전에 그 녹음의 AI 항목을 비운다. 사용자가 고친 항목은 남긴다."""
        self.items = [
            i
            for i in self.items
            if i.recording_id != recording_id or i.source is not ItemSource.AI or i.user_edited
        ]

    def add_user_item(self, section_key: str, content: str) -> JournalItem:
        self._ensure_section(section_key)
        item = JournalItem(
            section_key=section_key,
            content=content,
            position=self._next_position(section_key),
            source=ItemSource.USER,
        )
        self.items.append(item)
        return item

    def add_carried_item(self, section_key: str, content: str, from_item_id: int) -> JournalItem:
        item = self.add_user_item(section_key, content)
        item.source = ItemSource.CARRIED_OVER
        item.carried_from_item_id = from_item_id
        return item

    def edit_item(self, item_id: int, content: str) -> None:
        item = self._find(item_id)
        if item.content != content:
            item.content = content
            item.user_edited = True
            item.evidence_acknowledged = True  # 이제 사용자가 쓴 내용이므로 근거 배지를 내린다

    def acknowledge_evidence(self, item_id: int) -> None:
        self._find(item_id).evidence_acknowledged = True

    def move_item(self, item_id: int, section_key: str, before_id: int | None = None) -> None:
        """그 칸의 before_id 항목 앞에 놓는다. 없거나 그 칸에서 사라진 항목이면 맨 끝."""
        self._ensure_section(section_key)
        item = self._find(item_id)
        others = sorted(
            (i for i in self.items if i.section_key == section_key and i is not item),
            key=lambda i: i.position,
        )
        at = next((n for n, i in enumerate(others) if i.id == before_id), len(others))
        others.insert(at, item)
        for position, i in enumerate(others, start=1):
            i.position = position
        if item.section_key != section_key:  # 순서만 바꾼 것은 고친 것으로 보지 않는다
            item.section_key = section_key
            item.user_edited = True
            item.completed_at = None  # 다시 옮기면 완료를 취소한 것으로 본다

    def complete_item(self, item_id: int) -> None:
        item = self._find(item_id)
        if item.section_key not in COMPLETABLE:
            raise NotCompletable("'오늘 할 일'과 '진행 중' 항목만 완료할 수 있어요.")
        self.move_item(item_id, TODAY_DONE)
        item.completed_at = datetime.now()

    def delete_item(self, item_id: int) -> None:
        self.items.remove(self._find(item_id))
