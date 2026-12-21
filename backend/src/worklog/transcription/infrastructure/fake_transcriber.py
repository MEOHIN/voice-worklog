"""Fake STT 어댑터: 외부 호출 없이 정해 둔 문장을 돌려준다 (키·비용·네트워크 불필요)."""

from worklog.transcription.domain.recording import Transcript

FAKE_TEXT = (
    "오늘은 로그인 API 버그를 고쳤어요. "
    "회원가입 화면은 아직 만들고 있어요. "
    "오후에는 코드 리뷰를 할 예정이에요. "
    "내일은 테스트 코드를 쓸 거예요."
)


class FakeSpeechToText:
    def __init__(self, text: str = FAKE_TEXT) -> None:
        self.text = text

    def transcribe(self, audio: bytes, mime_type: str, terms: list[str]) -> Transcript:
        return Transcript(text=self.text, model="fake-stt")
