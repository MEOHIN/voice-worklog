"""의존성 조립: 설정에 따라 어떤 어댑터(Fake/진짜)를 쓸지 여기서만 정한다."""

from dataclasses import dataclass

import anthropic
import openai
from pydantic import SecretStr

from worklog.config import Settings
from worklog.export.domain.ports import PdfRenderer
from worklog.export.infrastructure.playwright_pdf_renderer import PlaywrightPdfRenderer
from worklog.journal.domain.ports import JournalClassifier
from worklog.journal.infrastructure.claude_classifier import ClaudeJournalClassifier
from worklog.journal.infrastructure.fake_classifier import FakeJournalClassifier
from worklog.shared.infrastructure.db import Database
from worklog.transcription.domain.ports import AudioStorage, SpeechToText
from worklog.transcription.infrastructure.fake_transcriber import FakeSpeechToText
from worklog.transcription.infrastructure.local_audio_storage import LocalAudioStorage
from worklog.transcription.infrastructure.openai_transcriber import OpenAISpeechToText

API_TIMEOUT_S = 60


@dataclass
class Container:
    settings: Settings
    db: Database
    stt: SpeechToText
    classifier: JournalClassifier
    storage: AudioStorage
    pdf: PdfRenderer


def _key(value: SecretStr | None, name: str) -> str:
    if value is None or not value.get_secret_value():
        raise RuntimeError(f"backend/.env에 {name}를 입력해 주세요.")
    return value.get_secret_value()


def build_container(settings: Settings) -> Container:
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    db = Database(settings.db_url)

    if settings.stt_provider == "fake":
        stt: SpeechToText = FakeSpeechToText()
    else:
        key = _key(settings.openai_api_key, "OPENAI_API_KEY")
        stt = OpenAISpeechToText(
            openai.OpenAI(api_key=key, timeout=API_TIMEOUT_S), settings.stt_model
        )

    if settings.classifier_provider == "fake":
        classifier: JournalClassifier = FakeJournalClassifier()
    else:
        key = _key(settings.anthropic_api_key, "ANTHROPIC_API_KEY")
        classifier = ClaudeJournalClassifier(
            anthropic.Anthropic(api_key=key, timeout=API_TIMEOUT_S),
            settings.classifier_model,
            settings.classifier_effort,
            db.session_factory,
        )

    return Container(
        settings=settings,
        db=db,
        stt=stt,
        classifier=classifier,
        storage=LocalAudioStorage(settings.audio_dir),
        pdf=PlaywrightPdfRenderer(),
    )
