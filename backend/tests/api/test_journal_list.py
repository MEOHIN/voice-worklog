"""일지 목록·페이지네이션과 앞뒤 일지 이동."""

from datetime import date

import pytest
from fastapi.testclient import TestClient

from worklog.shared.presentation.deps import get_today

DAYS = ["2026-12-18", "2026-12-21", "2026-12-22"]  # 19·20일은 주말이라 일지가 없음


@pytest.fixture(autouse=True)
def journals(client: TestClient) -> None:
    for day in DAYS:
        client.app.dependency_overrides[get_today] = lambda d=day: date.fromisoformat(d)
        client.get(f"/api/journals/{day}")
    for content in ("하나", "둘"):
        op = {"op": "add", "section_key": "today_done", "content": content}
        client.patch("/api/journals/2026-12-21/items", json={"ops": [op]})


def test_list_is_latest_first_with_counts_and_pages(client: TestClient) -> None:
    first = client.get("/api/journals?size=2").json()
    assert first["total"] == 3
    assert [j["date"] for j in first["items"]] == ["2026-12-22", "2026-12-21"]
    assert [s["count"] for s in first["items"][0]["sections"]] == [0, 0, 0, 0]
    assert {s["label"]: s["count"] for s in first["items"][1]["sections"]} == {
        "오늘 할 일": 0,
        "진행 중": 0,
        "오늘 한 일": 2,
        "내일 할 일": 0,
    }
    second = client.get("/api/journals?size=2&page=2").json()
    assert [j["date"] for j in second["items"]] == ["2026-12-18"]
    assert client.get("/api/journals?page=9").json() == {"items": [], "total": 3}
    assert client.get("/api/journals?page=0").status_code == 422


def test_neighbors_skip_days_without_journal(client: TestClient) -> None:
    def around(day: str) -> tuple:
        j = client.get(f"/api/journals/{day}").json()
        return j["prev_date"], j["next_date"]

    assert around("2026-12-18") == (None, "2026-12-21")
    assert around("2026-12-21") == ("2026-12-18", "2026-12-22")
    assert around("2026-12-22") == ("2026-12-21", None)
