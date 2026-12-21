"""기본 양식 v1을 DB에 넣는다. 여러 번 실행해도 안전하다.

실행: uv run python scripts/seed_templates.py   (먼저 uv run alembic upgrade head)
"""

from worklog.config import get_settings
from worklog.shared.infrastructure.db import Database
from worklog.template.infrastructure.repository import seed_default_template


def main() -> None:
    db = Database(get_settings().db_url)
    with db.session_factory() as s:
        added = seed_default_template(s)
    print("기본 양식 v1을 넣었어요." if added else "기본 양식 v1이 이미 있어요.")


if __name__ == "__main__":
    main()
