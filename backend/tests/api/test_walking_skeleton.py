"""워킹 스켈레톤(Walking Skeleton) 전체 흐름.

일지 열기 → 녹음 업로드 → (Fake) 받아 적기·분류 → 항목 저장 → 수정.
"""

from datetime import date

from fastapi.testclient import TestClient

from tests.conftest import TODAY
from worklog.bootstrap import Container
from worklog.journal.domain.evidence import Evidence, EvidenceStatus
from worklog.journal.domain.journal import Journal
from worklog.journal.domain.ports import ClassifiedItem
from worklog.journal.infrastructure.repository import JournalRepository

D = TODAY.isoformat()
AUDIO = ("rec.webm", b"fake-audio-bytes", "audio/webm;codecs=opus")


def test_health(client: TestClient) -> None:
    assert client.get("/api/health").json() == {"status": "ok"}


def test_default_template_is_seeded(client: TestClient) -> None:
    [t] = client.get("/api/templates").json()
    assert t["code"] == "daily-worklog"
    assert [s["label"] for s in t["sections"]] == [
        "오늘 할 일",
        "진행 중",
        "오늘 한 일",
        "내일 할 일",
    ]


def test_today_journal_is_created_on_first_open(client: TestClient) -> None:
    j = client.get(f"/api/journals/{D}").json()
    assert j["status"] == "OPEN" and j["items"] == [] and len(j["sections"]) == 4


def test_past_journal_that_does_not_exist_is_404(client: TestClient) -> None:
    r = client.get("/api/journals/2026-12-01")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "NOT_FOUND"


def test_recording_with_section_fills_that_section(client: TestClient) -> None:
    client.get(f"/api/journals/{D}")
    r = client.post(
        f"/api/journals/{D}/recordings", files={"file": AUDIO}, data={"section": "today_done"}
    )
    assert r.status_code == 202
    # TestClient는 응답 뒤 백그라운드 작업까지 끝낸다
    status = client.get(f"/api/journals/{D}/status").json()
    assert status["recordings"] == [
        {
            "id": r.json()["recording_id"],
            "status": "DONE",
            "section": "today_done",
            "error_message": None,
        }
    ]

    items = client.get(f"/api/journals/{D}").json()["items"]
    assert len(items) == 4
    assert {i["section_key"] for i in items} == {"today_done"}
    assert all(i["source"] == "AI" and i["evidence_quote"] for i in items)


def test_free_recording_spreads_items_across_sections(client: TestClient) -> None:
    client.get(f"/api/journals/{D}")
    client.post(f"/api/journals/{D}/recordings", files={"file": AUDIO})
    sections = {i["section_key"] for i in client.get(f"/api/journals/{D}").json()["items"]}
    assert sections == {"today_todo", "in_progress", "today_done", "tomorrow_todo"}


def test_edit_move_delete_and_add_items(client: TestClient) -> None:
    client.get(f"/api/journals/{D}")
    client.post(
        f"/api/journals/{D}/recordings", files={"file": AUDIO}, data={"section": "today_todo"}
    )
    a, b, *_ = client.get(f"/api/journals/{D}").json()["items"]
    r = client.patch(
        f"/api/journals/{D}/items",
        json={
            "ops": [
                {"op": "update", "id": a["id"], "content": "고친 내용"},
                {"op": "move", "id": b["id"], "section_key": "tomorrow_todo"},
                {"op": "add", "section_key": "in_progress", "content": "직접 추가"},
            ]
        },
    )
    assert r.status_code == 200
    by_id = {i["id"]: i for i in r.json()["items"]}
    assert by_id[a["id"]]["content"] == "고친 내용" and by_id[a["id"]]["user_edited"]
    assert by_id[b["id"]]["section_key"] == "tomorrow_todo"
    assert any(i["source"] == "USER" and i["content"] == "직접 추가" for i in by_id.values())

    r = client.patch(f"/api/journals/{D}/items", json={"ops": [{"op": "delete", "id": a["id"]}]})
    assert a["id"] not in {i["id"] for i in r.json()["items"]}
    # 새로고침해도 남아 있다
    again = client.get(f"/api/journals/{D}").json()["items"]
    assert {i["id"] for i in again} == {i["id"] for i in r.json()["items"]}


def test_unsupported_audio_is_rejected(client: TestClient) -> None:
    client.get(f"/api/journals/{D}")
    r = client.post(f"/api/journals/{D}/recordings", files={"file": ("a.txt", b"x", "text/plain")})
    assert r.status_code == 400 and r.json()["error"]["code"] == "INVALID_AUDIO"


def test_failed_recording_can_be_retried(client: TestClient, container: Container) -> None:
    class BrokenSTT:
        def transcribe(self, audio, mime_type, terms):
            raise RuntimeError("STT down")

    good_stt = container.stt
    container.stt = BrokenSTT()
    client.get(f"/api/journals/{D}")
    rid = client.post(f"/api/journals/{D}/recordings", files={"file": AUDIO}).json()["recording_id"]
    assert client.get(f"/api/journals/{D}/status").json()["recordings"][0]["status"] == "FAILED"
    assert client.get(f"/api/journals/{D}").json()["items"] == []

    container.stt = good_stt
    assert client.post(f"/api/recordings/{rid}/retry").status_code == 202
    assert client.get(f"/api/journals/{D}/status").json()["recordings"][0]["status"] == "DONE"
    assert len(client.get(f"/api/journals/{D}").json()["items"]) == 4


def test_item_without_evidence_is_kept_with_warning_until_acknowledged(
    client: TestClient, container: Container
) -> None:
    class InventingClassifier:
        def classify(self, transcript, template, target_section):
            return [
                ClassifiedItem("today_done", "버그 수정", "오늘은 로그인 API 버그를 고쳤어요."),
                ClassifiedItem("today_done", "배포 완료", "배포까지 모두 끝냈습니다."),
            ]

    container.classifier = InventingClassifier()
    client.get(f"/api/journals/{D}")
    client.post(f"/api/journals/{D}/recordings", files={"file": AUDIO})
    ok, bad = client.get(f"/api/journals/{D}").json()["items"]
    assert ok["evidence_status"] == "VERIFIED"
    assert bad["evidence_status"] == "NOT_FOUND" and not bad["evidence_acknowledged"]

    client.patch(f"/api/journals/{D}/items", json={"ops": [{"op": "acknowledge", "id": bad["id"]}]})
    _, bad = client.get(f"/api/journals/{D}").json()["items"]
    assert bad["evidence_acknowledged"] and not bad["user_edited"]


def test_unclosed_past_journal_is_announced_and_closed_after_confirmation(
    client: TestClient, container: Container
) -> None:
    keys = ("today_todo", "in_progress", "today_done", "tomorrow_todo")
    with container.db.session_factory() as s:
        past = Journal(date(2026, 12, 18), "daily-worklog", 1, keys)
        past.add_ai_item(
            "today_done", "지어낸 항목", Evidence("x", EvidenceStatus.NOT_FOUND, 0), None
        )
        JournalRepository(s).save(past)
        empty = Journal(date(2026, 12, 19), "daily-worklog", 1, keys)  # 빈 일지는 알리지 않는다
        JournalRepository(s).save(empty)
        s.commit()
    assert client.get(f"/api/journals/{D}").json()["unclosed_date"] == "2026-12-18"

    r = client.post("/api/journals/2026-12-18/close", json={})
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "UNVERIFIED_ITEMS"
    assert [i["content"] for i in r.json()["error"]["details"]["items"]] == ["지어낸 항목"]

    r = client.post("/api/journals/2026-12-18/close", json={"confirm_unverified": True})
    assert r.status_code == 200 and r.json()["status"] == "CLOSED"
    assert client.get(f"/api/journals/{D}").json()["unclosed_date"] is None


def test_complete_and_recording_after_close(client: TestClient) -> None:
    client.get(f"/api/journals/{D}")
    add = {"op": "add", "section_key": "in_progress", "content": "검색 기능"}
    [item] = client.patch(f"/api/journals/{D}/items", json={"ops": [add]}).json()["items"]
    done = {"ops": [{"op": "complete", "id": item["id"]}]}
    [item] = client.patch(f"/api/journals/{D}/items", json=done).json()["items"]
    assert item["section_key"] == "today_done" and item["completed_at"]

    assert client.post(f"/api/journals/{D}/close", json={}).json()["status"] == "CLOSED"
    assert client.post(f"/api/journals/{D}/recordings", files={"file": AUDIO}).status_code == 202
    j = client.get(f"/api/journals/{D}").json()
    assert j["status"] == "CLOSED" and len(j["items"]) == 5
