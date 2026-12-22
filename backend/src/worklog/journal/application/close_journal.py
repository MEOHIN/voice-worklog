"""하루 마감: 근거 없음 경고가 남아 있으면 사용자 확인을 받은 뒤에만 마감한다."""

from datetime import date

from sqlalchemy.orm import Session

from worklog.journal.domain.journal import Journal
from worklog.journal.infrastructure.repository import JournalRepository
from worklog.shared.domain.errors import NotFound


def close_journal(session: Session, journal_date: date, confirm_unverified: bool) -> Journal:
    repo = JournalRepository(session)
    journal = repo.get_by_date(journal_date)
    if journal is None:
        raise NotFound(f"{journal_date.isoformat()} 일지가 없어요.")
    journal.close(confirm_unverified)
    repo.save(journal)
    session.commit()
    return journal
