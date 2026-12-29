"""PDF 내보내기: 내용은 HTML로, 변환은 실제 Chromium으로 확인한다."""

import pytest
from fastapi.testclient import TestClient

from tests.conftest import TODAY
from worklog.bootstrap import Container
from worklog.export.domain.ports import PdfRenderFailed

D = TODAY.isoformat()


class HtmlOnly:
    def render(self, html: str) -> bytes:
        return html.encode()


class Broken:
    def render(self, html: str) -> bytes:
        raise PdfRenderFailed("PDF를 만들지 못했어요.")


def add(client: TestClient, section: str, content: str) -> None:
    op = {"op": "add", "section_key": section, "content": content}
    client.patch(f"/api/journals/{D}/items", json={"ops": [op]})


def test_content_order_and_escaping(client: TestClient, container: Container) -> None:
    container.pdf = HtmlOnly()
    container.settings.author_name = "홍길동"
    client.get(f"/api/journals/{D}")
    add(client, "tomorrow_todo", "배포")
    add(client, "today_done", "<img src=x> 태그 버그 수정")

    html = client.get(f"/api/journals/{D}/pdf").text
    assert "2026년 12월 21일 (월) · 홍길동 · 작성 중" in html
    assert "&lt;img src=x&gt; 태그 버그 수정" in html and "<img" not in html
    order = ["오늘 할 일", "진행 중", "오늘 한 일", "태그 버그", "내일 할 일", "배포"]
    assert [html.index(s) for s in order] == sorted(html.index(s) for s in order)


def test_missing_journal_and_render_failure(client: TestClient, container: Container) -> None:
    assert client.get("/api/journals/2020-01-01/pdf").status_code == 404
    container.pdf = Broken()
    client.get(f"/api/journals/{D}")
    r = client.get(f"/api/journals/{D}/pdf")
    assert (r.status_code, r.json()["error"]["code"]) == (503, "PDF_FAILED")


def test_real_chromium_makes_pdf(client: TestClient) -> None:
    client.get(f"/api/journals/{D}")
    r = client.get(f"/api/journals/{D}/pdf")
    if r.status_code == 503:
        pytest.skip("Chromium 없음: uv run playwright install chromium --only-shell")
    assert r.headers["content-type"] == "application/pdf"
    assert r.headers["content-disposition"].endswith("_2026-12-21.pdf")
    assert r.content.startswith(b"%PDF-")
