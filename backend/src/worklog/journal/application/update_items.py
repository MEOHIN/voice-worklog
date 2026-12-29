"""항목 일괄 변경: 추가·수정·이동·삭제를 한 번에 받아 애그리거트 메서드로 적용한다."""

from dataclasses import dataclass
from datetime import date
from typing import Literal

from sqlalchemy.orm import Session

from worklog.journal.domain.journal import Journal
from worklog.journal.infrastructure.repository import JournalRepository
from worklog.shared.domain.errors import NotFound


@dataclass(frozen=True)
class ItemOp:
    op: Literal["add", "update", "move", "delete", "acknowledge", "complete"]
    id: int | None = None
    section_key: str | None = None
    before_id: int | None = None
    content: str | None = None


def update_items(session: Session, journal_date: date, ops: list[ItemOp]) -> Journal:
    repo = JournalRepository(session)
    journal = repo.get_by_date(journal_date)
    if journal is None:
        raise NotFound(f"{journal_date.isoformat()} 일지가 없어요.")
    for o in ops:
        if o.op == "add":
            journal.add_user_item(o.section_key or "", o.content or "")
        elif o.op == "update":
            journal.edit_item(_id(o), o.content or "")
        elif o.op == "move":
            journal.move_item(_id(o), o.section_key or "", o.before_id)
        elif o.op == "delete":
            journal.delete_item(_id(o))
        elif o.op == "acknowledge":
            journal.acknowledge_evidence(_id(o))
        elif o.op == "complete":
            journal.complete_item(_id(o))
    repo.save(journal)
    session.commit()
    return journal


def _id(o: ItemOp) -> int:
    if o.id is None:
        raise NotFound("항목 id가 필요해요.")
    return o.id
