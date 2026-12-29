"""배포 중에 쓰는 DB 도구. 표준 라이브러리만 쓴다.

python db.py busy DB          처리 중인 녹음이 있으면 종료 코드 3
python db.py copy FROM TO     켜져 있는 DB도 안전하게 복사 (백업·복원)
"""

import sqlite3
import sys
from contextlib import closing
from pathlib import Path

BUSY = 3


def is_busy(db: str) -> bool:
    # 15분이 넘은 것은 끊긴 녹음으로 보고 기다리지 않는다. 서버가 켜질 때 [다시 시도]로 바뀐다
    with closing(sqlite3.connect(db, timeout=10)) as c:
        return bool(
            c.execute(
                "SELECT EXISTS (SELECT 1 FROM recordings"
                " WHERE status IN ('UPLOADED', 'TRANSCRIBING', 'CLASSIFYING')"
                " AND created_at > datetime('now', '-15 minutes'))"
            ).fetchone()[0]
        )


def copy(source: str, target: str) -> None:
    if not Path(source).is_file():
        raise SystemExit(f"파일이 없어요: {source}")
    Path(target).parent.mkdir(parents=True, exist_ok=True)
    with (
        closing(sqlite3.connect(source, timeout=10)) as a,
        closing(sqlite3.connect(target, timeout=10)) as b,
    ):
        a.backup(b)


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["busy", db]:
            sys.exit(BUSY if is_busy(db) else 0)
        case ["copy", source, target]:
            copy(source, target)
        case _:
            sys.exit(__doc__)
