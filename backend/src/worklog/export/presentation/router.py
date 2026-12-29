from datetime import date
from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from worklog.bootstrap import Container
from worklog.export.application.export_journal_pdf import export_journal_pdf
from worklog.shared.presentation.deps import get_container, get_session

router = APIRouter(prefix="/api", tags=["export"])


@router.get(
    "/journals/{journal_date}/pdf",
    response_class=Response,
    responses={200: {"content": {"application/pdf": {}}}},
)
def get_pdf(
    journal_date: date,
    session: Annotated[Session, Depends(get_session)],
    container: Annotated[Container, Depends(get_container)],
) -> Response:
    pdf = export_journal_pdf(session, container.pdf, journal_date, container.settings.author_name)
    name = quote(f"업무일지_{journal_date.isoformat()}.pdf")
    return Response(
        pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{name}"},
    )
