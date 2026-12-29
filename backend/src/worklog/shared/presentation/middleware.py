"""요청마다 번호(request_id)를 붙이고 결과를 한 줄로 남긴다."""

import time
import uuid

import structlog
from fastapi import FastAPI, Request

from worklog.shared.presentation.errors import error_response

log = structlog.get_logger()


def install_request_log(app: FastAPI) -> None:
    @app.middleware("http")
    async def request_log(request: Request, call_next):
        request_id = uuid.uuid4().hex[:12]
        started = time.perf_counter()
        # 백그라운드 처리도 이 번호를 이어받아 업로드 요청과 함께 추적할 수 있다
        with structlog.contextvars.bound_contextvars(request_id=request_id):
            try:
                response = await call_next(request)
            except Exception:
                log.exception("unhandled_error")
                response = error_response(500, "INTERNAL", "서버에서 문제가 생겼어요.")
            # 화면이 1초마다 묻는 상태 조회는 실패했을 때만 남긴다
            if response.status_code >= 400 or not request.url.path.endswith("/status"):
                log.info(
                    "request",
                    method=request.method,
                    path=request.url.path,
                    status=response.status_code,
                    duration_ms=round((time.perf_counter() - started) * 1000),
                )
        response.headers["X-Request-ID"] = request_id
        return response
