"""날짜의 일지를 연다. 오늘 일지가 없으면 기본 양식으로 새로 만들고 이월을 적용한다."""

from datetime import date

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from worklog.journal.application.carry_over import carry_over
from worklog.journal.domain.journal import Journal
from worklog.journal.infrastructure.repository import JournalRepository
from worklog.shared.domain.errors import NotFound
from worklog.template.infrastructure.repository import TemplateRepository


def get_or_create_journal(session: Session, journal_date: date, today: date) -> Journal:
    repo = JournalRepository(session)
    journal = repo.get_by_date(journal_date)
    if journal is not None:
        return journal
    if journal_date != today:
        raise NotFound(f"{journal_date.isoformat()} 일지가 없어요.")
    template = TemplateRepository(session).get_default()
    journal = Journal(
        journal_date=journal_date,
        template_code=template.code,
        template_version=template.version,
        section_keys=tuple(template.section_keys()),
    )
    try:
        repo.save(journal)
        carry_over(repo, journal, template)
        session.commit()
    except IntegrityError:  # 같은 순간의 다른 요청이 먼저 만들었다
        session.rollback()
        existing = repo.get_by_date(journal_date)
        if existing is None:
            raise
        return existing
    return journal
