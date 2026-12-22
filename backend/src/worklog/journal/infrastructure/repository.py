"""Journal 애그리거트를 통째로 읽고 저장한다 (저장소는 애그리거트 루트 단위)."""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from worklog.journal.domain.evidence import Evidence, EvidenceStatus
from worklog.journal.domain.journal import (
    ItemSource,
    Journal,
    JournalItem,
    JournalStatus,
)
from worklog.journal.infrastructure.orm import JournalItemRow, JournalRow
from worklog.template.infrastructure.repository import TemplateRepository


def _evidence(r: JournalItemRow) -> Evidence | None:
    if r.evidence_quote is None or r.evidence_status is None:
        return None
    return Evidence(
        quote=r.evidence_quote,
        status=EvidenceStatus(r.evidence_status),
        score=r.evidence_score or 0,
        start=r.evidence_start,
        end=r.evidence_end,
    )


class JournalRepository:
    def __init__(self, session: Session) -> None:
        self.s = session

    def get_by_date(self, journal_date: date, user_id: int = 1) -> Journal | None:
        row = self.s.scalars(
            select(JournalRow).where(
                JournalRow.user_id == user_id, JournalRow.journal_date == journal_date
            )
        ).first()
        return self._to_domain(row) if row else None

    def get(self, journal_id: int) -> Journal:
        return self._to_domain(self.s.get_one(JournalRow, journal_id))

    def _to_domain(self, row: JournalRow) -> Journal:
        template = TemplateRepository(self.s).get(row.template_code, row.template_version)
        item_rows = self.s.scalars(
            select(JournalItemRow)
            .where(JournalItemRow.journal_id == row.id)
            .order_by(JournalItemRow.section_key, JournalItemRow.position)
        ).all()
        return Journal(
            id=row.id,
            user_id=row.user_id,
            journal_date=row.journal_date,
            template_code=row.template_code,
            template_version=row.template_version,
            section_keys=tuple(template.section_keys()),
            status=JournalStatus(row.status),
            items=[
                JournalItem(
                    id=r.id,
                    section_key=r.section_key,
                    content=r.content,
                    position=r.position,
                    source=ItemSource(r.source),
                    evidence=_evidence(r),
                    evidence_acknowledged=r.evidence_acknowledged,
                    recording_id=r.recording_id,
                    user_edited=r.user_edited,
                )
                for r in item_rows
            ],
        )

    def save(self, journal: Journal) -> None:
        """애그리거트 상태를 DB에 반영한다. 새 항목은 추가, 바뀐 항목은 수정, 빠진 항목은 삭제."""
        if journal.id is None:
            row = JournalRow(
                user_id=journal.user_id,
                journal_date=journal.journal_date,
                template_code=journal.template_code,
                template_version=journal.template_version,
                status=journal.status.value,
            )
            self.s.add(row)
            self.s.flush()
            journal.id = row.id
        else:
            row = self.s.get_one(JournalRow, journal.id)
            row.status = journal.status.value

        existing = {
            r.id: r
            for r in self.s.scalars(
                select(JournalItemRow).where(JournalItemRow.journal_id == journal.id)
            )
        }
        kept: set[int] = set()
        for item in journal.items:
            if item.id is None:
                r = JournalItemRow(journal_id=journal.id)
                self.s.add(r)
            else:
                r = existing[item.id]
                kept.add(item.id)
            r.section_key = item.section_key
            r.content = item.content
            r.position = item.position
            r.source = item.source.value
            r.user_edited = item.user_edited
            ev = item.evidence
            r.evidence_quote = ev.quote if ev else None
            r.evidence_status = ev.status.value if ev else None
            r.evidence_score = ev.score if ev else None
            r.evidence_start = ev.start if ev else None
            r.evidence_end = ev.end if ev else None
            r.evidence_acknowledged = item.evidence_acknowledged
            r.recording_id = item.recording_id
            if item.id is None:
                self.s.flush()
                item.id = r.id
        for item_id, r in existing.items():
            if item_id not in kept:
                self.s.delete(r)
        self.s.flush()
