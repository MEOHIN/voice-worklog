"""테스트 공통: 임시 폴더의 DB, Fake 어댑터, 고정된 '오늘'.

.env를 읽지 않으므로 설정이 실제 API여도 테스트는 외부를 부르지 않는다.
"""

from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from worklog.bootstrap import Container, build_container
from worklog.config import Settings
from worklog.main import create_app
from worklog.shared.infrastructure.db import Base
from worklog.shared.presentation.deps import get_today
from worklog.template.infrastructure.repository import seed_default_template

TODAY = date(2026, 12, 21)


@pytest.fixture
def container(tmp_path: Path) -> Iterator[Container]:
    c = build_container(Settings(_env_file=None, data_dir=tmp_path))
    Base.metadata.create_all(c.db.engine)
    with c.db.session_factory() as s:
        seed_default_template(s)
    yield c
    c.db.engine.dispose()


@pytest.fixture
def client(container: Container) -> Iterator[TestClient]:
    app = create_app(container)
    app.dependency_overrides[get_today] = lambda: TODAY
    with TestClient(app) as c:
        yield c
