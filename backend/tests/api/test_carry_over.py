"""이월: 직전 마감 일지 → 오늘 일지. 2026-12-18은 금요일, 21은 월요일."""

from collections.abc import Callable
from datetime import date

import pytest
from fastapi.testclient import TestClient

from worklog.shared.presentation.deps import get_today

FRI, MON, TUE = "2026-12-18", "2026-12-21", "2026-12-22"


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


def close(client: TestClient, day: str) -> None:
    assert client.post(f"/api/journals/{day}/close", json={}).status_code == 200


def contents(journal: dict) -> set[tuple[str, str, str]]:
    return {(i["section_key"], i["content"], i["source"]) for i in journal["items"]}


def test_monday_carries_over_from_closed_friday(client: TestClient, go_to) -> None:
    go_to(FRI)
    add(client, FRI, "tomorrow_todo", "테스트 작성")
    add(client, FRI, "in_progress", "검색 기능")
    add(client, FRI, "today_done", "끝난 일")
    add(client, FRI, "today_todo", "못 한 일")
    done = add(client, FRI, "in_progress", "완료한 일")
    client.patch(f"/api/journals/{FRI}/items", json={"ops": [{"op": "complete", "id": done}]})
    close(client, FRI)

    expected = {
        ("today_todo", "테스트 작성", "CARRIED_OVER"),
        ("in_progress", "검색 기능", "CARRIED_OVER"),
    }
    assert contents(go_to(MON)) == expected
    again = go_to(MON)  # 다시 열어도 늘지 않는다
    assert len(again["items"]) == 2


def test_closing_forgotten_day_adds_to_today_without_duplicates(client: TestClient, go_to) -> None:
    go_to(FRI)
    add(client, FRI, "in_progress", "검색 기능")
    close(client, FRI)
    go_to(MON)  # 검색 기능이 이월됨. 마감을 잊음
    add(client, MON, "tomorrow_todo", "배포")

    today = go_to(TUE)
    assert today["items"] == [] and today["unclosed_date"] == MON
    add(client, TUE, "today_todo", "직접 쓴 일")
    close(client, MON)
    close(client, MON)  # 두 번 눌러도 한 번만
    assert sorted(contents(go_to(TUE))) == [
        ("in_progress", "검색 기능", "CARRIED_OVER"),
        ("today_todo", "배포", "CARRIED_OVER"),
        ("today_todo", "직접 쓴 일", "USER"),
    ]
    assert len(go_to(TUE)["items"]) == 3


def test_deleting_original_keeps_carried_item(client: TestClient, go_to) -> None:
    go_to(FRI)
    original = add(client, FRI, "in_progress", "검색 기능")
    close(client, FRI)
    go_to(MON)
    r = client.patch(f"/api/journals/{FRI}/items", json={"ops": [{"op": "delete", "id": original}]})
    assert r.status_code == 200
    assert len(go_to(MON)["items"]) == 1
