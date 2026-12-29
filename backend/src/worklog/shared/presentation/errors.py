"""오류 응답 형식 통일: {"error": {"code", "message", "request_id"}}."""

import structlog
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from worklog.shared.domain.errors import DomainError


def error_response(status: int, code: str, message: str) -> JSONResponse:
    request_id = structlog.contextvars.get_contextvars().get("request_id")
    error = {"code": code, "message": message, "request_id": request_id}
    return JSONResponse(status_code=status, content={"error": error})


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def _domain_error(_req: Request, exc: DomainError) -> JSONResponse:
        return error_response(exc.status, exc.code, exc.message)
