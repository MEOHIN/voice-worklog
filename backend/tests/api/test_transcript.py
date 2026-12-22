"""받아 적은 말 보기·고치기·다시 정리."""

import pytest
from fastapi.testclient import TestClient

from tests.conftest import TODAY
from worklog.bootstrap import Container

D = TODAY.isoformat()


@pytest.fixture
def rid(client: TestClient) -> int:
    client.get(f"/api/journals/{D}")
    audio = ("rec.webm", b"fake-audio-bytes", "audio/webm")
    return client.post(f"/api/journals/{D}/recordings", files={"file": audio}).json()[
        "recording_id"
    ]


def items(client: TestClient) -> list[dict]:
    return client.get(f"/api/journals/{D}").json()["items"]


def patch(client: TestClient, op: dict) -> None:
    assert client.patch(f"/api/journals/{D}/items", json={"ops": [op]}).status_code == 200


def test_edit_keeps_original_and_rechecks_evidence(client: TestClient, rid: int) -> None:
    before = client.get(f"/api/recordings/{rid}/transcript").json()
    new_text = "음. 회원가입 화면은 아직 만들고 있어요."
    r = client.put(f"/api/recordings/{rid}/transcript", json={"text": new_text})
    assert r.json() == {"text": new_text, "original_text": before["original_text"]}

    by_content = {i["content"]: i for i in items(client)}
    kept = by_content["회원가입 화면은 아직 만들고 있어요"]
    assert kept["evidence_status"] == "VERIFIED"
    assert new_text[kept["evidence_start"] : kept["evidence_end"]] == kept["content"]
    assert by_content["내일은 테스트 코드를 쓸 거예요"]["evidence_status"] == "NOT_FOUND"


def test_blank_transcript_is_rejected(client: TestClient, rid: int) -> None:
    assert client.put(f"/api/recordings/{rid}/transcript", json={"text": "  "}).status_code == 422


def test_reclassify_replaces_only_untouched_ai_items(
    client: TestClient, container: Container, rid: int
) -> None:
    first, second, *_ = items(client)
    patch(client, {"op": "update", "id": first["id"], "content": "미리 고친 항목"})
    patch(client, {"op": "add", "section_key": "today_todo", "content": "직접 쓴 항목"})
    client.put(f"/api/recordings/{rid}/transcript", json={"text": "내일은 배포를 할 거예요."})

    fake = container.classifier

    class EditsWhileClassifying:
        def classify(self, *args):  # 정리하는 사이에 사용자가 항목을 고친다
            patch(client, {"op": "update", "id": second["id"], "content": "그 사이 고친 항목"})
            return fake.classify(*args)

    container.classifier = EditsWhileClassifying()
    assert client.post(f"/api/recordings/{rid}/reclassify").status_code == 202
    assert {i["content"] for i in items(client)} == {
        "미리 고친 항목",
        "그 사이 고친 항목",
        "직접 쓴 항목",
        "내일은 배포를 할 거예요",
    }


def test_failed_reclassify_keeps_existing_items(
    client: TestClient, container: Container, rid: int
) -> None:
    class Broken:
        def classify(self, *args):
            raise RuntimeError("down")

    before = items(client)
    container.classifier = Broken()
    client.post(f"/api/recordings/{rid}/reclassify")
    assert client.get(f"/api/journals/{D}/status").json()["recordings"][0]["status"] == "FAILED"
    assert items(client) == before
