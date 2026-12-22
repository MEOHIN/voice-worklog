"""OpenAI STT 어댑터: 녹음 파일 → 받아 적은 글. 재시도는 SDK가 한다."""

import openai

from worklog.transcription.application.upload_recording import ALLOWED_MIME
from worklog.transcription.domain.recording import Transcript


class OpenAISpeechToText:
    def __init__(self, client: openai.OpenAI, model: str) -> None:
        self.client = client
        self.model = model

    def transcribe(self, audio: bytes, mime_type: str, terms: list[str]) -> Transcript:
        result = self.client.audio.transcriptions.create(
            model=self.model,
            file=(f"recording{ALLOWED_MIME[mime_type]}", audio, mime_type),
            languages=["ko"],
            keywords=terms,  # 나올 수 있는 용어. 말하지 않은 용어를 넣으라는 뜻은 아니다
            response_format="json",
        )
        return Transcript(text=result.text, model=self.model)
