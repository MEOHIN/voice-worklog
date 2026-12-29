"""일지 하나를 PDF로 내보낸다. 읽기만 하므로 없는 날짜의 일지를 만들지 않는다."""

from datetime import date
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from sqlalchemy.orm import Session

from worklog.export.domain.ports import PdfRenderer
from worklog.journal.infrastructure.repository import JournalRepository
from worklog.shared.domain.errors import NotFound
from worklog.template.infrastructure.repository import TemplateRepository

_env = Environment(
    loader=FileSystemLoader(Path(__file__).parents[1] / "infrastructure" / "templates"),
    autoescape=True,  # 말한 내용이 HTML로 해석되지 않게 한다
    undefined=StrictUndefined,
)


def export_journal_pdf(
    session: Session, renderer: PdfRenderer, journal_date: date, author: str
) -> bytes:
    journal = JournalRepository(session).get_by_date(journal_date)
    if journal is None:
        raise NotFound(f"{journal_date.isoformat()} 일지가 없어요.")
    template = TemplateRepository(session).get(journal.template_code, journal.template_version)
    items = sorted(journal.items, key=lambda i: i.position)
    d = journal_date
    html = _env.get_template("journal.html.j2").render(
        title=template.pdf_title,
        day=f"{d.year}년 {d.month}월 {d.day}일 ({'월화수목금토일'[d.weekday()]})",
        author=author,
        closed_at=journal.closed_at,
        sections=[
            (s.label, [i.content for i in items if i.section_key == s.key])
            for s in template.sections
        ],
    )
    return renderer.render(html)
