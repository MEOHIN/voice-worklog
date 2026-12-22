"""폰 접속: ALLOWED_LOGIN이 있으면 그 Tailscale 계정만 통과한다."""

import pytest
from fastapi.testclient import TestClient

from worklog.main import create_app


@pytest.mark.parametrize(
    ("allowed", "headers", "status"),
    [
        ("me@example.com", {}, 403),
        ("me@example.com", {"Tailscale-User-Login": "other@example.com"}, 403),
        ("me@example.com", {"Tailscale-User-Login": "me@example.com"}, 200),
        ("", {}, 200),
    ],
)
def test_allowed_login(container, allowed, headers, status):
    container.settings.allowed_login = allowed
    with TestClient(create_app(container)) as client:
        res = client.get("/api/health", headers=headers)
    assert res.status_code == status
    if status == 403:
        assert res.json()["error"]["code"] == "FORBIDDEN"
