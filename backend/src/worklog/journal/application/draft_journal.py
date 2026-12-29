"""백그라운드 파이프라인: 녹음 하나를 받아 적고 → 칸별로 나눠 → 일지에 바로 저장한다.

녹음마다 상태를 남기므로 화면은 상태 조회로 진행을 보고, 실패하면 그 녹음만 다시 처리할 수 있다.
"""

import time
import unicodedata
from collections.abc import Callable
from datetime import datetime

import structlog
from sqlalchemy.orm import Session

from worklog.journal.domain.evidence_verifier import verify_evidence
from worklog.journal.domain.journal import ItemSource
from worklog.journal.domain.ports import CarriedItem, JournalClassifier
from worklog.journal.infrastructure.repository import JournalRepository
from worklog.template.infrastructure.repository import TemplateRepository
from worklog.transcription.domain.ports import AudioStorage, SpeechToText
from worklog.transcription.domain.recording import RecordingStatus
from worklog.transcription.infrastructure.orm import RecordingRow, TranscriptRow

log = structlog.get_logger()


def process_recording(
    session_factory: Callable[[], Session],
    recording_id: int,
    stt: SpeechToText,
    classifier: JournalClassifier,
    storage: AudioStorage,
) -> None:
    with (
        structlog.contextvars.bound_contextvars(recording_id=recording_id),
        session_factory() as s,
    ):
        rec = s.get_one(RecordingRow, recording_id)
        started = time.perf_counter()
        try:
            _run(s, rec, stt, classifier, storage)
            log.info(
                "recording_done",
                journal_id=rec.journal_id,
                duration_ms=round((time.perf_counter() - started) * 1000),
            )
        except Exception as exc:  # 어떤 실패든 그 녹음만 FAILED로 남긴다
            log.exception("recording_failed", error_code=type(exc).__name__)
            s.rollback()
            rec = s.get_one(RecordingRow, recording_id)
            rec.status = RecordingStatus.FAILED.value
            rec.error_code = type(exc).__name__[:50]
            rec.processed_at = datetime.now()
            s.commit()


def _set_status(s: Session, rec: RecordingRow, status: RecordingStatus) -> None:
    rec.status = status.value
    s.commit()


def _run(
    s: Session,
    rec: RecordingRow,
    stt: SpeechToText,
    classifier: JournalClassifier,
    storage: AudioStorage,
) -> None:
    journal_repo = JournalRepository(s)
    journal = journal_repo.get(rec.journal_id)
    template = TemplateRepository(s).get(journal.template_code, journal.template_version)

    # 1) 받아 적기 (다시 시도할 때 이미 받아 적은 글이 있으면 건너뛴다)
    transcript = s.query(TranscriptRow).filter_by(recording_id=rec.id).one_or_none()
    if transcript is None:
        _set_status(s, rec, RecordingStatus.TRANSCRIBING)
        result = stt.transcribe(
            storage.load(rec.file_path), rec.mime_type, list(template.stt_terms)
        )
        transcript = TranscriptRow(
            recording_id=rec.id,
            original_text=result.text,
            text=unicodedata.normalize("NFC", result.text),  # 근거 위치의 기준이 되는 글
            model=result.model,
            language=result.language,
        )
        s.add(transcript)
        s.commit()

    # 2) 칸별로 나누기
    _set_status(s, rec, RecordingStatus.CLASSIFYING)
    carried = [
        CarriedItem(i.id, i.section_key, i.content)
        for i in journal_repo.get(rec.journal_id).items
        if i.source is ItemSource.CARRIED_OVER and i.id is not None
    ]
    items = (
        classifier.classify(transcript.text, template, rec.target_section, carried)
        if transcript.text.strip()  # 말소리가 없으면 부르지 않는다
        else []
    )

    s.expire_all()  # 분류하는 사이 사용자가 고친 항목을 새로 읽는다
    # 3) 근거를 검증해 일지에 바로 저장 (근거가 없어도 넣고 경고만 붙인다)
    journal = journal_repo.get(rec.journal_id)
    journal.discard_ai_items(rec.id)  # 다시 정리할 때만 지울 항목이 있다
    merged: set[int] = set()  # 이월 항목 하나에는 한 번만 합친다
    for it in items:
        evidence = verify_evidence(it.evidence_quote, transcript.text)
        if (
            it.same_as is not None
            and it.same_as not in merged
            and journal.merge_into_carried(it.same_as, it.section_key, evidence, rec.id)
        ):
            merged.add(it.same_as)
            continue
        journal.add_ai_item(it.section_key, it.content, evidence, rec.id)
    journal_repo.save(journal)
    rec.status = RecordingStatus.DONE.value
    rec.processed_at = datetime.now()
    s.commit()
