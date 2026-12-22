"""오류 응답 형식 통일: {"error": {"code", "message", "details"?}}."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from worklog.shared.domain.errors import DomainError


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def _domain_error(_req: Request, exc: DomainError) -> JSONResponse:
        error = {"code": exc.code, "message": exc.message}
        if exc.details is not None:
            error["details"] = exc.details
        return JSONResponse(status_code=exc.status, content={"error": error})
