"""Alembic 마이그레이션이 테이블 정의(ORM)와 어긋나지 않는지 확인한다."""

from pathlib import Path

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import create_engine

import worklog.journal.infrastructure.orm  # noqa: F401
import worklog.template.infrastructure.orm  # noqa: F401
import worklog.transcription.infrastructure.orm  # noqa: F401
from worklog.shared.infrastructure.db import Base

BACKEND = Path(__file__).resolve().parents[2]


def test_upgrade_head_matches_orm(tmp_path: Path) -> None:
    url = f"sqlite:///{(tmp_path / 't.db').as_posix()}"
    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", url)
    command.upgrade(cfg, "head")

    engine = create_engine(url)
    with engine.connect() as conn:
        diff = compare_metadata(MigrationContext.configure(conn), Base.metadata)
    engine.dispose()
    assert diff == []
