"""이월: 직전 일지 → 오늘 일지. 2026-12-18은 금요일, 21은 월요일."""

from collections.abc import Callable
from datetime import date

import pytest
from fastapi.testclient import TestClient

from worklog.shared.presentation.deps import get_today

FRI, SAT, SUN, MON = "2026-12-18", "2026-12-19", "2026-12-20", "2026-12-21"


@pytest.fixture
def go_to(client: TestClient) -> Callable[[str], dict]:
    """그날로 가서 일지를 연다."""

    def _go(day: str) -> dict:
        client.app.dependency_overrides[get_today] = lambda: date.fromisoformat(day)
        return client.get(f"/api/journals/{day}").json()

    return _go


def add(client: TestClient, day: str, section: str, content: str) -> int:
    ops = {"ops": [{"op": "add", "section_key": section, "content": content}]}
    items = client.patch(f"/api/journals/{day}/items", json=ops).json()["items"]
    return next(i["id"] for i in items if i["content"] == content)


def contents(journal: dict) -> set[tuple[str, str, str]]:
    return {(i["section_key"], i["content"], i["source"]) for i in journal["items"]}


def test_monday_carries_over_from_friday(client: TestClient, go_to) -> None:
    go_to(FRI)
    add(client, FRI, "tomorrow_todo", "테스트 작성")
    add(client, FRI, "in_progress", "검색 기능")
    add(client, FRI, "today_done", "끝난 일")
    add(client, FRI, "today_todo", "못 한 일")
    done = add(client, FRI, "in_progress", "완료한 일")
    client.patch(f"/api/journals/{FRI}/items", json={"ops": [{"op": "complete", "id": done}]})

    expected = {
        ("today_todo", "테스트 작성", "CARRIED_OVER"),
        ("today_todo", "못 한 일", "CARRIED_OVER"),
        ("in_progress", "검색 기능", "CARRIED_OVER"),
    }
    assert contents(go_to(MON)) == expected
    again = go_to(MON)  # 다시 열어도 늘지 않는다
    assert len(again["items"]) == 3
    assert again["last_done"] == {"date": FRI, "contents": ["끝난 일", "완료한 일"]}


def test_days_only_opened_pass_items_on(client: TestClient, go_to) -> None:
    """폰에 화면을 열어 두면 쉬는 날에도 일지가 생긴다. 그래도 할 일이 사라지지 않아야 한다."""
    go_to(FRI)
    add(client, FRI, "tomorrow_todo", "테스트 작성")
    add(client, FRI, "in_progress", "검색 기능")
    expected = {
        ("today_todo", "테스트 작성", "CARRIED_OVER"),
        ("in_progress", "검색 기능", "CARRIED_OVER"),
    }
    for day in (SAT, SUN, MON):
        assert contents(go_to(day)) == expected


def test_completed_todo_stops_and_summary_skips_days_without_done(
    client: TestClient, go_to
) -> None:
    assert go_to(FRI)["last_done"] is None
    todo = add(client, FRI, "today_todo", "배포")
    client.patch(f"/api/journals/{FRI}/items", json={"ops": [{"op": "complete", "id": todo}]})
    add(client, FRI, "today_todo", "문서 정리")
    go_to(SAT)
    today = go_to(MON)
    assert contents(today) == {("today_todo", "문서 정리", "CARRIED_OVER")}
    assert today["last_done"] == {"date": FRI, "contents": ["배포"]}


def test_empty_days_are_skipped(client: TestClient, go_to) -> None:
    go_to(FRI)
    go_to(SAT)  # 금요일에 넘길 것이 없어 빈 일지가 생김
    add(client, FRI, "tomorrow_todo", "나중에 적은 일")
    assert contents(go_to(MON)) == {("today_todo", "나중에 적은 일", "CARRIED_OVER")}


def test_deleting_original_keeps_carried_item(client: TestClient, go_to) -> None:
    go_to(FRI)
    original = add(client, FRI, "in_progress", "검색 기능")
    go_to(MON)
    r = client.patch(f"/api/journals/{FRI}/items", json={"ops": [{"op": "delete", "id": original}]})
    assert r.status_code == 200
    assert len(go_to(MON)["items"]) == 1


def test_reordered_items_carry_over_in_that_order(client: TestClient, go_to) -> None:
    go_to(FRI)
    first = add(client, FRI, "today_todo", "하나")
    second = add(client, FRI, "today_todo", "둘")
    op = {"op": "move", "id": second, "section_key": "today_todo", "before_id": first}
    saved = client.patch(f"/api/journals/{FRI}/items", json={"ops": [op]}).json()
    assert [i["content"] for i in saved["items"]] == ["둘", "하나"]
    assert [i["content"] for i in go_to(MON)["items"]] == ["둘", "하나"]


def test_saying_carried_work_does_not_duplicate_it(client: TestClient, go_to) -> None:
    go_to(FRI)
    add(client, FRI, "today_todo", "로그인 API 버그")
    add(client, FRI, "in_progress", "회원가입 화면")
    go_to(MON)
    audio = ("rec.webm", b"fake-audio-bytes", "audio/webm")
    rid = client.post(f"/api/journals/{MON}/recordings", files={"file": audio}).json()[
        "recording_id"
    ]
    expected = {
        ("today_done", "로그인 API 버그", "CARRIED_OVER"),
        ("in_progress", "회원가입 화면", "CARRIED_OVER"),
        ("today_todo", "오후에는 코드 리뷰를 할 예정이에요", "AI"),
        ("tomorrow_todo", "내일은 테스트 코드를 쓸 거예요", "AI"),
    }
    journal = go_to(MON)
    assert contents(journal) == expected and len(journal["items"]) == 4
    done = next(i for i in journal["items"] if i["section_key"] == "today_done")
    assert done["completed_at"] and done["evidence_status"] == "VERIFIED"
    assert done["recording_id"] == rid

    client.post(f"/api/recordings/{rid}/reclassify")  # 다시 정리해도 늘지 않는다
    assert contents(go_to(MON)) == expected and len(go_to(MON)["items"]) == 4
