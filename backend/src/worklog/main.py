"""FastAPI 앱: 라우터 등록, 오류 응답, CORS."""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from worklog.bootstrap import Container, build_container
from worklog.config import get_settings
from worklog.journal.presentation.router import router as journal_router
from worklog.shared.presentation.errors import install_error_handlers
from worklog.template.presentation.router import router as template_router


def create_app(container: Container | None = None) -> FastAPI:
    container = container or build_container(get_settings())
    app = FastAPI(title="음성 업무일지 API", version="0.1.0")
    app.state.container = container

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
    return app


logging.basicConfig(level=logging.INFO)
# 실행: uv run uvicorn worklog.main:create_app --factory --reload
