"""받아 적은 말 고치기: STT 원본은 남기고 현재 글만 바꾼 뒤, 그 녹음의 근거를 다시 대조한다."""

import unicodedata
from dataclasses import replace

from sqlalchemy.orm import Session

from worklog.journal.domain.evidence_verifier import verify_evidence
from worklog.journal.infrastructure.repository import JournalRepository
from worklog.transcription.infrastructure.orm import RecordingRow, TranscriptRow


def edit_transcript(session: Session, rec: RecordingRow, row: TranscriptRow, text: str) -> None:
    row.text = unicodedata.normalize("NFC", text)
    repo = JournalRepository(session)
    journal = repo.get(rec.journal_id)
    journal.items = [
        replace(i, evidence=verify_evidence(i.evidence.quote, row.text))
        if i.recording_id == rec.id and i.evidence
        else i
        for i in journal.items
    ]
    repo.save(journal)
    session.commit()
