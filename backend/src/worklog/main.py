"""FastAPI 앱: 라우터 등록, 오류 응답, 요청 로그, CORS."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from worklog.bootstrap import Container, build_container
from worklog.config import get_settings
from worklog.export.presentation.router import router as export_router
from worklog.journal.presentation.router import router as journal_router
from worklog.shared.infrastructure.logging import configure_logging
from worklog.shared.presentation.errors import error_response, install_error_handlers
from worklog.shared.presentation.middleware import install_request_log
from worklog.template.presentation.router import router as template_router
from worklog.transcription.application.recover_interrupted import recover_interrupted


def create_app(container: Container | None = None) -> FastAPI:
    container = container or build_container(get_settings())

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        with container.db.session_factory() as s:
            if n := recover_interrupted(s):
                structlog.get_logger().warning("recordings_interrupted", count=n)
        yield

    app = FastAPI(title="음성 업무일지 API", version="0.1.0", lifespan=lifespan)
    app.state.container = container

    allowed_login = container.settings.allowed_login
    if allowed_login:
        # 헤더는 tailscale serve가 붙인다. 서버를 127.0.0.1에만 열어야 믿을 수 있다
        @app.middleware("http")
        async def only_owner(request: Request, call_next):
            if request.headers.get("Tailscale-User-Login") != allowed_login:
                return error_response(403, "FORBIDDEN", "이 계정으로는 볼 수 없어요.")
            return await call_next(request)

    install_request_log(app)  # CORS보다 안쪽이어야 500 응답도 화면이 읽을 수 있다
    app.add_middleware(
        CORSMiddleware,
        allow_origins=container.settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    install_error_handlers(app)

    @app.get("/api/health", tags=["health"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(template_router)
    app.include_router(journal_router)
    app.include_router(export_router)
    return app


configure_logging()
# 실행: uv run uvicorn worklog.main:create_app --factory --reload
