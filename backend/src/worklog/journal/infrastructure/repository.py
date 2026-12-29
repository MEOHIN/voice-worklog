"""Journal 애그리거트를 통째로 읽고 저장한다 (저장소는 애그리거트 루트 단위)."""

import re
import unicodedata
from datetime import date
from pathlib import Path

from sqlalchemy import Date, bindparam, func, select, text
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

SQL_DIR = Path(__file__).parent / "sql"
CARRY_OVER_SQL = text(
    (SQL_DIR / "find_carry_over_source.sql").read_text(encoding="utf-8")
).bindparams(bindparam("today", type_=Date), bindparam("from_sections", expanding=True))

SEARCH_SQL = text((SQL_DIR / "search_items.sql").read_text(encoding="utf-8"))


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

    def find_unclosed_before(self, journal_date: date, user_id: int = 1) -> date | None:
        """마감을 잊은 가장 최근 일지의 날짜. 항목이 없는 일지는 알리지 않는다."""
        return self.s.scalar(
            select(func.max(JournalRow.journal_date)).where(
                JournalRow.user_id == user_id,
                JournalRow.journal_date < journal_date,
                JournalRow.status == JournalStatus.OPEN.value,
                select(JournalItemRow.id)
                .where(JournalItemRow.journal_id == JournalRow.id)
                .exists(),
            )
        )

    def neighbors(self, journal_date: date, user_id: int = 1) -> tuple[date | None, date | None]:
        """바로 앞뒤 일지의 날짜. 일지가 없는 날은 건너뛴다."""
        d = JournalRow.journal_date
        mine = JournalRow.user_id == user_id
        return (
            self.s.scalar(select(func.max(d)).where(mine, d < journal_date)),
            self.s.scalar(select(func.min(d)).where(mine, d > journal_date)),
        )

    def list_page(self, page: int, size: int, user_id: int = 1) -> tuple[list[JournalRow], int]:
        """최신순 한 쪽과 전체 개수."""
        mine = JournalRow.user_id == user_id
        rows = self.s.scalars(
            select(JournalRow)
            .where(mine)
            .order_by(JournalRow.journal_date.desc())
            .limit(size)
            .offset((page - 1) * size)
        ).all()
        return list(rows), self.s.scalar(select(func.count()).where(mine)) or 0

    def search_items(self, keyword: str, user_id: int = 1) -> dict[int, list[tuple[str, str]]]:
        """검색어가 들어간 항목의 (칸, 내용)을 일지별로 묶는다. 최신 일지가 먼저다."""
        # 사용자가 친 %와 _는 글자 그대로 찾는다
        escaped = re.sub(r"([\\%_])", r"\\\1", unicodedata.normalize("NFC", keyword))
        rows = self.s.execute(SEARCH_SQL, {"user_id": user_id, "pattern": f"%{escaped}%"})
        found: dict[int, list[tuple[str, str]]] = {}
        for journal_id, section_key, content in rows:
            found.setdefault(journal_id, []).append((section_key, content))
        return found

    def get_rows(self, journal_ids: list[int]) -> list[JournalRow]:
        """최신순."""
        return list(
            self.s.scalars(
                select(JournalRow)
                .where(JournalRow.id.in_(journal_ids))
                .order_by(JournalRow.journal_date.desc())
            )
        )

    def count_items(self, journal_ids: list[int]) -> dict[tuple[int, str], int]:
        """(일지, 칸)별 항목 수."""
        rows = self.s.execute(
            select(JournalItemRow.journal_id, JournalItemRow.section_key, func.count())
            .where(JournalItemRow.journal_id.in_(journal_ids))
            .group_by(JournalItemRow.journal_id, JournalItemRow.section_key)
        )
        return {(journal_id, key): n for journal_id, key, n in rows}

    def find_carry_over_source(
        self, today: date, from_sections: list[str], user_id: int = 1
    ) -> list[tuple[int, str, str]]:
        """이월할 항목의 (id, 칸, 내용)."""
        rows = self.s.execute(
            CARRY_OVER_SQL, {"user_id": user_id, "today": today, "from_sections": from_sections}
        )
        return [(r.id, r.section_key, r.content) for r in rows]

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
            closed_at=row.closed_at,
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
                    completed_at=r.completed_at,
                    carried_from_item_id=r.carried_from_item_id,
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
            row.closed_at = journal.closed_at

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
            r.completed_at = item.completed_at
            r.carried_from_item_id = item.carried_from_item_id
            if item.id is None:
                self.s.flush()
                item.id = r.id
        for item_id, r in existing.items():
            if item_id not in kept:
                self.s.delete(r)
        self.s.flush()
