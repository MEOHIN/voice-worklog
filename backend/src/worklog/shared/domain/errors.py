"""도메인 오류. API 계층이 공통 오류 응답 {"error": {...}}으로 바꾼다."""


class DomainError(Exception):
    code = "DOMAIN_ERROR"
    status = 400

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotFound(DomainError):
    code = "NOT_FOUND"
    status = 404


class JournalClosed(DomainError):
    code = "JOURNAL_CLOSED"
    status = 409
