"""API 명세(openapi.json)를 파일로 저장한다. 프론트엔드가 이 파일로 타입을 자동 생성한다.

실행: uv run python scripts/dump_openapi.py   → ../frontend/openapi.json
"""

import json
import tempfile
from pathlib import Path

from worklog.bootstrap import build_container
from worklog.config import Settings
from worklog.main import create_app

OUT = Path(__file__).resolve().parents[2] / "frontend" / "openapi.json"


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:  # 실제 DB를 건드리지 않도록 임시 폴더 사용
        app = create_app(build_container(Settings(_env_file=None, data_dir=Path(tmp))))
        OUT.write_text(
            json.dumps(app.openapi(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        app.state.container.db.engine.dispose()
    print(f"저장했어요: {OUT}")


if __name__ == "__main__":
    main()
