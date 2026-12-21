"""녹음 받기: 파일을 보관하고 UPLOADED 상태로 기록한다. 처리는 백그라운드에서 한다."""

from datetime import date

from sqlalchemy.orm import Session

from worklog.journal.domain.journal import JournalStatus, UnknownSection
from worklog.journal.infrastructure.repository import JournalRepository
from worklog.shared.domain.errors import DomainError, JournalClosed, NotFound
from worklog.transcription.domain.ports import AudioStorage
from worklog.transcription.domain.recording import RecordingStatus
from worklog.transcription.infrastructure.orm import RecordingRow

ALLOWED_MIME = {
    "audio/webm": ".webm",
    "audio/ogg": ".ogg",
    "audio/mp4": ".m4a",
    "audio/mpeg": ".mp3",
    "audio/wav": ".wav",
    "audio/x-wav": ".wav",
}


class InvalidAudio(DomainError):
    code = "INVALID_AUDIO"


def upload_recording(
    session: Session,
    storage: AudioStorage,
    journal_date: date,
    data: bytes,
    mime_type: str,
    section: str | None,
    max_bytes: int,
) -> RecordingRow:
    base_mime = mime_type.split(";")[0].strip().lower()
    if base_mime not in ALLOWED_MIME:
        raise InvalidAudio(f"지원하지 않는 오디오 형식이에요: {mime_type}")
    if not data:
        raise InvalidAudio("녹음 파일이 비어 있어요.")
    if len(data) > max_bytes:
        raise InvalidAudio("녹음 파일이 너무 커요.")

    journal = JournalRepository(session).get_by_date(journal_date)
    if journal is None:
        raise NotFound(f"{journal_date.isoformat()} 일지가 없어요.")
    if journal.status is JournalStatus.CLOSED:
        raise JournalClosed("마감한 일지에는 녹음을 추가할 수 없어요.")
    if section is not None and section not in journal.section_keys:
        raise UnknownSection(f"양식에 없는 칸이에요: {section}")

    path = storage.save(data, ALLOWED_MIME[base_mime])
    rec = RecordingRow(
        journal_id=journal.id,
        target_section=section,
        file_path=path,
        mime_type=base_mime,
        size_bytes=len(data),
        status=RecordingStatus.UPLOADED.value,
    )
    session.add(rec)
    session.commit()
    return rec
