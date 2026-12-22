"""도메인 오류. API 계층이 공통 오류 응답 {"error": {...}}으로 바꾼다."""

from typing import Any


class DomainError(Exception):
    code = "DOMAIN_ERROR"
    status = 400
    details: dict[str, Any] | None = None  # 화면이 처리에 쓸 추가 정보

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotFound(DomainError):
    code = "NOT_FOUND"
    status = 404
