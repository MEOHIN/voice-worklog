"""앱 설정. 값은 환경 변수나 backend/.env에서 읽는다 (pydantic-settings)."""

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
REPO_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    # 배포한 버전은 다른 폴더에서 돌므로 ENV_FILE로 .env의 위치를 받는다
    model_config = SettingsConfigDict(
        env_file=os.environ.get("ENV_FILE", BACKEND_DIR / ".env"), extra="ignore"
    )

    data_dir: Path = REPO_DIR / "data"
    database_url: str = ""  # 비워 두면 data_dir/worklog.db

    # 어댑터 선택: fake는 외부 호출이 없어 키와 비용이 필요 없다
    stt_provider: Literal["fake", "openai"] = "fake"
    classifier_provider: Literal["fake", "claude"] = "fake"

    stt_model: str = "gpt-transcribe"
    classifier_model: str = "claude-opus-5-5"
    classifier_effort: Literal["low", "medium", "high"] = "low"

    openai_api_key: SecretStr | None = None
    anthropic_api_key: SecretStr | None = None

    cors_origins: list[str] = ["http://localhost:3000"]
    max_upload_mb: int = 20
    author_name: str = ""  # PDF 머리말의 작성자. 비우면 표시하지 않음

    # 값이 있으면 Tailscale이 알려 준 로그인 계정이 이 값일 때만 /api를 연다
    allowed_login: str = ""

    @property
    def audio_dir(self) -> Path:
        return self.data_dir / "audio"

    @property
    def db_url(self) -> str:
        return self.database_url or f"sqlite:///{(self.data_dir / 'worklog.db').as_posix()}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
