"""앱 설정. 값은 환경 변수나 backend/.env에서 읽는다 (pydantic-settings)."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
REPO_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    data_dir: Path = REPO_DIR / "data"
    database_url: str = ""  # 비워 두면 data_dir/worklog.db

    # 어댑터 선택: 워킹 스켈레톤(Walking Skeleton)은 fake, 실제 API는 12/22에 연결
    stt_provider: Literal["fake", "openai"] = "fake"
    classifier_provider: Literal["fake", "claude"] = "fake"

    openai_api_key: SecretStr | None = None
    anthropic_api_key: SecretStr | None = None

    cors_origins: list[str] = ["http://localhost:3000"]
    max_upload_mb: int = 20

    @property
    def audio_dir(self) -> Path:
        return self.data_dir / "audio"

    @property
    def db_url(self) -> str:
        return self.database_url or f"sqlite:///{(self.data_dir / 'worklog.db').as_posix()}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
