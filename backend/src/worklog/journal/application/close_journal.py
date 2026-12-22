"""하루 마감: 근거 없음 경고가 남아 있으면 사용자 확인을 받은 뒤에만 마감한다.

지난 날짜를 마감하면 이미 열려 있는 오늘 일지에 이월을 반영한다.
"""

from datetime import date

from sqlalchemy.orm import Session

from worklog.journal.application.carry_over import carry_over
from worklog.journal.domain.journal import Journal, JournalStatus
from worklog.journal.infrastructure.repository import JournalRepository
from worklog.shared.domain.errors import NotFound
from worklog.template.infrastructure.repository import TemplateRepository


def close_journal(
    session: Session, journal_date: date, confirm_unverified: bool, today: date
) -> Journal:
    repo = JournalRepository(session)
    journal = repo.get_by_date(journal_date)
    if journal is None:
        raise NotFound(f"{journal_date.isoformat()} 일지가 없어요.")
    if journal.status is JournalStatus.CLOSED:
        return journal
    journal.close(confirm_unverified)
    repo.save(journal)
    if journal_date < today and (current := repo.get_by_date(today)):
        template = TemplateRepository(session).get(current.template_code, current.template_version)
        carry_over(repo, current, template)
    session.commit()
    return journal
