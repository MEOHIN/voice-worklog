"""의존성 조립: 설정에 따라 어떤 어댑터(Fake/진짜)를 쓸지 여기서만 정한다."""

from dataclasses import dataclass

from worklog.config import Settings
from worklog.journal.domain.ports import JournalClassifier
from worklog.journal.infrastructure.fake_classifier import FakeJournalClassifier
from worklog.shared.infrastructure.db import Database
from worklog.transcription.domain.ports import AudioStorage, SpeechToText
from worklog.transcription.infrastructure.fake_transcriber import FakeSpeechToText
from worklog.transcription.infrastructure.local_audio_storage import LocalAudioStorage


@dataclass
class Container:
    settings: Settings
    db: Database
    stt: SpeechToText
    classifier: JournalClassifier
    storage: AudioStorage


def build_container(settings: Settings) -> Container:
    settings.data_dir.mkdir(parents=True, exist_ok=True)

    if settings.stt_provider == "fake":
        stt: SpeechToText = FakeSpeechToText()
    else:
        raise NotImplementedError("OpenAI STT 어댑터는 12/22에 연결합니다.")

    if settings.classifier_provider == "fake":
        classifier: JournalClassifier = FakeJournalClassifier()
    else:
        raise NotImplementedError("Claude 분류 어댑터는 12/22에 연결합니다.")

    return Container(
        settings=settings,
        db=Database(settings.db_url),
        stt=stt,
        classifier=classifier,
        storage=LocalAudioStorage(settings.audio_dir),
    )
