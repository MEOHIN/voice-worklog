"""Chromium(Playwright)으로 HTML을 A4 PDF로 바꾼다."""

import logging

from playwright.sync_api import Error, sync_playwright

from worklog.export.domain.ports import PdfRenderFailed

log = logging.getLogger(__name__)

FOOTER = (
    '<div style="width:100%;text-align:center;font-size:8pt;color:#8c959f">'
    '<span class="pageNumber"></span> / <span class="totalPages"></span></div>'
)


class PlaywrightPdfRenderer:
    def render(self, html: str) -> bytes:
        # shortcut: 요청마다 브라우저를 켠다(약 1초). 여러 명이 쓰면 켜 둔 브라우저를 나눠 쓴다
        try:
            with sync_playwright() as p, p.chromium.launch() as browser:
                page = browser.new_context(java_script_enabled=False, offline=True).new_page()
                page.set_content(html)
                return page.pdf(
                    format="A4",
                    print_background=True,
                    margin={"top": "20mm", "right": "18mm", "bottom": "18mm", "left": "18mm"},
                    display_header_footer=True,
                    header_template="<span></span>",
                    footer_template=FOOTER,
                )
        except Error as e:
            log.exception("PDF를 만들지 못함")
            raise PdfRenderFailed(
                "PDF를 만들지 못했어요. 서버에 Chromium이 설치되어 있는지 확인해 주세요."
            ) from e
