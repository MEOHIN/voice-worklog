from datetime import date
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Query, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from worklog.bootstrap import Container
from worklog.journal.application.close_journal import close_journal
from worklog.journal.application.draft_journal import process_recording
from worklog.journal.application.edit_transcript import edit_transcript
from worklog.journal.application.get_or_create_journal import get_or_create_journal
from worklog.journal.application.update_items import ItemOp, update_items
from worklog.journal.domain.journal import Journal
from worklog.journal.infrastructure.orm import JournalRow
from worklog.journal.infrastructure.repository import JournalRepository
from worklog.journal.presentation.schemas import (
    CloseIn,
    ItemOut,
    JournalListOut,
    JournalOut,
    JournalSummaryOut,
    MatchOut,
    PatchItemsIn,
    RecordingOut,
    SectionCountOut,
    StatusOut,
    TranscriptIn,
    TranscriptOut,
    UploadOut,
)
from worklog.shared.domain.errors import DomainError, NotFound
from worklog.shared.presentation.deps import get_container, get_session, get_today
from worklog.template.infrastructure.repository import TemplateRepository
from worklog.template.presentation.router import SectionOut
from worklog.transcription.application.upload_recording import upload_recording
from worklog.transcription.domain.recording import RecordingStatus
from worklog.transcription.infrastructure.orm import RecordingRow, TranscriptRow

router = APIRouter(prefix="/api", tags=["journals"])
SessionDep = Annotated[Session, Depends(get_session)]
ContainerDep = Annotated[Container, Depends(get_container)]
TodayDep = Annotated[date, Depends(get_today)]


# 실패 원인(예외 이름) → 사용자가 할 수 있는 일
_KEY = "API 키를 확인해 주세요."
_NETWORK = "인터넷 연결을 확인해 주세요."
FAILURE_MESSAGES = {
    "APIConnectionError": _NETWORK,
    "APITimeoutError": _NETWORK,
    "AuthenticationError": _KEY,
    "PermissionDeniedError": _KEY,
    "RateLimitError": "API 사용 한도나 잔액을 확인해 주세요.",
    "Interrupted": "정리하는 중에 서버가 꺼졌어요.",
}


def _recordings(session: Session, journal_id: int) -> list[RecordingOut]:
    rows = session.scalars(
        select(RecordingRow).where(RecordingRow.journal_id == journal_id).order_by(RecordingRow.id)
    ).all()
    return [
        RecordingOut(
            id=r.id,
            status=r.status,
            section=r.target_section,
            error_message=FAILURE_MESSAGES.get(r.error_code or ""),
        )
        for r in rows
    ]


def _journal_out(session: Session, j: Journal) -> JournalOut:
    template = TemplateRepository(session).get(j.template_code, j.template_version)
    assert j.id is not None
    repo = JournalRepository(session)
    prev_date, next_date = repo.neighbors(j.journal_date, j.user_id)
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
                evidence_start=i.evidence.start if i.evidence else None,
                evidence_end=i.evidence.end if i.evidence else None,
                evidence_acknowledged=i.evidence_acknowledged,
                completed_at=i.completed_at,
                recording_id=i.recording_id,
            )
            for i in sorted(j.items, key=lambda x: (x.section_key, x.position))
        ],
        recordings=_recordings(session, j.id),
        unclosed_date=repo.find_unclosed_before(j.journal_date, j.user_id),
        closed_at=j.closed_at,
        prev_date=prev_date,
        next_date=next_date,
    )


def _schedule(bg: BackgroundTasks, c: Container, recording_id: int) -> None:
    bg.add_task(
        process_recording, c.db.session_factory, recording_id, c.stt, c.classifier, c.storage
    )


@router.get("/journals", response_model=JournalListOut)
def list_journals(
    session: SessionDep,
    page: Annotated[int, Query(ge=1, le=100_000)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 20,
    q: Annotated[str, Query(max_length=100)] = "",
) -> JournalListOut:
    """일지 목록. 최신순, 칸별 항목 수 요약. q가 있으면 그 말이 들어간 일지만."""
    repo = JournalRepository(session)
    found: dict[int, list[tuple[str, str]]] = {}
    if q.strip():
        found = repo.search_items(q.strip())
        rows = repo.get_rows(list(found)[(page - 1) * size : page * size])
        total = len(found)
    else:
        rows, total = repo.list_page(page, size)
    counts = repo.count_items([r.id for r in rows])

    def summary(r: JournalRow) -> JournalSummaryOut:
        template = TemplateRepository(session).get(r.template_code, r.template_version)
        labels = {s.key: s.label for s in template.sections}
        return JournalSummaryOut(
            date=r.journal_date,
            status=r.status,
            sections=[
                SectionCountOut(key=key, label=label, count=counts.get((r.id, key), 0))
                for key, label in labels.items()
            ],
            matches=[
                MatchOut(label=labels[key], content=content) for key, content in found.get(r.id, [])
            ],
        )

    return JournalListOut(items=[summary(r) for r in rows], total=total)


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


class StillProcessing(DomainError):
    code = "STILL_PROCESSING"
    status = 409


def _recording(session: Session, recording_id: int) -> RecordingRow:
    rec = session.get(RecordingRow, recording_id)
    if rec is None:
        raise NotFound(f"녹음을 찾을 수 없어요: {recording_id}")
    return rec


def _transcript(session: Session, rec: RecordingRow) -> TranscriptRow:
    row = session.query(TranscriptRow).filter_by(recording_id=rec.id).one_or_none()
    if row is None:
        raise NotFound("받아 적은 말이 아직 없어요.")
    return row


def _ensure_settled(rec: RecordingRow) -> None:
    if RecordingStatus(rec.status).in_progress:
        raise StillProcessing("아직 정리하고 있어요. 끝난 뒤에 다시 시도해 주세요.")


@router.post(
    "/recordings/{recording_id}/retry",
    response_model=UploadOut,
    status_code=status.HTTP_202_ACCEPTED,
)
def retry_recording(
    recording_id: int, bg: BackgroundTasks, session: SessionDep, container: ContainerDep
) -> UploadOut:
    """실패한 녹음 하나만 다시 처리한다(녹음 단위 재시도)."""
    rec = _recording(session, recording_id)
    if rec.status != RecordingStatus.FAILED.value:
        raise NotRetryable("실패한 녹음만 다시 시도할 수 있어요.")
    rec.status = RecordingStatus.UPLOADED.value
    rec.error_code = None
    session.commit()
    _schedule(bg, container, rec.id)
    return UploadOut(recording_id=rec.id, status=rec.status)


@router.get("/recordings/{recording_id}/transcript", response_model=TranscriptOut)
def get_transcript(recording_id: int, session: SessionDep) -> TranscriptOut:
    row = _transcript(session, _recording(session, recording_id))
    return TranscriptOut(text=row.text, original_text=row.original_text)


@router.put("/recordings/{recording_id}/transcript", response_model=TranscriptOut)
def put_transcript(recording_id: int, body: TranscriptIn, session: SessionDep) -> TranscriptOut:
    """받아 적은 말 고치기(원본 보존). 근거는 고친 글로 다시 대조한다."""
    rec = _recording(session, recording_id)
    row = _transcript(session, rec)
    _ensure_settled(rec)
    edit_transcript(session, rec, row, body.text)
    return TranscriptOut(text=row.text, original_text=row.original_text)


@router.post(
    "/recordings/{recording_id}/reclassify",
    response_model=UploadOut,
    status_code=status.HTTP_202_ACCEPTED,
)
def reclassify_recording(
    recording_id: int, bg: BackgroundTasks, session: SessionDep, container: ContainerDep
) -> UploadOut:
    """고친 글로 다시 정리한다. 사용자가 고치지 않은 AI 항목만 바뀐다."""
    rec = _recording(session, recording_id)
    _transcript(session, rec)
    _ensure_settled(rec)
    rec.status = RecordingStatus.CLASSIFYING.value
    rec.error_code = None
    session.commit()
    _schedule(bg, container, rec.id)
    return UploadOut(recording_id=rec.id, status=rec.status)
