"""PDF로 바꾸는 일을 맡는 바깥 도구와의 약속."""

from typing import Protocol

from worklog.shared.domain.errors import DomainError


class PdfRenderFailed(DomainError):
    code = "PDF_FAILED"
    status = 503


class PdfRenderer(Protocol):
    def render(self, html: str) -> bytes:
        """HTML 한 장을 A4 PDF로 바꾼다. 실패하면 PdfRenderFailed."""
        ...
