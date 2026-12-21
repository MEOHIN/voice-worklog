"""오류 응답 형식 통일: {"error": {"code", "message"}}."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from worklog.shared.domain.errors import DomainError


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def _domain_error(_req: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status,
            content={"error": {"code": exc.code, "message": exc.message}},
        )
