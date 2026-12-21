"""녹음 원본을 로컬 폴더(data/audio)에 보관한다 (A6: 계속 보관)."""

import uuid
from pathlib import Path


class LocalAudioStorage:
    def __init__(self, base_dir: Path) -> None:
        self.base_dir = base_dir

    def save(self, data: bytes, suffix: str) -> str:
        self.base_dir.mkdir(parents=True, exist_ok=True)
        path = self.base_dir / f"{uuid.uuid4().hex}{suffix}"
        path.write_bytes(data)
        return str(path)

    def load(self, path: str) -> bytes:
        return Path(path).read_bytes()
