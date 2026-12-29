"""실패했을 때: 이유 안내, 끊긴 녹음 되살리기, 오류 응답과 로그."""

import io
import json
import logging

import pytest
from fastapi.testclient import TestClient

from tests.conftest import TODAY
from worklog.bootstrap import Container
from worklog.main import create_app
from worklog.shared.infrastructure.logging import configure_logging
from worklog.transcription.domain.recording import Transcript
from worklog.transcription.infrastructure.orm import RecordingRow

D = TODAY.isoformat()
AUDIO = {"file": ("rec.webm", b"fake-audio-bytes", "audio/webm")}


def upload(client: TestClient) -> int:
    client.get(f"/api/journals/{D}")
    return client.post(f"/api/journals/{D}/recordings", files=AUDIO).json()["recording_id"]


def recording(client: TestClient) -> dict:
    return client.get(f"/api/journals/{D}/status").json()["recordings"][0]


def test_failure_reason_is_shown(client: TestClient, container: Container) -> None:
    class AuthenticationError(Exception):
        pass

    class BadKey:
        def transcribe(self, *args):
            raise AuthenticationError

    container.stt = BadKey()
    upload(client)
    assert recording(client)["status"] == "FAILED"
    assert recording(client)["error_message"] == "API 키를 확인해 주세요."


def test_interrupted_recording_can_be_retried(client: TestClient, container: Container) -> None:
    rid = upload(client)
    with container.db.session_factory() as s:
        s.get_one(RecordingRow, rid).status = "TRANSCRIBING"  # 처리하다 서버가 꺼진 상태
        s.commit()
    with TestClient(create_app(container)):  # 서버를 다시 켠다
        pass
    assert recording(client)["error_message"] == "정리하는 중에 서버가 꺼졌어요."
    assert client.post(f"/api/recordings/{rid}/retry").status_code == 202
    assert recording(client)["status"] == "DONE"


def test_silent_recording_finishes_without_items(client: TestClient, container: Container) -> None:
    class Silent:
        def transcribe(self, *args):
            return Transcript(text=" ", model="fake")

    container.stt = Silent()
    upload(client)
    assert recording(client)["status"] == "DONE"
    assert client.get(f"/api/journals/{D}").json()["items"] == []


@pytest.fixture
def logs():
    configure_logging()
    stream = io.StringIO()
    logging.getLogger().handlers[0].setStream(stream)
    yield lambda: [json.loads(line) for line in stream.getvalue().splitlines()]
    configure_logging()


def test_unexpected_error_is_readable_and_traceable(
    client: TestClient, container: Container, logs
) -> None:
    class Broken:
        def render(self, html: str) -> bytes:
            raise ValueError("예상 못 한 오류")

    container.pdf = Broken()
    client.get(f"/api/journals/{D}")
    r = client.get(f"/api/journals/{D}/pdf", headers={"Origin": "http://localhost:3000"})
    assert (r.status_code, r.json()["error"]["code"]) == (500, "INTERNAL")
    assert r.headers["access-control-allow-origin"] == "http://localhost:3000"
    request_id = r.json()["error"]["request_id"]
    assert request_id == r.headers["X-Request-ID"]
    mine = [e for e in logs() if e.get("request_id") == request_id]
    assert [e["event"] for e in mine] == ["unhandled_error", "request"]
    assert "ValueError" in mine[0]["exception"]


def test_background_work_shares_request_id_and_logs_no_content(client: TestClient, logs) -> None:
    upload(client)
    client.get("/api/journals", params={"q": "비밀검색어"})
    done = next(e for e in logs() if e["event"] == "recording_done")
    post = next(e for e in logs() if e.get("method") == "POST")
    assert done["request_id"] == post["request_id"] and done["recording_id"]
    text = json.dumps(logs(), ensure_ascii=False)
    assert "비밀검색어" not in text and "로그인 API" not in text


def test_rejected_empty_audio_is_hidden_but_other_rejections_stay(
    client: TestClient, container: Container
) -> None:
    class BadRequestError(Exception):
        pass

    class Rejecting:
        def transcribe(self, *args):
            raise BadRequestError

    container.stt = Rejecting()
    upload(client)
    assert client.get(f"/api/journals/{D}").json()["recordings"] == []
    long = {"file": ("rec.webm", b"x" * 5000, "audio/webm")}
    client.post(f"/api/journals/{D}/recordings", files=long)
    assert recording(client)["status"] == "FAILED"  # 말이 담겼을 수 있으니 다시 시도하게 둔다
