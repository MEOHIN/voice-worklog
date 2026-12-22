from datetime import date
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from worklog.bootstrap import Container
from worklog.journal.application.close_journal import close_journal
from worklog.journal.application.draft_journal import process_recording
from worklog.journal.application.get_or_create_journal import get_or_create_journal
from worklog.journal.application.update_items import ItemOp, update_items
from worklog.journal.domain.journal import Journal
from worklog.journal.infrastructure.repository import JournalRepository
from worklog.journal.presentation.schemas import (
    CloseIn,
    ItemOut,
    JournalOut,
    PatchItemsIn,
    RecordingOut,
    StatusOut,
    UploadOut,
)
from worklog.shared.domain.errors import DomainError, NotFound
from worklog.shared.presentation.deps import get_container, get_session, get_today
from worklog.template.infrastructure.repository import TemplateRepository
from worklog.template.presentation.router import SectionOut
from worklog.transcription.application.upload_recording import upload_recording
from worklog.transcription.domain.recording import RecordingStatus
from worklog.transcription.infrastructure.orm import RecordingRow

router = APIRouter(prefix="/api", tags=["journals"])
SessionDep = Annotated[Session, Depends(get_session)]
ContainerDep = Annotated[Container, Depends(get_container)]
TodayDep = Annotated[date, Depends(get_today)]


def _recordings(session: Session, journal_id: int) -> list[RecordingOut]:
    rows = session.scalars(
        select(RecordingRow).where(RecordingRow.journal_id == journal_id).order_by(RecordingRow.id)
    ).all()
    return [RecordingOut(id=r.id, status=r.status, section=r.target_section) for r in rows]


def _journal_out(session: Session, j: Journal) -> JournalOut:
    template = TemplateRepository(session).get(j.template_code, j.template_version)
    assert j.id is not None
    return JournalOut(
        date=j.journal_date,
        status=j.status.value,
        template_code=j.template_code,
        template_version=j.template_version,
        sections=[SectionOut(key=s.key, label=s.label, order=s.order) for s in template.sections],
        items=[
            ItemOut(
                id=i.id or 0,
                section_key=i.section_key,
                content=i.content,
                position=i.position,
                source=i.source.value,
                user_edited=i.user_edited,
                evidence_quote=i.evidence.quote if i.evidence else None,
                evidence_status=i.evidence.status.value if i.evidence else None,
                evidence_acknowledged=i.evidence_acknowledged,
                completed_at=i.completed_at,
                recording_id=i.recording_id,
            )
            for i in sorted(j.items, key=lambda x: (x.section_key, x.position))
        ],
        recordings=_recordings(session, j.id),
        unclosed_date=JournalRepository(session).find_unclosed_before(j.journal_date, j.user_id),
    )


def _schedule(bg: BackgroundTasks, c: Container, recording_id: int) -> None:
    bg.add_task(
        process_recording, c.db.session_factory, recording_id, c.stt, c.classifier, c.storage
    )


@router.get("/journals/{journal_date}", response_model=JournalOut)
def get_journal(journal_date: date, session: SessionDep, today: TodayDep) -> JournalOut:
    """일지 조회. 오늘 날짜면 없을 때 새로 만든다."""
    return _journal_out(session, get_or_create_journal(session, journal_date, today))


@router.get("/journals/{journal_date}/status", response_model=StatusOut)
def get_status(journal_date: date, session: SessionDep) -> StatusOut:
    """처리 상태 조회(화면이 1초마다 부름). 가벼운 응답."""

    j = JournalRepository(session).get_by_date(journal_date)
    if j is None or j.id is None:
        raise NotFound(f"{journal_date.isoformat()} 일지가 없어요.")
    return StatusOut(recordings=_recordings(session, j.id))


@router.patch("/journals/{journal_date}/items", response_model=JournalOut)
def patch_items(journal_date: date, body: PatchItemsIn, session: SessionDep) -> JournalOut:
    ops = [ItemOp(op=o.op, id=o.id, section_key=o.section_key, content=o.content) for o in body.ops]
    return _journal_out(session, update_items(session, journal_date, ops))


@router.post("/journals/{journal_date}/close", response_model=JournalOut)
def post_close(
    journal_date: date, body: CloseIn, session: SessionDep, today: TodayDep
) -> JournalOut:
    """마감. 확인하지 않은 '근거 없음' 항목이 있으면 409와 항목 목록을 돌려준다."""
    return _journal_out(
        session, close_journal(session, journal_date, body.confirm_unverified, today)
    )


@router.post(
    "/journals/{journal_date}/recordings",
    response_model=UploadOut,
    status_code=status.HTTP_202_ACCEPTED,
)
async def post_recording(
    journal_date: date,
    bg: BackgroundTasks,
    session: SessionDep,
    container: ContainerDep,
    file: Annotated[UploadFile, File()],
    section: Annotated[str | None, Form()] = None,
) -> UploadOut:
    """녹음 업로드. 바로 202(번호표)를 돌려주고, 처리는 백그라운드에서 한다."""
    data = await file.read()
    rec = upload_recording(
        session,
        container.storage,
        journal_date,
        data,
        file.content_type or "",
        section or None,
        container.settings.max_upload_mb * 1024 * 1024,
    )
    _schedule(bg, container, rec.id)
    return UploadOut(recording_id=rec.id, status=rec.status)


class NotRetryable(DomainError):
    code = "NOT_RETRYABLE"
    status = 409


@router.post(
    "/recordings/{recording_id}/retry",
    response_model=UploadOut,
    status_code=status.HTTP_202_ACCEPTED,
)
def retry_recording(
    recording_id: int, bg: BackgroundTasks, session: SessionDep, container: ContainerDep
) -> UploadOut:
    """실패한 녹음 하나만 다시 처리한다(녹음 단위 재시도)."""
    rec = session.get(RecordingRow, recording_id)
    if rec is None:
        raise NotFound(f"녹음을 찾을 수 없어요: {recording_id}")
    if rec.status != RecordingStatus.FAILED.value:
        raise NotRetryable("실패한 녹음만 다시 시도할 수 있어요.")
    rec.status = RecordingStatus.UPLOADED.value
    rec.error_code = None
    session.commit()
    _schedule(bg, container, rec.id)
    return UploadOut(recording_id=rec.id, status=rec.status)
