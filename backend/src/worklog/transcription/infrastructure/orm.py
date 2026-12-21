from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from worklog.shared.infrastructure.db import Base


class RecordingRow(Base):
    __tablename__ = "recordings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    journal_id: Mapped[int] = mapped_column(ForeignKey("journals.id"), index=True)
    target_section: Mapped[str | None] = mapped_column(String(64))  # None = 자유 녹음
    file_path: Mapped[str] = mapped_column(String(500))
    mime_type: Mapped[str] = mapped_column(String(100))
    size_bytes: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20))
    error_code: Mapped[str | None] = mapped_column(String(50))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    processed_at: Mapped[datetime | None] = mapped_column(DateTime)


class TranscriptRow(Base):
    __tablename__ = "transcripts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    recording_id: Mapped[int] = mapped_column(ForeignKey("recordings.id"), unique=True)
    original_text: Mapped[str] = mapped_column(Text)  # STT 원본, 바꾸지 않음
    text: Mapped[str] = mapped_column(Text)  # 사용자가 고칠 수 있는 글
    model: Mapped[str] = mapped_column(String(100))
    language: Mapped[str] = mapped_column(String(10), default="ko")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
